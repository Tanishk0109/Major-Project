
import re


# --------------------------------------------------
# 1. General text cleaning
# --------------------------------------------------

def clean_value(value: str | None) -> str | None:
    """Normalize whitespace and remove unnecessary punctuation."""
    if not value:
        return None

    value = re.sub(r"\s+", " ", value).strip(" \t\r\n:;,-")

    return value or None


# --------------------------------------------------
# 2. Extract values appearing after known labels
# --------------------------------------------------

def extract_labeled_value(
    text: str,
    labels: list[str],
) -> str | None:
    """
    Extract values from formats such as:
    Student Name: Rahul Sharma
    Degree: Bachelor of Technology
    """
    for label in labels:
        pattern = (
            rf"(?im)^\s*{re.escape(label)}\s*[:\-]\s*(.+?)\s*$"
        )

        match = re.search(pattern, text)

        if match:
            value = clean_value(match.group(1))

            if value:
                return value

    return None


# --------------------------------------------------
# 3. Resume-style name extraction
# --------------------------------------------------

def extract_name_from_resume(text: str) -> str | None:
    """
    Treat the first non-empty line as a candidate name.
    This is a heuristic and may not work for every document.
    """
    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    if not lines:
        return None

    candidate = clean_value(lines[0])

    if not candidate or len(candidate) > 100:
        return None

    # Reject headings, contact details, and obvious non-name lines.
    if re.search(
        r"(?i)\b(email|phone|linkedin|github|profile|"
        r"resume|curriculum vitae|portfolio)\b",
        candidate,
    ):
        return None

    if re.search(r"[@:/]", candidate):
        return None

    if not re.fullmatch(r"[A-Za-z][A-Za-z .'-]*", candidate):
        return None

    # Require at least two name-like parts.
    if len(candidate.split()) < 2:
        return None

    return candidate


# --------------------------------------------------
# 4. Education extraction
# --------------------------------------------------

def extract_education_details(text: str) -> dict:
    """
    Extract common education details from résumé-style text.
    Institution detection is deliberately conservative.
    """

    institution = None
    degree = None
    branch = None

    # Common institution names and university formats.
    institution_patterns = [
        r"(?im)^\s*(Siddaganga Institute of Technology"
        r"(?:,\s*[A-Za-z ]+)?)(?:\s*)$",

        r"(?im)^\s*([A-Z][A-Za-z&.' -]{2,100}"
        r"\bUniversity)\s*$",

        r"(?im)^\s*([A-Z][A-Za-z&.' -]{2,100}"
        r"\bCollege)\s*$",
    ]

    for pattern in institution_patterns:
        match = re.search(pattern, text)

        if match:
            institution = clean_value(match.group(1))
            break

    # Examples:
    # B.E. in Computer Science and Engineering
    # B.Tech in Information Technology
    # Bachelor of Engineering in Mechanical Engineering
    degree_pattern = (
        r"(?im)^\s*"
        r"(B\.?\s?E\.?|B\.?\s?Tech\.?|M\.?\s?E\.?|"
        r"M\.?\s?Tech\.?|M\.?\s?S\.?|M\.?\s?Sc\.?|"
        r"Bachelor of Technology|Bachelor of Engineering|"
        r"Master of Technology|Master of Engineering|"
        r"Bachelor of Science|Master of Science)"
        r"\s+in\s+(.+?)\s*$"
    )

    degree_match = re.search(degree_pattern, text)

    if degree_match:
        degree = clean_value(degree_match.group(1))
        branch = clean_value(degree_match.group(2))

    return {
        "institution_name": institution,
        "degree": degree,
        "branch": branch,
    }


# --------------------------------------------------
# 5. Graduation year extraction
# --------------------------------------------------

