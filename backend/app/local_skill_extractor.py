"""Offline skill and project extraction using validated text patterns."""

import re


TECHNOLOGY_PATTERNS = {
    "Programming Language": [
        "Python", "Java", "C#", "C++", "C", "JavaScript", "TypeScript",
        "Go", "Golang", "Rust", "PHP", "Ruby", "Kotlin", "Swift", "Dart", "R",
    ],
    "Framework": [
        "React", "React.js", "Angular", "Vue", "Vue.js", "Next.js", "Express",
        "Express.js", "Django", "Flask", "FastAPI", "Spring", "Spring Boot",
        "Laravel", "Ruby on Rails", "Tailwind CSS", "Bootstrap",
    ],
    "Database": [
        "MongoDB", "PostgreSQL", "Postgres", "MySQL", "SQLite", "Redis",
        "Cassandra", "DynamoDB", "SQL", "Elasticsearch", "Oracle",
    ],
    "AI/ML": [
        "Machine Learning", "Deep Learning", "Artificial Intelligence",
        "Natural Language Processing", "Computer Vision", "Pandas", "NumPy",
        "Scikit-learn", "Sklearn", "TensorFlow", "PyTorch", "Keras",
        "Random Forest", "XGBoost", "LightGBM", "Hugging Face",
        "LangChain", "RAG", "LLM",
    ],
    "Cloud": [
        "AWS", "Azure", "Microsoft Azure", "Google Cloud", "GCP",
    ],
    "DevOps": [
        "Docker", "Kubernetes", "Terraform", "Ansible", "Jenkins",
        "GitHub Actions", "GitLab CI", "CI/CD", "Nginx",
    ],
    "Tool": [
        "Git", "GitHub", "GitLab", "Linux", "Postman", "Jupyter",
        "VS Code", "Visual Studio",
    ],
    "API": [
        "REST API", "REST APIs", "GraphQL", "WebSocket",
    ],
    "Computer Science": [
        "Data Structures", "Algorithms", "Object-Oriented Programming",
        "OOP", "Data Science", "Data Analysis",
    ],
}


def _boundary_pattern(skill):
    return re.compile(rf"(?<![A-Za-z0-9]){re.escape(skill)}(?![A-Za-z0-9])", re.I)


def analyze_skills_locally(text: str) -> dict:
    """Extract explicit technologies and projects from document text."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Text cannot be empty.")

    clean_text = re.sub(r"\s+", " ", text).strip()
    matched = []
    seen = set()

    all_skills = sorted(
        (
            (skill, category)
            for category, skills in TECHNOLOGY_PATTERNS.items()
            for skill in skills
        ),
        key=lambda item: len(item[0]),
        reverse=True,
    )

    for skill, category in all_skills:
        if not _boundary_pattern(skill).search(clean_text):
            continue
        canonical = skill
        if skill.lower() in {"react.js", "reactjs"}:
            canonical = "React"
        if skill.lower() in {"golang"}:
            canonical = "Go"
        if skill.lower() in {"sklearn"}:
            canonical = "Scikit-learn"
        if skill.lower() in {"postgres"}:
            canonical = "PostgreSQL"
        if skill.lower() in {"express.js", "expressjs"}:
            canonical = "Express"
        if canonical.casefold() in seen:
            continue
        seen.add(canonical.casefold())

        match = _boundary_pattern(skill).search(clean_text)
        start = max(0, match.start() - 60)
        end = min(len(clean_text), match.end() + 60)
        matched.append({
            "name": canonical,
            "category": category,
            "evidence": clean_text[start:end].strip(),
            "evidence_type": "explicit",
        })

    project_matches = re.findall(
        r"(?is)(?:project|built|developed|created|implemented|designed)"
        r"[^.\n]{5,220}",
        text,
    )
    projects = []
    for description in project_matches[:10]:
        description = re.sub(r"\s+", " ", description).strip(" \n:-")
        if len(description) < 8:
            continue
        project_name = description.split(" using ")[0][:80].strip()
        projects.append({
            "name": project_name or "Technical project",
            "description": description,
            "technologies": [skill["name"] for skill in matched if skill["name"].casefold() in description.casefold()],
        })

    summary_parts = []
    if matched:
        summary_parts.append(
            "Explicitly detected technologies: "
            + ", ".join(skill["name"] for skill in matched[:12])
            + "."
        )
    if projects:
        summary_parts.append(f"Detected {len(projects)} project description(s).")
    if not summary_parts:
        summary_parts.append("No recognized technical skills or projects were detected.")

    return {
        "skills": matched,
        "projects": projects,
        "summary": " ".join(summary_parts),
        "provider": "local",
    }
