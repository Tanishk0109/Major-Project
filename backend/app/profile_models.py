from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class PersonalDetails(BaseModel):
    student_name: Optional[str] = None
    institution_name: Optional[str] = None
    degree: Optional[str] = None
    branch: Optional[str] = None
    certificate_number: Optional[str] = None
    graduation_year: Optional[int] = None


class ProfileSkill(BaseModel):
    name: str
    category: str
    evidence: str
    evidence_type: str


class ProfileProject(BaseModel):
    name: str
    description: str
    technologies: list[str] = Field(default_factory=list)


class SkillAnalysisSnapshot(BaseModel):
    skills: list[ProfileSkill] = Field(default_factory=list)
    projects: list[ProfileProject] = Field(default_factory=list)
    summary: str = ""


class ProfileCertificate(BaseModel):
    url: str
    final_url: Optional[str] = None
    filename: Optional[str] = None
    status: str
    message: str = ""
    sha256: Optional[str] = None
    registered: Optional[bool] = None
    revoked: Optional[bool] = None
    valid: Optional[bool] = None
    issuer: Optional[str] = None
    verified_at: datetime
    preview_token: Optional[str] = None
    metadata: dict = Field(default_factory=dict)


class ResumeProfile(BaseModel):
    user_id: str
    source_resume_hash: str
    personal_details: PersonalDetails
    explicit_skills: list[str] = Field(default_factory=list)
    ai_skill_analysis: SkillAnalysisSnapshot = Field(default_factory=SkillAnalysisSnapshot)
    certificates: list[ProfileCertificate] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    updated_at: datetime
