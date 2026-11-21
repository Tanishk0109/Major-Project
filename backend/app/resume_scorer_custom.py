"""
Custom resume scoring logic without AI API.
Uses keyword matching, skill extraction, and pattern analysis.
"""

import re
from typing import Dict, List, Set
from difflib import SequenceMatcher


# --------------------------------------------------
# Skill extraction and matching
# --------------------------------------------------

# Common technical skills database
TECHNICAL_SKILLS = {
    "programming": [
        "python", "java", "javascript", "typescript", "c++", "c#", "ruby", "go", "rust",
        "php", "swift", "kotlin", "scala", "r", "matlab", "perl", "shell", "bash"
    ],
    "web": [
        "html", "css", "react", "angular", "vue", "node.js", "express", "django",
        "flask", "spring", "asp.net", "laravel", "rails", "fastapi", "nextjs", "remix"
    ],
    "database": [
        "sql", "mysql", "postgresql", "mongodb", "redis", "elasticsearch", "cassandra",
        "oracle", "sqlite", "dynamodb", "neo4j", "mariadb"
    ],
    "cloud": [
        "aws", "azure", "gcp", "google cloud", "docker", "kubernetes", "terraform",
        "ansible", "jenkins", "gitlab", "github actions", "circleci"
    ],
    "ml_ai": [
        "machine learning", "deep learning", "tensorflow", "pytorch", "keras", "scikit-learn",
        "nlp", "computer vision", "neural networks", "data science", "pandas", "numpy"
    ],
    "tools": [
        "git", "jira", "confluence", "slack", "agile", "scrum", "rest api", "graphql",
        "microservices", "ci/cd", "testing", "junit", "pytest", "jest"
    ]
}

ALL_SKILLS = []
for category_skills in TECHNICAL_SKILLS.values():
    ALL_SKILLS.extend(category_skills)


def extract_skills_from_text(text: str) -> Set[str]:
    """Extract skills from text using keyword matching."""
    text_lower = text.lower()
    found_skills = set()

    for skill in ALL_SKILLS:
        # Use word boundaries to avoid partial matches
        pattern = r'\b' + re.escape(skill) + r'\b'
        if re.search(pattern, text_lower):
            found_skills.add(skill)

    return found_skills


def extract_years_of_experience(text: str) -> int:
    """Extract years of experience from text."""
    text_lower = text.lower()

    # Pattern: "5 years", "5+ years", "5-7 years", "7 years of hands-on experience"
    patterns = [
        r'(\d+)\+?\s*years?\s+of\s+[\w\-\s]*experience',  # "7 years of hands-on experience"
        r'(\d+)\+?\s*years?\s+experience',  # "7 years experience"
        r'experience[:\s]+(\d+)\+?\s*years?',  # "experience: 7 years"
        r'(\d+)\+?\s*years?\s+of\s+professional',  # "5 years of professional"
        r'(\d+)\+?\s*years?\s+in\s+',  # "5 years in"
        r'worked\s+for\s+(\d+)\+?\s*years?',  # "worked for 5 years"
        r'(\d+)\+?\s*years?\s+of\s+work',  # "5 years of work"
    ]

    max_years = 0
    for pattern in patterns:
        matches = re.findall(pattern, text_lower)
        for match in matches:
            years = int(match)
            if years > max_years and years < 50:  # sanity check
                max_years = years

    return max_years


def extract_education(text: str) -> List[str]:
    """Extract education qualifications."""
    text_lower = text.lower()
    degrees = []

    degree_patterns = [
        r'\b(phd|ph\.d|doctorate)\b',
        r'\b(master|m\.s|m\.tech|mba|m\.b\.a)\b',
        r'\b(bachelor|b\.s|b\.tech|b\.e|b\.sc)\b',
        r'\b(diploma)\b'
    ]

    for pattern in degree_patterns:
        if re.search(pattern, text_lower):
            degree = re.search(pattern, text_lower).group(1)
            degrees.append(degree)

    return degrees


def similarity_score(str1: str, str2: str) -> float:
    """Calculate similarity between two strings (0-1)."""
    return SequenceMatcher(None, str1.lower(), str2.lower()).ratio()


# --------------------------------------------------
# Resume scoring logic
# --------------------------------------------------

