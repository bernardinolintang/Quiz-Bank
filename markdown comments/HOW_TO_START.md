# 🚀 How to Start QuizArena

## Quick Start (3 Steps)

### **Step 1: Start Database** ✅ (Already Running!)
```powershell
.\start-database.ps1
```
**Status:** ✅ Database is running on port 5432

---

### **Step 2: Start Backend**
Open **Terminal 1** and run:
```powershell
cd C:\Users\linta\backend
python app.py
```

**Wait for this message:**
```
* Running on http://127.0.0.1:8000
Press CTRL+C to quit
```

**⏱️ Note:** Backend takes 30-60 seconds to start (loading AI models)

---

### **Step 3: Start Frontend**
Open **Terminal 2** (new terminal) and run:
```powershell
cd C:\Users\linta\backend
.\start-frontend.ps1
```

**Wait for:**
```
You can now view your Streamlit app in your browser.
Local URL: http://localhost:8501
```

---

## 🌐 Open in Browser

Navigate to: **http://localhost:8501**

You should see the QuizArena home page!

---

## 📝 Sign Up & Test

1. Click **"Signup"** in the sidebar
2. Fill in the form:
   - First Name: `John`
   - Last Name: `Doe`
   - Username: `johndoe`
   - Email: `john@example.com`
   - Password: `testpass123` (8-50 characters)
   - Date of Birth: `2000-01-01`
   - Institution: `National University of Singapore`
3. Click **"Sign Up"**
4. You should see: ✅ "Account created successfully!"

---

## 🔍 Verify Your Signup

Check the database:
```powershell
.\view-users.ps1
```

You should see your user account!

---

## 🛑 How to Stop

**Stop Frontend (Terminal 2):**
Press `Ctrl+C`

**Stop Backend (Terminal 1):**
Press `Ctrl+C`

**Stop Database:**
```powershell
docker-compose down
```

---

## ⚡ Quick Restart

If something goes wrong:

1. **Kill all Python processes:**
```powershell
taskkill /F /IM python.exe 2>$null
```

2. **Restart backend:**
```powershell
python app.py
```

3. **Restart frontend:**
```powershell
.\start-frontend.ps1
```

---

## 📊 System Status Check

### Check Database:
```powershell
docker ps | Select-String "backend-db"
```
Should show: `backend-db-1` with status `Up`

### Check Backend:
```powershell
Invoke-WebRequest -Uri "http://localhost:8000/health"
```
Should return: `StatusCode : 200`

### Check Frontend:
```powershell
Invoke-WebRequest -Uri "http://localhost:8501"
```
Should return: `StatusCode : 200`

---

## 🎯 Full System Architecture

```
┌─────────────────────────────────────────────────────┐
│                    Your Browser                      │
│              http://localhost:8501                   │
└─────────────────────┬───────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────┐
│              Streamlit Frontend                      │
│                 (Port 8501)                          │
│          frontend/pages/*.py                         │
└─────────────────────┬───────────────────────────────┘
                      │ HTTP Requests
                      ▼
┌─────────────────────────────────────────────────────┐
│               Flask Backend                          │
│                 (Port 8000)                          │
│                  app.py                              │
│         /auth/signup, /auth/login                    │
└─────────────────────┬───────────────────────────────┘
                      │ SQL Queries
                      ▼
┌─────────────────────────────────────────────────────┐
│            PostgreSQL Database                       │
│                 (Port 5432)                          │
│           Container: backend-db-1                    │
│              Database: quizbank                      │
│               Table: users                           │
└─────────────────────────────────────────────────────┘
```

---

## 🐛 Troubleshooting

### Backend Won't Start

**Problem:** Backend imports taking too long or failing

**Solution:**
```powershell
# Wait patiently (30-60 seconds for AI model loading)
# Or check for errors in terminal
```

### Frontend Can't Connect

**Problem:** `Cannot connect to backend server`

**Solution:**
1. Make sure backend is running (check Terminal 1)
2. Verify: `Invoke-WebRequest http://localhost:8000/health`
3. If not running, start backend first

### Database Not Running

**Problem:** `could not connect to server`

**Solution:**
```powershell
# Check Docker Desktop is running
Get-Process "Docker Desktop"

# Start database
.\start-database.ps1

# Verify
Test-NetConnection localhost -Port 5432
```

### Port Already in Use

**Problem:** `Address already in use`

**Solution:**
```powershell
# Find process using port 8000
netstat -ano | findstr :8000

# Kill the process (replace PID with actual number)
taskkill /F /PID <PID>

# Or kill all Python
taskkill /F /IM python.exe
```

---

## 📖 More Information

- **Database Details:** See `DATABASE_INFO.md`
- **Data Storage:** See `WHERE_IS_DATA_STORED.md`
- **Cleanup Info:** See `CLEANUP_SUMMARY.md`
- **Main README:** See `README.md`

---

## ✅ Success Checklist

- [ ] Docker Desktop running
- [ ] Database started (port 5432)
- [ ] Backend started (port 8000)
- [ ] Frontend started (port 8501)
- [ ] Browser opens to http://localhost:8501
- [ ] Signup page loads
- [ ] Can create account
- [ ] User appears in database

---

**Ready to start? Run the 3 commands above!** 🚀
