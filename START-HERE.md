# 🚀 BlockIntel - Quick Start Guide

## ✅ Setup Complete!

All dependencies have been installed and configured. Your project is ready to run!

## 📋 Prerequisites Status

✅ MongoDB 7.0.4 (Portable) - Installed  
✅ Python 3.14.6 + Virtual Environment - Configured  
✅ Node.js 22.23.5 (Portable) - Installed  
✅ All dependencies installed  
✅ Smart contract artifacts created  
✅ Admin user created  

## 🎯 How to Run the Application

You need to run **3 services** in separate terminal windows:

### Terminal 1: Start MongoDB

```bash
cd "c:\Users\PavansaiPavansai\MAJOR\Major-Project"
start-mongodb.bat
```

**Or manually:**
```bash
mongodb\bin\mongod.exe --dbpath mongodb\data --logpath mongodb\log\mongod.log --port 27017
```

---

### Terminal 2: Start Backend (FastAPI)

```bash
cd "c:\Users\PavansaiPavansai\MAJOR\Major-Project"
start-backend.bat
```

**Or manually:**
```bash
cd backend
.venv\Scripts\activate
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend will be available at: http://127.0.0.1:8000  
API Documentation: http://127.0.0.1:8000/docs

---

### Terminal 3: Start Frontend (React + Vite)

```bash
cd "c:\Users\PavansaiPavansai\MAJOR\Major-Project"
start-frontend.bat
```

**Or manually:**
```bash
cd frontend
..\node-v22.23.5-win-x64\node.exe node_modules\vite\bin\vite.js
```

Frontend will be available at: http://localhost:5173

---

## 🔐 Login Credentials

**Admin Account:**
- Email: `admin@blockintel.org`
- Password: `Admin123456!`

---

## 🌐 Access URLs

| Service | URL |
|---------|-----|
| **Frontend Application** | http://localhost:5173 |
| **Backend API** | http://127.0.0.1:8000 |
| **API Documentation** | http://127.0.0.1:8000/docs |
| **MongoDB** | mongodb://localhost:27017 |

---

## ⚠️ Important Notes

### Node.js Version Issue
- Your system has Node.js 16.13.1 installed globally
- **The frontend REQUIRES Node.js 22+**
- We've installed a portable Node.js 22.23.5 in the project directory
- **Always use the startup scripts** or the full path to the portable Node.js

### Why You See the Error

If you see this error:
```
SyntaxError: The requested module 'node:fs/promises' does not provide an export named 'constants'
```

It means you're running the frontend with Node.js 16 instead of Node.js 22.

**Solution:** Use `start-frontend.bat` or the full path:
```bash
node-v22.23.5-win-x64\node.exe node_modules\vite\bin\vite.js
```

---

## 🛠️ Troubleshooting

### MongoDB won't start
- Check if port 27017 is already in use
- Check `mongodb\log\mongod.log` for errors

### Backend fails to start
- Make sure MongoDB is running first
- Check if port 8000 is already in use
- Verify `.env` file exists in `backend/` directory

### Frontend shows Node.js error
- **Do NOT use** `npm run dev` with the global Node installation
- **Always use** `start-frontend.bat` or the portable Node.js 22

### Check if services are running
```bash
netstat -ano | findstr ":27017 :8000 :5173"
```

---

## 📚 Features

- 🔒 Blockchain-Based Credential Verification (Ethereum Sepolia)
- 📜 Smart Contract Registration & Revocation
- 🤖 AI Skill Extraction (Google Gemini)
- 🧾 Resume Profile & Linked Certificate Verification
- 📄 PDF Inspection & OCR Support
- 🛡️ Secure RBAC with JWT Authentication
- 📊 Comprehensive Audit Trail

---

## 🎓 Next Steps

1. Open http://localhost:5173 in your browser
2. Login with the admin credentials
3. Try uploading a certificate for verification
4. Explore the AI skill extraction features
5. Register new credentials on the blockchain

---

## 📞 Support

If you encounter issues:
1. Check that all 3 services are running
2. Verify you're using Node.js 22 for the frontend
3. Check the console logs for error messages
4. Refer to the main README.md for detailed documentation

**Happy verifying! 🎉**