def calculate_skill_match_score(resume_skills: Set[str], jd_skills: Set[str]) -> Dict:
    """Calculate skill matching score."""
    if not jd_skills:
        return {
            "score": 50,
            "matched": 0,
            "required": 0,
            "percentage": 0,
            "matched_skills": [],
            "missing_skills": []
        }

    matched_skills = resume_skills.intersection(jd_skills)
    missing_skills = jd_skills - resume_skills

    match_percentage = (len(matched_skills) / len(jd_skills)) * 100

    # Score calculation
    if match_percentage >= 90:
        score = 95
    elif match_percentage >= 75:
        score = 85
    elif match_percentage >= 60:
        score = 75
    elif match_percentage >= 40:
        score = 60
    elif match_percentage >= 20:
        score = 45
    else:
        score = 30

    return {
        "score": score,
        "matched": len(matched_skills),
        "required": len(jd_skills),
        "percentage": round(match_percentage, 1),
        "matched_skills": sorted(list(matched_skills)),
        "missing_skills": sorted(list(missing_skills))
    }


def calculate_experience_score(resume_years: int, jd_years: int) -> Dict:
    """Calculate experience matching score."""
    if jd_years == 0:
        return {
            "score": 70,
            "resume_years": resume_years,
            "required_years": 0,
            "meets_requirement": True
        }

    meets_requirement = resume_years >= jd_years

    if resume_years >= jd_years:
        # Exceeds or meets requirement
        score = min(100, 70 + (resume_years - jd_years) * 5)
    else:
        # Below requirement
        gap = jd_years - resume_years
        score = max(20, 70 - gap * 10)

    return {
        "score": score,
        "resume_years": resume_years,
        "required_years": jd_years,
        "meets_requirement": meets_requirement
    }


def calculate_education_score(resume_education: List[str], jd_education: List[str]) -> Dict:
    """Calculate education matching score."""
    if not jd_education:
        return {
            "score": 70,
            "matches": True,
            "resume_education": resume_education
        }

    # Education hierarchy
    education_levels = {
        "phd": 4, "ph.d": 4, "doctorate": 4,
        "master": 3, "m.s": 3, "m.tech": 3, "mba": 3, "m.b.a": 3,
        "bachelor": 2, "b.s": 2, "b.tech": 2, "b.e": 2, "b.sc": 2,
        "diploma": 1
    }

    resume_level = max([education_levels.get(edu.lower(), 0) for edu in resume_education] or [0])
    required_level = max([education_levels.get(edu.lower(), 0) for edu in jd_education] or [0])

    if resume_level >= required_level:
        score = 90
    elif resume_level == required_level - 1:
        score = 70
    else:
        score = 50

    return {
        "score": score,
        "matches": resume_level >= required_level,
        "resume_education": resume_education,
        "required_education": jd_education
    }


def calculate_keyword_density_score(resume_text: str, jd_text: str) -> int:
    """Calculate how many JD keywords appear in resume."""
    # Extract meaningful words from JD (exclude common words)
    common_words = {
        "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
        "of", "with", "by", "from", "as", "is", "was", "are", "were", "be",
        "been", "being", "have", "has", "had", "do", "does", "did", "will",
        "would", "should", "could", "may", "might", "must", "can"
    }

    jd_words = set(re.findall(r'\b\w{4,}\b', jd_text.lower()))
    jd_words -= common_words

    resume_text_lower = resume_text.lower()
    matched_keywords = sum(1 for word in jd_words if word in resume_text_lower)

    if not jd_words:
        return 50

    density_percentage = (matched_keywords / len(jd_words)) * 100

    if density_percentage >= 60:
        return 85
    elif density_percentage >= 40:
        return 70
    elif density_percentage >= 20:
        return 55
    else:
        return 40


