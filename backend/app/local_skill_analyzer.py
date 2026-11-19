"""Explainable, offline skill and relationship extraction for technical documents."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.ai_skill_extractor import (
    MAX_INPUT_CHARACTERS,
    ExtractedProject,
    ExtractedSkill,
    SkillAnalysis,
    redact_contact_information,
)


@dataclass(frozen=True)
class Technology:
    name: str
    category: str
    aliases: tuple[str, ...]
    parent: str | None = None


def _technology(
    name: str,
    category: str,
    aliases: tuple[str, ...] = (),
    parent: str | None = None,
) -> Technology:
    return Technology(name, category, (name, *aliases), parent)


# Curated high-frequency technologies. Matching is evidence-based: a parent
# technology is never reported unless its own name or alias occurs in the text.
TECHNOLOGIES = (
    # Languages
    _technology("Python", "Programming Language", ("py",)),
    _technology("JavaScript", "Programming Language", ("js",)),
    _technology("TypeScript", "Programming Language", ("ts",)),
    _technology("Java", "Programming Language"),
    _technology("C", "Programming Language"),
    _technology("C++", "Programming Language"),
    _technology("C#", "Programming Language", ("C Sharp",)),
    _technology("Go", "Programming Language", ("Golang",)),
    _technology("Rust", "Programming Language"),
    _technology("PHP", "Programming Language"),
    _technology("Ruby", "Programming Language"),
    _technology("Kotlin", "Programming Language"),
    _technology("Swift", "Programming Language"),
    _technology("Dart", "Programming Language"),
    _technology("R", "Programming Language"),
    _technology("Scala", "Programming Language"),
    _technology("MATLAB", "Programming Language"),
    _technology("HTML", "Web Technology"),
    _technology("CSS", "Web Technology"),
    # Frontend and backend
    _technology("React", "Framework", ("React.js", "ReactJS")),
    _technology("Angular", "Framework", ("Angular.js", "AngularJS")),
    _technology("Vue", "Framework", ("Vue.js", "VueJS")),
    _technology("Svelte", "Framework"),
    _technology("Next.js", "Framework", ("NextJS",), "React"),
    _technology("Nuxt", "Framework", ("Nuxt.js",), "Vue"),
    _technology("Node.js", "Runtime", ("NodeJS",), "JavaScript"),
    _technology("Express", "Framework", ("Express.js", "ExpressJS"), "Node.js"),
    _technology("Django", "Framework", parent="Python"),
    _technology("Flask", "Framework", parent="Python"),
    _technology("FastAPI", "Framework", parent="Python"),
    _technology("Spring", "Framework", ("Spring Boot",), "Java"),
    _technology("ASP.NET", "Framework", (".NET", "Dotnet"), "C#"),
    _technology("Laravel", "Framework", parent="PHP"),
    _technology("Ruby on Rails", "Framework", ("Rails",), "Ruby"),
    _technology("Tailwind CSS", "Framework", ("Tailwind",), "CSS"),
    _technology("Bootstrap", "Framework", parent="CSS"),
    _technology("Material UI", "Framework", ("MUI",), "React"),
    # Data and databases
    _technology("SQL", "Database"),
    _technology("MySQL", "Database", parent="SQL"),
    _technology("PostgreSQL", "Database", ("Postgres",), "SQL"),
    _technology("SQLite", "Database", parent="SQL"),
    _technology("Oracle Database", "Database", ("Oracle DB",)),
    _technology("Microsoft SQL Server", "Database", ("MS SQL", "MSSQL")),
    _technology("MongoDB", "Database", ("Mongo",)),
    _technology("Redis", "Database"),
    _technology("Cassandra", "Database"),
    _technology("DynamoDB", "Database"),
    _technology("Elasticsearch", "Database", ("ElasticSearch",)),
    _technology("Firebase", "Backend Platform"),
    _technology("Supabase", "Backend Platform"),
    _technology("GraphQL", "API Technology"),
    _technology("REST API", "API Technology", ("REST APIs", "RESTful API")),
    _technology("Prisma", "Database Tool"),
    _technology("SQLAlchemy", "Database Tool", parent="Python"),
    _technology("Mongoose", "Database Tool", parent="MongoDB"),
    # AI, data and computer science
    _technology("Machine Learning", "AI/ML", ("ML",)),
    _technology("Deep Learning", "AI/ML", ("DL",), "Machine Learning"),
    _technology("Artificial Intelligence", "AI/ML", ("AI",)),
    _technology("Natural Language Processing", "AI/ML", ("NLP",)),
    _technology("Computer Vision", "AI/ML"),
    _technology("Generative AI", "AI/ML", ("GenAI",)),
    _technology("Pandas", "AI/ML", parent="Python"),
    _technology("NumPy", "AI/ML", ("Numpy",), "Python"),
    _technology("SciPy", "AI/ML", parent="Python"),
    _technology("Scikit-learn", "AI/ML", ("sklearn",), "Machine Learning"),
    _technology("Random Forest", "AI/ML", parent="Machine Learning"),
    _technology("XGBoost", "AI/ML", parent="Machine Learning"),
    _technology("LightGBM", "AI/ML", parent="Machine Learning"),
    _technology("Linear Regression", "AI/ML", parent="Machine Learning"),
    _technology("Logistic Regression", "AI/ML", parent="Machine Learning"),
    _technology("Support Vector Machine", "AI/ML", ("SVM",), "Machine Learning"),
    _technology("K-Nearest Neighbors", "AI/ML", ("KNN",), "Machine Learning"),
    _technology("Convolutional Neural Network", "AI/ML", ("CNN",), "Deep Learning"),
    _technology("Recurrent Neural Network", "AI/ML", ("RNN",), "Deep Learning"),
    _technology("TensorFlow", "AI/ML", ("Keras",), "Deep Learning"),
    _technology("PyTorch", "AI/ML", parent="Deep Learning"),
    _technology("Jupyter", "Tool", ("Jupyter Notebook",)),
    _technology("OpenCV", "AI/ML", parent="Computer Vision"),
    _technology("Hugging Face", "AI/ML"),
    _technology("LangChain", "AI/ML"),
    _technology("RAG", "AI/ML", ("Retrieval Augmented Generation",)),
    _technology("LLM", "AI/ML", ("Large Language Model",)),
    _technology("Data Analysis", "Computer Science"),
    _technology("Data Science", "Computer Science"),
    _technology("Data Structures", "Computer Science"),
    _technology("Algorithms", "Computer Science"),
    _technology("Object-Oriented Programming", "Computer Science", ("OOP",)),
    # Cloud, DevOps and tools
    _technology("AWS", "Cloud"),
    _technology("Microsoft Azure", "Cloud", ("Azure",)),
    _technology("Google Cloud", "Cloud", ("GCP",)),
    _technology("Amazon EC2", "Cloud", ("EC2",), "AWS"),
    _technology("Amazon S3", "Cloud", ("S3",), "AWS"),
    _technology("AWS Lambda", "Cloud", ("Lambda",), "AWS"),
    _technology("Microsoft Azure Functions", "Cloud", ("Azure Functions",), "Microsoft Azure"),
    _technology("Docker", "DevOps"),
    _technology("Kubernetes", "DevOps", ("K8s",)),
    _technology("Terraform", "DevOps"),
    _technology("Ansible", "DevOps"),
    _technology("Jenkins", "DevOps"),
    _technology("GitHub Actions", "DevOps"),
    _technology("GitLab CI/CD", "DevOps", ("GitLab CI",)),
    _technology("CI/CD", "DevOps"),
    _technology("Linux", "Operating System"),
    _technology("Git", "Tool"),
    _technology("GitHub", "Tool"),
    _technology("GitLab", "Tool"),
    _technology("Bitbucket", "Tool"),
    _technology("Postman", "Tool"),
    _technology("Swagger", "Tool", ("OpenAPI",)),
    _technology("Nginx", "DevOps"),
    _technology("Apache", "DevOps"),
    _technology("Prometheus", "DevOps"),
    _technology("Grafana", "DevOps"),
    _technology("RabbitMQ", "Messaging"),
    _technology("Apache Kafka", "Messaging", ("Kafka",)),
    _technology("WebSocket", "Web Technology", ("WebSockets",)),
    _technology("JWT", "Security"),
    _technology("OAuth", "Security", ("OAuth 2.0",)),
    _technology("Blockchain", "Blockchain"),
    _technology("Ethereum", "Blockchain"),
    _technology("Solidity", "Blockchain"),
)

TECHNOLOGY_BY_NAME = {item.name.casefold(): item for item in TECHNOLOGIES}
ALIASES = sorted(
    (
        (alias, item)
        for item in TECHNOLOGIES
        for alias in item.aliases
    ),
    key=lambda pair: len(pair[0]),
    reverse=True,
)

RELATION_PATTERNS = (
    ("uses", re.compile(
        r"\b(?:using|uses|use|with|built with|developed with|"
        r"developed using|implemented using|powered by)\b",
        re.IGNORECASE,
    )),
    ("deployed_with", re.compile(
        r"\b(?:deployed|deployment|hosted)\b.{0,30}\b(?:using|on|with)\b",
        re.IGNORECASE,
    )),
    ("trained_with", re.compile(
        r"\b(?:trained|training|model)\b.{0,40}\b(?:using|with|on)\b",
        re.IGNORECASE,
    )),
)


def _sentences(text: str) -> list[str]:
    return [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", text)
        if sentence.strip()
    ]


def _find_technology_mentions(text: str) -> list[tuple[Technology, str, int, int]]:
    mentions: list[tuple[Technology, str, int, int]] = []
    occupied: list[tuple[int, int]] = []
    for alias, item in ALIASES:
        for match in re.finditer(
            rf"(?<!\w){re.escape(alias)}(?!\w)",
            text,
            re.IGNORECASE,
        ):
            span = match.span()
            if any(start < span[1] and span[0] < end for start, end in occupied):
                continue
            occupied.append(span)
            mentions.append((item, match.group(0), span[0], span[1]))
    return sorted(mentions, key=lambda mention: mention[2])


def _extract_projects(text: str, technologies: list[ExtractedSkill]) -> list[ExtractedProject]:
    project_lines: list[str] = []
    in_projects = False
    for line in text.splitlines():
        cleaned = line.strip()
        heading = re.sub(r"[^a-z ]", "", cleaned.casefold()).strip()
        if heading in {"projects", "academic projects", "personal projects", "project"}:
            in_projects = True
            continue
        if in_projects and heading in {
            "education", "experience", "skills", "technical skills",
            "certifications", "achievements",
        }:
            break
        if in_projects and cleaned:
            project_lines.append(cleaned.lstrip("-*0123456789. "))

    if not project_lines:
        project_lines = [
            sentence for sentence in _sentences(text)
            if re.search(r"\b(?:built|developed|created|designed|implemented)\b", sentence, re.I)
        ]

    if not project_lines:
        return []

    description = " ".join(project_lines[:4])
    project_name = project_lines[0].rstrip(":")[:120]
    if len(project_name.split()) > 12:
        project_name = "Technical project"
    used = [
        skill.name for skill in technologies
        if re.search(rf"(?<!\w){re.escape(skill.name)}(?!\w)", description, re.I)
    ]
    return [
        ExtractedProject(
            name=project_name or "Technical project",
            description=description,
            technologies=used,
        )
    ]


def analyze_skills_locally(text: str) -> dict:
    """Analyze skills and explicit technology relationships without an API."""
    if not text or not text.strip():
        raise ValueError("Text cannot be empty.")

    safe_text = redact_contact_information(text)[:MAX_INPUT_CHARACTERS]
    mentions = _find_technology_mentions(safe_text)
    skills: list[ExtractedSkill] = []
    seen: set[str] = set()
    relationships: list[dict[str, str]] = []

    for item, matched_text, start, end in mentions:
        key = item.name.casefold()
        if key not in seen:
            seen.add(key)
            evidence = safe_text[max(0, start - 60):min(len(safe_text), end + 60)].strip()
            skills.append(
                ExtractedSkill(
                    name=item.name,
                    category=item.category,
                    evidence=evidence,
                    evidence_type="explicit",
                )
            )
        if item.parent and item.parent.casefold() in TECHNOLOGY_BY_NAME:
            relationships.append({
                "subject": item.name,
                "relation": "built_on_or_used_with",
                "object": item.parent,
                "evidence": matched_text,
            })

    for sentence in _sentences(safe_text):
        sentence_mentions = _find_technology_mentions(sentence)
        if len(sentence_mentions) < 2:
            continue
        if any(pattern.search(sentence) for _, pattern in RELATION_PATTERNS):
            anchor = sentence_mentions[0][0].name
            for item, matched_text, _, _ in sentence_mentions[1:]:
                relationships.append({
                    "subject": anchor,
                    "relation": "uses",
                    "object": item.name,
                    "evidence": sentence,
                })

    unique_relationships = list({
        (row["subject"], row["relation"], row["object"]): row
        for row in relationships
    }.values())
    projects = _extract_projects(safe_text, skills)
    summary = (
        f"Detected {len(skills)} explicit technology skills"
        + (f" across {len(projects)} project description(s)." if projects else ".")
    )
    result = SkillAnalysis(
        skills=skills,
        projects=projects,
        summary=summary,
    ).model_dump()
    result["relationships"] = unique_relationships
    result["provider"] = "local"
    return result
