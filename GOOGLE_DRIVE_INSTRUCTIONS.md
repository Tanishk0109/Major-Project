# 📂 Using Google Drive Links for Resume Scoring

The backend now supports Google Drive links! It automatically converts Google Drive sharing links to direct download URLs.

---

## 🔧 How to Get Google Drive Resume Links

### **Step 1: Upload Resume to Google Drive**
1. Go to [Google Drive](https://drive.google.com)
2. Upload your resume PDF
3. Right-click the file → Click "Get link"
4. Set permissions to "Anyone with the link can view"
5. Click "Copy link"

### **Step 2: Use the Link in Excel**

The backend supports these Google Drive URL formats:

✅ **Sharing link:** 
```
https://drive.google.com/file/d/1a2b3c4d5e6f7g8h9i0j/view?usp=sharing
```

✅ **Open link:**
```
https://drive.google.com/open?id=1a2b3c4d5e6f7g8h9i0j
```

✅ **Direct download link:**
```
https://drive.google.com/uc?export=download&id=1a2b3c4d5e6f7g8h9i0j
```

**All formats are automatically converted to direct download URLs!**

---

## 📊 Excel File Format with Google Drive

### **Example Excel:**

| name | resume_url |
|------|------------|
| John Doe | https://drive.google.com/file/d/ABC123XYZ/view |
| Jane Smith | https://drive.google.com/open?id=DEF456UVW |
| Bob Johnson | https://drive.google.com/uc?export=download&id=GHI789RST |

---

## 🧪 Testing with Local Resumes (Without Google Drive)

If you want to test locally without uploading to Google Drive:

### **Step 1: Start the Resume Server**
```bash
cd Major-Project
python serve_resumes.py
```

This starts a local server on `http://localhost:8888` serving the mock resumes.

### **Step 2: Use the Test Excel File**
Use: `test_candidates_with_real_resumes.xlsx`

This file has local URLs like `http://localhost:8888/alice_chen_resume.pdf`

### **Step 3: Test the Scoring**
1. Go to http://localhost:5173
2. Login
3. Navigate to Resume Profile
4. Upload `test_candidates_with_real_resumes.xlsx`
5. Paste the job description from `SAMPLE_JOB_DESCRIPTION.txt`
6. Click "Score Resumes"

---

## ✅ What Changed in the Backend

### **1. Google Drive URL Conversion**
Added `convert_google_drive_url()` function that:
- Detects Google Drive URLs
- Extracts the file ID
- Converts to direct download format

### **2. Better Logging**
- Shows original URL vs converted URL
- Logs text extraction length
- Shows sample of extracted text
- Warns if no text was found

### **3. Configuration in .env**
```env
LINK_FETCH_MODE=open
LINK_MAX_BYTES=10485760
LINK_CONNECT_TIMEOUT=10
LINK_READ_TIMEOUT=30
```

---

## 🔍 Debugging Download Issues

If resumes aren't downloading:

### **Check Backend Logs**
Look for messages like:
```
Downloaded resume for Alice Chen: extracted 1234 characters from 5678 bytes
```

### **Test URL Manually**
Copy a URL from your Excel and try to download it in a browser:
- If it downloads = URL is good
- If it asks for login = File is not publicly shared
- If it 404s = File was deleted or link is wrong

### **Google Drive Permissions**
Make sure:
- File is set to "Anyone with the link can view"
- File hasn't been deleted
- You copied the full URL (including the file ID)

---

## 📝 Example with Real Google Drive Links

### **Step 1: Upload 3 resumes to Google Drive**
- senior_python_dev.pdf
- junior_developer.pdf
- java_developer.pdf

### **Step 2: Get sharing links for each**
Example:
```
https://drive.google.com/file/d/1aBcDeFgHiJkLmNoPqRsTuVwXyZ123456/view?usp=sharing
https://drive.google.com/file/d/7aBcDeFgHiJkLmNoPqRsTuVwXyZ789012/view?usp=sharing
https://drive.google.com/file/d/3aBcDeFgHiJkLmNoPqRsTuVwXyZ345678/view?usp=sharing
```

### **Step 3: Create Excel:**
```
name,resume_url
Senior Developer,https://drive.google.com/file/d/1aBcDeFgHiJkLmNoPqRsTuVwXyZ123456/view
Junior Developer,https://drive.google.com/file/d/7aBcDeFgHiJkLmNoPqRsTuVwXyZ789012/view
Java Developer,https://drive.google.com/file/d/3aBcDeFgHiJkLmNoPqRsTuVwXyZ345678/view
```

### **Step 4: Upload and Score!**

---

## ⚠️ Common Issues

### **Issue: "Host is not in allowlist"**
**Solution:** Set `LINK_FETCH_MODE=open` in `.env` (already done)

### **Issue: "No text extracted"**
**Possible causes:**
- PDF is image-only (scanned document)
- PDF is corrupted
- Wrong file type (not a PDF)

**Solution:** Make sure PDFs have actual text (not just images)

### **Issue: "Failed to download"**
**Possible causes:**
- Google Drive file not publicly shared
- Network/firewall issues
- File was deleted

**Solution:** Check file permissions and test URL in browser

---

## 🎯 Best Practices

1. **Use direct PDF links when possible** (faster)
2. **Make sure PDFs have extractable text** (not scanned images)
3. **Keep file sizes under 10MB** (backend limit)
4. **Use consistent file naming** for easier tracking
5. **Test with 1-2 resumes first** before uploading large batches

---

**Happy Scoring! 🚀**
