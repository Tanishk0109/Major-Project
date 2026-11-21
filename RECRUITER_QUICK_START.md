# 🚀 Recruiter Feature - Quick Start

## ✅ Feature Implemented Successfully!

The recruiter feature for bulk resume screening has been added to BlockIntel!

---

## 📋 What Was Added

### New Backend Components:

1. **`app/resume_scorer.py`** - AI-powered resume scoring against job descriptions
2. **`app/bulk_resume_processor.py`** - Excel parsing and bulk resume processing
3. **`app/routers/recruiter.py`** - REST API endpoints for recruiters

### New Dependencies:
- ✅ pandas - For Excel/CSV processing
- ✅ openpyxl - For Excel file support

---

## 🌐 API Endpoints Available

Base URL: `http://127.0.0.1:8000/api/recruiter/`

### 1. Score Single Resume
```
POST /api/recruiter/score-single
```

Upload one resume PDF and get detailed scoring.

### 2. Score Bulk Resumes
```
POST /api/recruiter/score-bulk
```

Upload Excel file with resume links and score all candidates.

### 3. Health Check
```
GET /api/recruiter/health
```

Check if recruiter service is available.

---

## 📊 How the Scoring Works

### Input:
1. **Job Description** - Text describing the role requirements
2. **Resumes** - Single PDF or Excel file with resume links

### AI Analysis (Google Gemini):
- Extracts skills from resume
- Matches against JD requirements
- Evaluates experience level
- Identifies strengths and gaps
- Generates recommendation

### Output:
```json
{
  "overall_score": 85,          // 0-100
  "skills_score": 82,           // 0-100
  "experience_score": 88,       // 0-100
  "matched_skills": [...],      // Detailed skill matching
  "strengths": [...],           // Top 3-5 strengths
  "gaps": [...],                // Missing qualifications
  "summary": "...",             // 2-3 sentence summary
  "recommendation": "Interview" // Hire/Interview/Maybe/Reject
}
```

---

## 📁 Excel File Format

Your Excel file should have these columns:

| Column Name (any of these) | Required | Description |
|----------------------------|----------|-------------|
| `name` / `candidate_name` / `candidate` | ✅ Yes | Candidate identifier |
| `resume_url` / `url` / `link` | ✅ Yes | Direct link to resume PDF |
| `email`, `phone`, etc. | ❌ Optional | Additional info (for reference) |

### Sample CSV Template:
```csv
name,resume_url,email,phone
John Doe,https://example.com/resumes/john.pdf,john@email.com,123-456-7890
Jane Smith,https://example.com/resumes/jane.pdf,jane@email.com,234-567-8901
```

**Download template**: `backend/sample_resume_links_template.csv`

---

## 🔧 Testing the Feature

### Using cURL:

#### 1. Login first:
```bash
TOKEN=$(curl -s -X POST "http://127.0.0.1:8000/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@blockintel.org","password":"Admin123456!"}' \
  | python -c "import sys, json; print(json.load(sys.stdin)['access_token'])")
```

#### 2. Score single resume:
```bash
curl -X POST "http://127.0.0.1:8000/api/recruiter/score-single" \
  -H "Authorization: Bearer $TOKEN" \
  -F "resume=@path/to/resume.pdf" \
  -F "job_description=Senior Python Developer with 5+ years experience..."
```

#### 3. Score bulk resumes:
```bash
curl -X POST "http://127.0.0.1:8000/api/recruiter/score-bulk" \
  -H "Authorization: Bearer $TOKEN" \
  -F "excel_file=@candidates.xlsx" \
  -F "job_description=Senior Python Developer with 5+ years experience..."
```

---

## 🔐 Security Features

✅ **SSRF Protection** - Only downloads from allowed hosts  
✅ **Size Limits** - Max 10MB per resume  
✅ **In-Memory Cache** - No disk storage, auto-expiry  
✅ **Authentication Required** - JWT token required  
✅ **Rate Limiting** - Prevents abuse  

### Configure Allowed Hosts:

Edit `backend/.env`:
```ini
LINK_FETCH_MODE=allowlist
LINK_ALLOWED_HOSTS=example.com,*.company.com,gateway.pinata.cloud
```

---

## 📈 Scoring Interpretation

| Score Range | Recommendation | Action |
|-------------|----------------|--------|
| 90-100 | **Hire** | Fast-track to interview |
| 70-89 | **Interview** | Schedule interview |
| 50-69 | **Maybe** | Review carefully |
| 0-49 | **Reject** | Not a good fit |

---

## 📖 Full Documentation

For complete documentation, see:
- **`RECRUITER_FEATURE.md`** - Comprehensive guide
- **API Docs**: http://127.0.0.1:8000/docs

---

## 🎯 Example Use Case

**Scenario**: Hiring for Senior Full-Stack Developer

**Steps**:
1. Write detailed JD with required skills
2. Collect resume links in Excel
3. Upload to `/api/recruiter/score-bulk`
4. Review candidates sorted by score
5. Focus on top 70+ scores
6. Read AI analysis for each candidate
7. Schedule interviews with top matches

---

## 🐛 Troubleshooting

### "Gemini API key missing"
- Set `GEMINI_API_KEY` in `backend/.env`

### "Host not in allowlist"
- Add host to `LINK_ALLOWED_HOSTS`

### "Resume file too large"
- Ensure PDFs are under 10MB

### "Cannot extract text"
- Use OCR-enabled PDFs
- Check if password-protected

---

## 🎉 Ready to Use!

The recruiter feature is now live and ready to help you screen candidates efficiently!

**Access the API**: http://127.0.0.1:8000/docs

**Happy recruiting!** 🚀
