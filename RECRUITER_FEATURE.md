# 🎯 Recruiter Resume Screening Feature

## Overview

The Recruiter feature allows you to automatically score and rank multiple candidate resumes against a Job Description (JD) using AI-powered matching.

## Features

✅ **Bulk Resume Processing** - Upload Excel file with resume links  
✅ **AI-Powered Scoring** - Google Gemini analyzes each resume against JD  
✅ **Detailed Analysis** - Skills matching, experience evaluation, strengths & gaps  
✅ **Smart Recommendations** - Hire / Interview / Maybe / Reject  
✅ **Automatic Ranking** - Candidates sorted by match score  
✅ **In-Memory Caching** - Secure temporary storage, no disk writes  

---

## API Endpoints

### 1. Score Single Resume

**Endpoint:** `POST /api/recruiter/score-single`

Upload a single resume and get detailed scoring.

**Request:**
- `resume`: PDF/DOCX file (max 10MB)
- `job_description`: Text describing the role

**Response:**
```json
{
  "success": true,
  "filename": "john_doe_resume.pdf",
  "score": {
    "overall_score": 85,
    "skills_score": 82,
    "experience_score": 88,
    "matched_skills": [
      {
        "skill": "Python",
        "found": true,
        "evidence": "5 years of Python development...",
        "match_strength": "strong"
      }
    ],
    "strengths": [
      "Strong Python and Django experience",
      "Led team of 5 developers"
    ],
    "gaps": [
      "No AWS certification mentioned",
      "Limited CI/CD experience"
    ],
    "summary": "Strong candidate with excellent Python skills...",
    "recommendation": "Interview"
  }
}
```

---

### 2. Score Bulk Resumes from Excel

**Endpoint:** `POST /api/recruiter/score-bulk`

Upload Excel file with resume links and score all candidates.

**Request:**
- `excel_file`: Excel (.xlsx, .xls) or CSV file (max 5MB)
- `job_description`: Text describing the role

**Excel File Format:**

| Required Columns | Description |
|------------------|-------------|
| `name` or `candidate_name` | Candidate identifier |
| `resume_url` or `url` | Direct link to resume PDF |

**Optional Columns:**
- `email`, `phone`, etc. (for reference only)

**Example Excel:**

| name | resume_url | email | phone |
|------|------------|-------|-------|
| John Doe | https://example.com/resumes/john.pdf | john@email.com | 123-456-7890 |
| Jane Smith | https://example.com/resumes/jane.pdf | jane@email.com | 234-567-8901 |

**Response:**
```json
{
  "success": true,
  "excel_filename": "candidates.xlsx",
  "results": {
    "total_resumes": 10,
    "successful_downloads": 9,
    "failed_downloads": 1,
    "processed_at": "2024-11-20T10:30:00Z",
    "scores": [
      {
        "identifier": "John Doe",
        "url": "https://example.com/resumes/john.pdf",
        "overall_score": 92,
        "skills_score": 90,
        "experience_score": 94,
        "recommendation": "Hire",
        "summary": "Exceptional candidate...",
        "strengths": ["..."],
        "gaps": ["..."]
      },
      {
        "identifier": "Jane Smith",
        "overall_score": 78,
        "recommendation": "Interview"
      }
    ],
    "errors": [
      {
        "identifier": "Mike Johnson",
        "url": "https://example.com/invalid.pdf",
        "error": "Failed to download: 404 Not Found"
      }
    ]
  }
}
```

---

## Scoring System

### Overall Score (0-100)

| Score Range | Recommendation | Meaning |
|-------------|----------------|---------|
| 90-100 | **Hire** | Exceptional match, highly recommended |
| 70-89 | **Interview** | Strong match, worth discussion |
| 50-69 | **Maybe** | Some potential but notable gaps |
| 30-49 | **Maybe** | Weak match, significant gaps |
| 0-29 | **Reject** | Poor match, not recommended |

### Components

1. **Skills Score (0-100)**: Percentage of required skills found in resume
2. **Experience Score (0-100)**: How well experience matches requirements
3. **Overall Score**: Holistic evaluation considering all factors

---

## How to Use

### Method 1: Using cURL

#### Single Resume:
```bash
curl -X POST "http://127.0.0.1:8000/api/recruiter/score-single" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -F "resume=@/path/to/resume.pdf" \
  -F "job_description=We are looking for a Senior Python Developer with 5+ years experience in Django, REST APIs, and AWS..."
```

#### Bulk Resumes:
```bash
curl -X POST "http://127.0.0.1:8000/api/recruiter/score-bulk" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -F "excel_file=@candidates.xlsx" \
  -F "job_description=We are looking for a Senior Python Developer..."
```

### Method 2: Using Python

```python
import requests

# Login first
login_response = requests.post(
    "http://127.0.0.1:8000/api/auth/login",
    json={"email": "admin@blockintel.org", "password": "Admin123456!"}
)
token = login_response.json()["access_token"]

# Score bulk resumes
with open("candidates.xlsx", "rb") as excel_file:
    response = requests.post(
        "http://127.0.0.1:8000/api/recruiter/score-bulk",
        headers={"Authorization": f"Bearer {token}"},
        files={"excel_file": excel_file},
        data={
            "job_description": """
            Senior Python Developer
            
            Requirements:
            - 5+ years Python development
            - Django or Flask framework
            - REST API design
            - PostgreSQL or MongoDB
            - AWS or Azure cloud
            - Git version control
            
            Nice to have:
            - Machine Learning experience
            - Docker/Kubernetes
            - Team leadership
            """
        }
    )

results = response.json()
print(f"Processed {results['results']['total_resumes']} resumes")

# Display top 5 candidates
for candidate in results['results']['scores'][:5]:
    print(f"{candidate['identifier']}: {candidate['overall_score']} - {candidate['recommendation']}")
```

