# 🧪 Bulk Resume Scoring - Testing Guide

## 📁 Test Files Provided

### 1. **test_candidates_resume_links.xlsx**
   - Ready-to-use Excel file with 8 test candidates
   - Contains resume links to publicly accessible PDFs
   - Includes columns: name, resume_url, email, phone

### 2. **SAMPLE_JOB_DESCRIPTION.txt**
   - Pre-written job description for Senior Python Developer
   - Copy and paste into the frontend form

---

## 🚀 How to Test the Feature

### **Step 1: Access the Application**
1. Open browser: **http://localhost:5173**
2. Login with your credentials:
   - Email: `admin@blockintel.org`
   - Password: `Admin123456!`

### **Step 2: Navigate to Resume Profile**
1. Click on **"Resume Profile"** in the sidebar
2. Scroll down to the **"Bulk Resume Screening (Recruiter)"** section

### **Step 3: Upload Test Data**

**Excel File:**
- Click on the Excel file upload area
- Select: `test_candidates_resume_links.xlsx`
- You should see "test_candidates_resume_links.xlsx" displayed

**Job Description:**
- Open: `SAMPLE_JOB_DESCRIPTION.txt`
- Copy all the content (Ctrl+A, Ctrl+C)
- Paste into the "Job Description" textarea

### **Step 4: Run the Scoring**
1. Click **"Score Resumes Against JD"** button
2. Wait for processing (usually 10-30 seconds depending on file downloads)
3. View the results!

---

## 📊 What to Expect

### **Results Display:**
Each candidate card will show:

✅ **Overall Score** (0-100)
- 85-100 = 🟢 **Hire**
- 70-84  = 🔵 **Interview**
- 50-69  = 🟡 **Maybe**
- 0-49   = ⚪ **Reject**

📈 **Score Breakdown:**
- Skills Score (40% weight)
- Experience Score (30% weight)
- Education Score (15% weight)
- Keyword Score (15% weight)

💪 **Strengths:**
- What the candidate does well
- Matched skills and qualifications

⚠️ **Gaps:**
- Missing skills or qualifications
- Areas for improvement

📝 **Summary:**
- Overall assessment and recommendation

---

## 🔧 Troubleshooting

### **"Failed Downloads" Errors:**
- Some public PDF links may be temporarily unavailable
- Check internet connection
- URLs must be publicly accessible (no authentication required)

### **"Excel file must have columns...":**
- Make sure Excel has columns named: `name` and `resume_url`
- Column names are case-insensitive
- Alternative names also work: `candidate_name`, `url`, `link`

### **Empty Results:**
- Ensure PDFs actually contain text (not just images)
- Some PDFs may not have extractable text content

---

## 📝 Create Your Own Test File

### **Excel Format:**
```
| name          | resume_url                                |
|---------------|-------------------------------------------|
| John Doe      | https://example.com/resumes/john.pdf      |
| Jane Smith    | https://example.com/resumes/jane.pdf      |
```

### **Required Columns:**
- `name` or `candidate_name` → Candidate identifier
- `resume_url` or `url` or `link` → Direct PDF link

### **Optional Columns:**
- `email` → Contact email
- `phone` → Phone number

---

## 🎯 Tips for Better Results

1. **Job Description Quality:**
   - Be specific about required skills
   - Include years of experience needed
   - Mention education requirements
   - List both technical and soft skills

2. **Resume URLs:**
   - Use direct PDF links (not HTML pages)
   - Ensure URLs are publicly accessible
   - Test URLs in browser first
   - Maximum file size: 10MB per resume

3. **Batch Size:**
   - Maximum 50 resumes per batch
   - For larger batches, split into multiple files

---

## 📞 Support

If you encounter issues:
1. Check browser console (F12) for errors
2. Check backend logs in terminal
3. Verify services are running:
   - Backend: http://127.0.0.1:8000/health
   - Frontend: http://localhost:5173

---

## ✅ Quick Test Checklist

- [ ] Backend running on port 8000
- [ ] Frontend running on port 5173
- [ ] MongoDB running on port 27017
- [ ] Logged in as admin
- [ ] Navigated to Resume Profile page
- [ ] Excel file uploaded
- [ ] Job description pasted
- [ ] Scoring button clicked
- [ ] Results displayed successfully

---

**Happy Testing! 🎉**
