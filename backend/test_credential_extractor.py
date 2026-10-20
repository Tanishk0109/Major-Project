
from app.credential_extractor import extract_credential_fields


sample_text = """
Atla Raja Tanishk Reddy
Email: tanishk@example.com
PROFILE
Computer Science undergraduate

EDUCATION
Siddaganga Institute of Technology, Tumkur
2023 – Present
B.E. in Computer Science and Engineering

TECHNICAL SKILLS
Python, C++, JavaScript, React.js, Node.js, MongoDB, Docker, Linux
"""

result = extract_credential_fields(sample_text)

print("\n--- Extracted Credential Fields ---")

for field, value in result.items():
    print(f"{field}: {value}")

assert result["student_name"] == "Atla Raja Tanishk Reddy"
assert result["institution_name"] == "Siddaganga Institute of Technology, Tumkur"
assert result["degree"] is not None
assert result["branch"] == "Computer Science and Engineering"
assert "Python" in result["skills_explicitly_mentioned"]

print("\nAll extraction tests passed!")