---

## Configuration

### Environment Variables (backend/.env)

```ini
# AI Configuration
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.8-flash

# Resume Link Security
LINK_FETCH_MODE=allowlist
LINK_ALLOWED_HOSTS=example.com,*.company.com,gateway.pinata.cloud
LINK_MAX_BYTES=10485760
LINK_CONNECT_TIMEOUT=5
LINK_READ_TIMEOUT=15

# Cache Settings
RESUME_CACHE_TTL_MINUTES=15
RESUME_CACHE_MAX_ENTRIES=100
```

### Security Configuration

**`LINK_FETCH_MODE`:**
- `allowlist`: Only download from allowed hosts (recommended)
- `public`: Allow any public IP address

**`LINK_ALLOWED_HOSTS`:**
Comma-separated list of allowed domains. Supports wildcards:
```
example.com,*.company.com,gateway.pinata.cloud
```

---

## Limits & Constraints

| Item | Limit | Reason |
|------|-------|--------|
| Max resumes per batch | 50 | API rate limits |
| Resume file size | 10MB | Performance |
| Excel file size | 5MB | Performance |
| Concurrent downloads | 5 | Prevent overwhelming servers |
| Cache TTL | 15 minutes | Memory management |
| Text analysis | 12,000 chars | Gemini API limits |

---

## Sample Excel Template

Download the sample template: `backend/sample_resume_links_template.csv`

Or create your own with these columns:

```csv
name,resume_url,email,phone
John Doe,https://example.com/resumes/john.pdf,john@email.com,123-456-7890
Jane Smith,https://drive.google.com/file/d/ABC/view,jane@email.com,234-567-8901
```

**Supported Resume Sources:**
- Direct PDF links
- Google Drive (public links)
- Dropbox (public links)
- Company career portals
- IPFS gateways (Pinata, etc.)

---

## Troubleshooting

### Issue: "Host not in allowlist"

**Solution:** Add the host to `LINK_ALLOWED_HOSTS` in backend/.env:
```ini
LINK_ALLOWED_HOSTS=example.com,*.company.com,drive.google.com
```

### Issue: "Resume file too large"

**Solution:** Ensure resume PDFs are under 10MB. Optimize large files:
```bash
# Using Ghostscript
gs -sDEVICE=pdfwrite -dCompatibilityLevel=1.4 -dPDFSETTINGS=/ebook \
   -dNOPAUSE -dQUIET -dBATCH -sOutputFile=output.pdf input.pdf
```

### Issue: "Failed to extract text"

**Possible causes:**
- Scanned PDF without OCR
- Password-protected PDF
- Corrupted file

**Solution:** Use OCR-enabled PDFs or convert images to text first.

### Issue: "Gemini API rate limit"

**Solution:**
- Reduce batch size
- Add delay between batches
- Upgrade Gemini API quota

---

## Best Practices

### 1. Writing Good Job Descriptions

**Good JD:**
```
Senior Full-Stack Developer

Required Skills:
- JavaScript/TypeScript (5+ years)
- React.js (3+ years)
- Node.js and Express
- PostgreSQL or MongoDB
- REST API design
- Git version control

Experience:
- Built and deployed production applications
- Worked in Agile teams
- Code review experience

Nice to Have:
- Next.js or Remix
- AWS or GCP
- Docker/Kubernetes
- Team leadership
```

**Bad JD:**
```
We need a developer who knows everything.
```

### 2. Preparing Resume Links

- ✅ Use direct download links
- ✅ Ensure files are publicly accessible
- ✅ Test links before bulk upload
- ❌ Don't use password-protected files
- ❌ Don't use links requiring authentication

### 3. Interpreting Results

- **90-100**: Exceptional - fast-track to interview
- **70-89**: Strong - schedule interview
- **50-69**: Review strengths/gaps before deciding
- **Below 50**: Likely not a good fit

Review the AI analysis but use human judgment for final decisions.

---

## Example Workflow

1. **Collect Resumes**: Gather resume links in Excel
2. **Write JD**: Create detailed job description
3. **Upload & Score**: Use bulk scoring API
4. **Review Top Candidates**: Focus on scores 70+
5. **Read AI Analysis**: Check strengths and gaps
6. **Schedule Interviews**: Contact top candidates
7. **Iterate**: Refine JD based on results

---

## API Documentation

Full interactive API docs: http://127.0.0.1:8000/docs#/recruiter

---

## Support

For issues or questions:
1. Check logs: `backend/logs/`
2. Review API docs: http://127.0.0.1:8000/docs
3. Check GEMINI_API_KEY configuration
4. Verify resume links are accessible

---

## Future Enhancements

Planned features:
- 📊 Export results to Excel/PDF
- 📧 Email notifications
- 🔄 Resume deduplication
- 📈 Analytics dashboard
- 🎯 Custom scoring weights
- 💾 Save screening sessions

---

**Built with ❤️ using Google Gemini AI**
