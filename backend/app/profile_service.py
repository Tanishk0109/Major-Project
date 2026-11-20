import asyncio
import hashlib
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List

from fastapi.concurrency import run_in_threadpool

from app.ai_skill_extractor import analyze_skills_with_gemini
from app.database.repositories import AuditLogRepository, ResumeProfileRepository
from app.link_verifier import verify_link
from app.profile_models import (
    PersonalDetails,
    ProfileCertificate,
    ProfileSkill,
    ResumeProfile,
    SkillAnalysisSnapshot,
)


logger = logging.getLogger("blockintel.profile")

MAX_PROFILE_LINKS = 20


def _get_blockchain_service() -> Any:
    """Resolve the shared blockchain service lazily to avoid import cycles."""

    from app.routers.blockchain import service
    return service


def _build_personal_details(fields: Dict[str, Any]) -> PersonalDetails:
    return PersonalDetails(
        student_name=fields.get("student_name"),
        institution_name=fields.get("institution_name"),
        degree=fields.get("degree"),
        branch=fields.get("branch"),
        certificate_number=fields.get("certificate_number"),
        graduation_year=fields.get("graduation_year"),
    )


async def build_resume_profile(
    user_id: str,
    file_bytes: bytes,
    filename: str,
    client_ip: str = "unknown",
    max_links: int = MAX_PROFILE_LINKS,
) -> Dict[str, Any]:
    """Inspect a résumé, verify its linked certificates, and persist a profile."""

    from app.main import inspect_file

    warnings: List[str] = []

    validation = await run_in_threadpool(inspect_file, file_bytes, filename)
    extracted_text = validation["text_extraction"]["extracted_text"]
    fields = validation["credential_fields"]
    links = validation.get("detected_links", [])[:max_links]

    try:
        analysis_raw = await run_in_threadpool(analyze_skills_with_gemini, extracted_text)
        analysis = SkillAnalysisSnapshot(
            skills=[ProfileSkill(**skill) for skill in analysis_raw.get("skills", [])],
            projects=analysis_raw.get("projects", []),
            summary=analysis_raw.get("summary", ""),
        )
    except Exception as exc:
        logger.warning("AI skill extraction failed while building profile: %s", exc)
        analysis = SkillAnalysisSnapshot()
        warnings.append(f"AI skill extraction unavailable: {exc}")

    explicit_skills = list(fields.get("skills_explicitly_mentioned") or [])

    blockchain_service = _get_blockchain_service()
    verify_results = await asyncio.gather(
        *[
            run_in_threadpool(
                verify_link,
                link["url"],
                user_id,
                blockchain_service,
            )
            for link in links
        ],
        return_exceptions=True,
    )

    certificates: List[ProfileCertificate] = []
    for link, result in zip(links, verify_results):
        if isinstance(result, Exception):
            result = {
                "url": link["url"],
                "status": "fetch_failed",
                "message": str(result),
                "verified_at": datetime.now(timezone.utc),
            }

        certificate = ProfileCertificate(**result)
        certificates.append(certificate)

        await AuditLogRepository.log_event(
            action="linked_certificate_verified",
            actor_user_id=user_id,
            resource_id=result.get("sha256"),
            success=certificate.status in ("verified", "unregistered", "revoked"),
            details=(
                f"Résumé link {link['url']} → {certificate.status}. "
                f"Source résumé: {filename}"
            ),
            ip_address=client_ip,
        )

    if not links:
        warnings.append("No downloadable certificate links were found in the résumé.")

    profile = ResumeProfile(
        user_id=user_id,
        source_resume_hash=hashlib.sha256(file_bytes).hexdigest(),
        personal_details=_build_personal_details(fields),
        explicit_skills=explicit_skills,
        ai_skill_analysis=analysis,
        certificates=certificates,
        warnings=warnings,
        updated_at=datetime.now(timezone.utc),
    )

    stored = await ResumeProfileRepository.upsert(user_id, profile.model_dump())

    await AuditLogRepository.log_event(
        action="resume_profile_updated",
        actor_user_id=user_id,
        resource_id=user_id,
        success=True,
        details=(
            f"Stored profile with {len(certificates)} linked certificates "
            f"and {len(analysis.skills)} AI skills from {filename}"
        ),
        ip_address=client_ip,
    )

    return stored
