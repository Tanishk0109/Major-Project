"""
Test script to demonstrate custom resume scoring algorithm.
Run this to see how the scoring works without AI API.
"""

from app.resume_scorer_custom import score_resume_against_jd

# Sample Job Description
job_description = """
Senior Python Developer

We are looking for an experienced Python developer to join our team.

Requirements:
- 5+ years of experience in Python development
- Strong experience with Django or Flask frameworks
- Knowledge of PostgreSQL or MongoDB databases
- Experience with REST API development
- Familiarity with AWS or Azure cloud platforms
- Bachelor's degree in Computer Science or related field
- Experience with Git version control
- Agile/Scrum methodology experience

Nice to have:
- Docker and Kubernetes experience
- Machine Learning knowledge
- Team leadership experience
"""

# Sample Resume 1 - Strong Match
resume1 = """
John Doe
Senior Software Engineer

Professional Summary:
Experienced Python developer with 7 years of hands-on experience building scalable web applications.
Strong background in backend development, RESTful API design, and cloud infrastructure.

Experience:
Senior Python Developer at Tech Corp (2019-Present)
- Led development of Django-based microservices handling 1M+ requests/day
- Designed and implemented REST APIs consumed by mobile and web clients
- Managed PostgreSQL databases and optimized query performance
- Deployed applications on AWS using Docker containers
- Mentored junior developers and conducted code reviews

Python Developer at StartupXYZ (2017-2019)
- Built Flask applications for data processing
- Worked with MongoDB for document storage
- Implemented CI/CD pipelines using Jenkins
- Collaborated with team using Agile/Scrum methodology

Skills:
Python, Django, Flask, PostgreSQL, MongoDB, REST API, AWS, Docker, Git,
Agile, Scrum, JavaScript, HTML, CSS, Linux

Education:
Bachelor of Science in Computer Science
State University (2017)
"""

# Sample Resume 2 - Moderate Match
resume2 = """
Jane Smith
Software Developer

Summary:
Software developer with 3 years of experience in web development.

Experience:
Software Developer at WebCompany (2021-Present)
- Developed web applications using Python and Flask
- Worked with SQL databases
- Created RESTful APIs
- Used Git for version control

Junior Developer at DigitalAgency (2020-2021)
- Built websites using various technologies
- Worked in a team environment

Skills:
Python, Flask, SQL, JavaScript, HTML, CSS, Git, REST API

Education:
Bachelor of Engineering in Information Technology
Tech Institute (2020)
"""

# Sample Resume 3 - Weak Match
resume3 = """
Bob Johnson
Java Developer

Profile:
Experienced Java developer seeking new opportunities.

Work Experience:
Java Developer at Enterprise Solutions (2018-Present)
- Developed Java applications using Spring Boot
- Worked with Oracle databases
- Implemented web services
- 5 years of experience in Java development

Skills:
Java, Spring Boot, Oracle, Maven, Hibernate, XML, SOAP

Education:
Bachelor in Computer Applications (2018)
"""


def test_scoring():
    """Test the custom scoring algorithm."""

    print("=" * 80)
    print("CUSTOM RESUME SCORING TEST")
    print("=" * 80)
    print()

    print("Job Description:")
    print("-" * 80)
    print(job_description.strip())
    print()

    resumes = [
        ("John Doe - Strong Match", resume1),
        ("Jane Smith - Moderate Match", resume2),
        ("Bob Johnson - Weak Match", resume3)
    ]

    for name, resume in resumes:
        print("=" * 80)
        print(f"CANDIDATE: {name}")
        print("=" * 80)

        try:
            result = score_resume_against_jd(resume, job_description)

            print(f"\n[SCORES]")
            print(f"  Overall Score:    {result['overall_score']}/100")
            print(f"  Skills Score:     {result['skills_score']}/100")
            print(f"  Experience Score: {result['experience_score']}/100")
            print(f"  Education Score:  {result['education_score']}/100")
            print(f"  Keyword Score:    {result['keyword_score']}/100")

            print(f"\n[STRENGTHS]")
            for strength in result['strengths']:
                print(f"  - {strength}")

            print(f"\n[GAPS]")
            for gap in result['gaps']:
                print(f"  - {gap}")

            print(f"\n[SUMMARY]")
            print(f"  {result['summary']}")

            print(f"\n[RECOMMENDATION] {result['recommendation']}")

            print(f"\n[DETAILS]")
            details = result['details']
            print(f"  Skills Found: {details['resume_skills_found']}/{details['jd_skills_required']}")
            print(f"  Match Percentage: {details['skills_match_percentage']}%")
            print(f"  Experience: {details['resume_years']} years (Required: {details['required_years']})")
            print(f"  Education: {', '.join(details['resume_education']) if details['resume_education'] else 'Not specified'}")

            print()

        except Exception as e:
            print(f"[ERROR] {e}")
            print()


if __name__ == "__main__":
    test_scoring()