def extract_graduation_year(text: str) -> int | None:
    """
    Extract a year when it appears near a graduation-related label.
    Does not assume every year in a résumé is a graduation year.
    """

    patterns = [
        r"(?i)\b(?:graduation year|year of graduation|"
        r"year awarded|date of award)\s*[:\-]?\s*((?:19|20)\d{2})\b",

        r"(?i)\b(?:graduated|awarded|conferred)\b"
        r".{0,40}?\b((?:19|20)\d{2})\b",
    ]

    for pattern in patterns:
        match = re.search(pattern, text)

        if match:
            year = int(match.group(1))

            if 1900 <= year <= 2100:
                return year

    return None


# --------------------------------------------------
# 6. Skill extraction
# --------------------------------------------------

def extract_skills(text: str) -> list[str]:
    """
    Find known skill keywords in the document.
    Presence in a résumé does not prove proficiency.
    """

    known_skills = [
        "Python",
        "Java",
        "C",
        "C++",
        "C#",
        "JavaScript",
        "TypeScript",
        "React.js",
        "React",
        "Next.js",
        "Node.js",
        "Express.js",
        "MongoDB",
        "Redis",
        "SQL",
        "MySQL",
        "PostgreSQL",
        "Machine Learning",
        "Deep Learning",
        "Data Structures",
        "Algorithms",
        "Object-Oriented Programming",
        "Docker",
        "Kubernetes",
        "AWS",
        "Azure",
        "Linux",
        "Git",
        "GitHub",
        "HTML",
        "CSS",
        "Tailwind CSS",
        "FastAPI",
        "Flask",
        "Django",
        "REST APIs",
        "REST API",
        "Pandas",
        "NumPy",
        "Scikit-learn",
        "XGBoost",
        "LangChain",
        "RAG",
        "Retrieval-Augmented Generation",
        "Socket.io",
        "Agile",
    ]

    found = []

    # Longer phrases first, so React.js is not confused with React.
    known_skills.sort(key=len, reverse=True)

    for skill in known_skills:
        pattern = (
            rf"(?<!\w){re.escape(skill)}(?!\w)"
        )

        if re.search(pattern, text, re.IGNORECASE):
            found.append(skill)

    # Avoid duplicate entries caused by overlapping skill names.
    return list(dict.fromkeys(found))


# --------------------------------------------------
# 7. Main structured credential extractor
# --------------------------------------------------

def extract_credential_fields(text: str) -> dict:
    """
    Extract structured fields from a certificate or résumé.
    Returns null for fields that could not be confidently detected.
    """

    education = extract_education_details(text)

    student_name = (
        extract_labeled_value(
            text,
            [
                "Student Name",
                "Candidate Name",
                "Name of Student",
                "Name",
                "Awarded To",
                "Presented To",
            ],
        )
        or extract_name_from_resume(text)
    )

    institution_name = (
        extract_labeled_value(
            text,
            [
                "Institution",
                "University",
                "College",
                "Issuing Institution",
                "Issued By",
            ],
        )
        or education["institution_name"]
    )

    degree = (
        extract_labeled_value(
            text,
            [
                "Degree",
                "Qualification",
                "Program",
                "Course",
                "Award",
            ],
        )
        or education["degree"]
    )

    branch = (
        extract_labeled_value(
            text,
            [
                "Branch",
                "Specialization",
                "Major",
                "Field of Study",
            ],
        )
        or education["branch"]
    )

    certificate_number = extract_labeled_value(
        text,
        [
            "Certificate Number",
            "Certificate No",
            "Certificate ID",
            "Credential ID",
            "Registration Number",
            "Registration No",
        ],
    )

    graduation_year = extract_graduation_year(text)

    skills = extract_skills(text)

    fields = {
        "student_name": student_name,
        "institution_name": institution_name,
        "degree": degree,
        "branch": branch,
        "certificate_number": certificate_number,
        "graduation_year": graduation_year,
        "skills_explicitly_mentioned": skills,
    }

    fields["extraction_status"] = {
        key: (
            "found"
            if value is not None and value != []
            else "not_found"
        )
        for key, value in fields.items()
    }

    return fields
