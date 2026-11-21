"""
Create mock resume PDFs with technical content for testing.
"""

import os
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch

# Mock resume data with technical skills
MOCK_RESUMES = [
    {
        "name": "Alice Chen",
        "title": "Senior Python Developer",
        "experience": "7 years",
        "skills": ["Python", "Django", "Flask", "PostgreSQL", "AWS", "Docker", "Kubernetes", "REST API", "Git", "Agile"],
        "education": "Bachelor of Science in Computer Science, MIT (2016)",
        "summary": "Experienced Python developer with 7 years of hands-on experience building scalable web applications. Strong background in Django, PostgreSQL, and AWS cloud infrastructure.",
        "work_history": [
            "Senior Python Developer at Tech Corp (2020-Present): Led development of Django-based microservices, managed PostgreSQL databases, deployed on AWS.",
            "Python Developer at StartupXYZ (2017-2020): Built Flask applications, worked with MongoDB, implemented CI/CD pipelines."
        ]
    },
    {
        "name": "Bob Martinez",
        "title": "Full Stack Developer",
        "experience": "5 years",
        "skills": ["Python", "Django", "React", "JavaScript", "PostgreSQL", "MongoDB", "Docker", "Git", "REST API"],
        "education": "Bachelor of Engineering in Software Engineering, Stanford (2018)",
        "summary": "Full-stack developer with 5 years of experience. Proficient in Python/Django backend and React frontend development.",
        "work_history": [
            "Full Stack Developer at WebCo (2019-Present): Developed React/Django applications, managed PostgreSQL databases, worked in Agile teams."
        ]
    },
    {
        "name": "Carol Thompson",
        "title": "Junior Python Developer",
        "experience": "2 years",
        "skills": ["Python", "Flask", "MySQL", "JavaScript", "Git", "REST API"],
        "education": "Bachelor of Science in Information Technology, Berkeley (2021)",
        "summary": "Junior developer with 2 years of Python experience. Eager to learn and grow in backend development.",
        "work_history": [
            "Junior Developer at CodeCorp (2022-Present): Developed Flask APIs, worked with MySQL databases."
        ]
    },
    {
        "name": "David Kim",
        "title": "Senior Software Engineer",
        "experience": "10 years",
        "skills": ["Python", "Django", "Flask", "PostgreSQL", "MongoDB", "AWS", "Azure", "Docker", "Kubernetes", "Terraform", "Jenkins", "Git", "Agile", "Scrum", "Machine Learning", "TensorFlow"],
        "education": "Master of Science in Computer Science, Carnegie Mellon (2013)",
        "summary": "Highly experienced software engineer with 10 years in Python development. Expert in Django, cloud platforms (AWS/Azure), and machine learning.",
        "work_history": [
            "Principal Engineer at BigTech Inc (2018-Present): Architected cloud-native applications, led team of 8 developers, implemented ML models.",
            "Senior Developer at Enterprise Solutions (2014-2018): Built Django microservices, managed AWS infrastructure."
        ]
    },
    {
        "name": "Emma Wilson",
        "title": "Python/AI Engineer",
        "experience": "6 years",
        "skills": ["Python", "Machine Learning", "TensorFlow", "PyTorch", "Django", "PostgreSQL", "AWS", "Docker", "REST API", "Git"],
        "education": "PhD in Machine Learning, MIT (2017)",
        "summary": "AI engineer with strong Python and machine learning background. 6 years of experience building ML-powered applications.",
        "work_history": [
            "AI Engineer at ML Startup (2019-Present): Developed ML models with TensorFlow/PyTorch, deployed on AWS, built Django APIs."
        ]
    },
    {
        "name": "Frank Rodriguez",
        "title": "Java Developer",
        "experience": "8 years",
        "skills": ["Java", "Spring Boot", "Oracle", "Maven", "Hibernate", "XML", "SOAP", "Git"],
        "education": "Bachelor in Computer Applications (2015)",
        "summary": "Experienced Java developer with 8 years in enterprise applications. No Python experience.",
        "work_history": [
            "Java Developer at Enterprise Corp (2016-Present): Developed Spring Boot applications, worked with Oracle databases."
        ]
    }
]


def create_resume_pdf(resume_data, output_path):
    """Create a resume PDF from resume data."""
    c = canvas.Canvas(output_path, pagesize=letter)
    width, height = letter

    y = height - 1*inch

    # Name and Title
    c.setFont("Helvetica-Bold", 20)
    c.drawString(1*inch, y, resume_data["name"])
    y -= 0.3*inch

    c.setFont("Helvetica", 14)
    c.drawString(1*inch, y, resume_data["title"])
    y -= 0.5*inch

    # Summary
    c.setFont("Helvetica-Bold", 12)
    c.drawString(1*inch, y, "Professional Summary")
    y -= 0.2*inch

    c.setFont("Helvetica", 10)
    # Wrap text
    words = resume_data["summary"].split()
    line = ""
    for word in words:
        test_line = line + word + " "
        if c.stringWidth(test_line, "Helvetica", 10) < (width - 2*inch):
            line = test_line
        else:
            c.drawString(1*inch, y, line)
            y -= 0.15*inch
            line = word + " "
    if line:
        c.drawString(1*inch, y, line)
        y -= 0.3*inch

    # Experience
    c.setFont("Helvetica-Bold", 12)
    c.drawString(1*inch, y, f"Experience: {resume_data['experience']}")
    y -= 0.3*inch

    # Work History
    c.setFont("Helvetica-Bold", 12)
    c.drawString(1*inch, y, "Work History")
    y -= 0.2*inch

    c.setFont("Helvetica", 10)
    for work in resume_data["work_history"]:
        # Wrap work history text
        words = work.split()
        line = "• "
        for word in words:
            test_line = line + word + " "
            if c.stringWidth(test_line, "Helvetica", 10) < (width - 2*inch):
                line = test_line
            else:
                c.drawString(1*inch, y, line)
                y -= 0.15*inch
                line = "  " + word + " "
        if line:
            c.drawString(1*inch, y, line)
            y -= 0.2*inch

    y -= 0.1*inch

    # Skills
    c.setFont("Helvetica-Bold", 12)
    c.drawString(1*inch, y, "Technical Skills")
    y -= 0.2*inch

    c.setFont("Helvetica", 10)
    skills_text = ", ".join(resume_data["skills"])
    c.drawString(1*inch, y, skills_text)
    y -= 0.3*inch

    # Education
    c.setFont("Helvetica-Bold", 12)
    c.drawString(1*inch, y, "Education")
    y -= 0.2*inch

    c.setFont("Helvetica", 10)
    c.drawString(1*inch, y, resume_data["education"])

    c.save()
    print(f"Created: {output_path}")


def main():
    """Create all mock resume PDFs."""
    # Create mock_resumes directory
    output_dir = "../mock_resumes"
    os.makedirs(output_dir, exist_ok=True)

    print("Creating mock resume PDFs...")
    print("=" * 80)

    for resume in MOCK_RESUMES:
        filename = f"{resume['name'].replace(' ', '_').lower()}_resume.pdf"
        output_path = os.path.join(output_dir, filename)
        create_resume_pdf(resume, output_path)

    print("=" * 80)
    print(f"Created {len(MOCK_RESUMES)} resume PDFs in {output_dir}/")
    print("\nNext steps:")
    print("1. These PDFs can be used for local testing")
    print("2. Upload them to Google Drive or a file server")
    print("3. Create an Excel file with the URLs")


if __name__ == "__main__":
    main()