def score_resume_against_jd(resume_text: str, jd_text: str) -> Dict:
    """
    Score a resume against a job description using custom logic.
    No AI API required.

    Args:
        resume_text: Full text extracted from resume
        jd_text: Job description text

    Returns:
        Dictionary with scoring results
    """
    if not resume_text or not resume_text.strip():
        raise ValueError("Resume text cannot be empty")

    if not jd_text or not jd_text.strip():
        raise ValueError("Job description cannot be empty")

    # Extract data from resume
    resume_skills = extract_skills_from_text(resume_text)
    resume_years = extract_years_of_experience(resume_text)
    resume_education = extract_education(resume_text)

    # Extract requirements from JD
    jd_skills = extract_skills_from_text(jd_text)
    jd_years = extract_years_of_experience(jd_text)
    jd_education = extract_education(jd_text)

    # Calculate component scores
    skill_match = calculate_skill_match_score(resume_skills, jd_skills)
    experience_match = calculate_experience_score(resume_years, jd_years)
    education_match = calculate_education_score(resume_education, jd_education)
    keyword_score = calculate_keyword_density_score(resume_text, jd_text)

    # Calculate weighted overall score
    skills_score = skill_match["score"]
    experience_score = experience_match["score"]
    education_score = education_match["score"]

    # Weights: Skills=40%, Experience=30%, Education=15%, Keywords=15%
    overall_score = int(
        skills_score * 0.40 +
        experience_score * 0.30 +
        education_score * 0.15 +
        keyword_score * 0.15
    )

    # Generate strengths and gaps
    strengths = []
    gaps = []

    if skill_match["matched"] > 0:
        strengths.append(f"Matches {skill_match['matched']}/{skill_match['required']} required skills")
    if experience_match["resume_years"] >= jd_years:
        strengths.append(f"Has {experience_match['resume_years']} years of experience")
    if education_match["matches"]:
        strengths.append(f"Meets education requirements")
    if keyword_score >= 70:
        strengths.append("Strong keyword alignment with JD")

    if skill_match["missing_skills"]:
        gaps.append(f"Missing skills: {', '.join(skill_match['missing_skills'][:3])}")
    if experience_match["resume_years"] < jd_years:
        gap_years = jd_years - experience_match["resume_years"]
        gaps.append(f"Experience gap: {gap_years} years below requirement")
    if not education_match["matches"]:
        gaps.append("Education level below requirement")

    # Determine recommendation
    if overall_score >= 85:
        recommendation = "Hire"
    elif overall_score >= 70:
        recommendation = "Interview"
    elif overall_score >= 50:
        recommendation = "Maybe"
    else:
        recommendation = "Reject"

    # Generate summary
    summary = (
        f"Candidate scored {overall_score}/100. "
        f"Matched {skill_match['percentage']}% of required skills "
        f"with {experience_match['resume_years']} years of experience. "
        f"{recommendation} recommended."
    )

    # Detailed matched skills with evidence
    matched_skills_detailed = [
        {
            "skill": skill,
            "found": True,
            "evidence": f"Found '{skill}' in resume",
            "match_strength": "strong" if skill in resume_skills else "none"
        }
        for skill in skill_match["matched_skills"]
    ]

    # Add missing skills
    for skill in skill_match["missing_skills"][:5]:
        matched_skills_detailed.append({
            "skill": skill,
            "found": False,
            "evidence": "Not found in resume",
            "match_strength": "none"
        })

    return {
        "overall_score": overall_score,
        "skills_score": skills_score,
        "experience_score": experience_score,
        "education_score": education_score,
        "keyword_score": keyword_score,
        "matched_skills": matched_skills_detailed,
        "experience_matches": [
            {
                "requirement": f"{jd_years}+ years of experience required",
                "candidate_experience": f"{resume_years} years of experience",
                "matches": experience_match["meets_requirement"]
            }
        ],
        "strengths": strengths if strengths else ["Experience in the field"],
        "gaps": gaps if gaps else ["None identified"],
        "summary": summary,
        "recommendation": recommendation,
        "details": {
            "resume_skills_found": len(resume_skills),
            "jd_skills_required": len(jd_skills),
            "skills_match_percentage": skill_match["percentage"],
            "resume_years": resume_years,
            "required_years": jd_years,
            "resume_education": resume_education,
            "required_education": jd_education
        }
    }


def score_multiple_resumes(
    resumes: List[Dict[str, str]],
    jd_text: str
) -> List[Dict]:
    """
    Score multiple resumes against a job description.

    Args:
        resumes: List of dicts with 'text' and 'identifier' keys
        jd_text: Job description text

    Returns:
        List of scoring results with identifiers
    """
    results = []

    for resume in resumes:
        try:
            score = score_resume_against_jd(resume["text"], jd_text)
            score["identifier"] = resume["identifier"]
            score["filename"] = resume.get("filename", "")
            score["url"] = resume.get("url", "")
            results.append(score)
        except Exception as exc:
            results.append({
                "identifier": resume["identifier"],
                "filename": resume.get("filename", ""),
                "url": resume.get("url", ""),
                "error": str(exc),
                "overall_score": 0,
                "skills_score": 0,
                "experience_score": 0,
                "summary": f"Scoring failed: {exc}",
                "recommendation": "Error",
            })

    # Sort by overall score descending
    results.sort(key=lambda x: x.get("overall_score", 0), reverse=True)

    return results
