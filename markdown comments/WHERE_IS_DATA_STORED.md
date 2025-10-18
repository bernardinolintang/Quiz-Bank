# 🎯 Quick Answer: Where is Signup Data Stored?

## ✅ Your signup data is stored in:

**PostgreSQL Database**
- 📍 Location: `localhost:5432`
- 🗄️ Database Name: `quizbank`
- 📋 Table: `users`
- 🐳 Container: `backend-db-1`
- 💾 Persistent Storage: Docker volume `backend_db_data`

---

## 📊 Current Status:

### ✅ Database: **RUNNING**
```
Container: backend-db-1
Status: Up and running
Port: 5432 (accessible)
Current Users: 0 (ready for signups!)
```

### ⏳ Backend: **STARTING**
```
Server: Flask on port 8000
Status: Check the new PowerShell window
URL: http://localhost:8000
```

---

## 🚀 To Use the System:

### **1. Check Backend Status**
Look at the new PowerShell window. Wait until you see:
```
* Running on http://127.0.0.1:8000
Press CTRL+C to quit
```

### **2. Start Frontend**
```powershell
.\start-frontend.ps1
```

### **3. Open Browser**
Navigate to: **http://localhost:8501**

### **4. Sign Up!**
1. Click "**Signup**" in the sidebar
2. Fill in your details
3. Your data will be saved to the PostgreSQL database

---

## 🔍 View Your Data After Signup:

### **Method 1: Use the Script**
```powershell
.\view-users.ps1
```

### **Method 2: Direct Database Query**
```powershell
docker exec backend-db-1 psql -U postgres -d quizbank -c "SELECT * FROM users;"
```

### **Method 3: Interactive Database Shell**
```powershell
docker exec -it backend-db-1 psql -U postgres -d quizbank
```
Then run:
```sql
SELECT * FROM users;
```

---

## 📋 User Data Schema:

When you sign up, this information is stored:

| Field | Description | Example |
|-------|-------------|---------|
| `id` | Unique UUID | `user_abc123...` |
| `email` | Your email (unique) | `john@example.com` |
| `username` | Your username (unique) | `johndoe` |
| `password_hash` | Encrypted password | `$2b$12$...` (bcrypt) |
| `first_name` | First name | `John` |
| `last_name` | Last name | `Doe` |
| `dob` | Date of birth | `2000-01-15` |
| `institution` | Institution name | `National University` |
| `role` | User role | `student` (default) |
| `created_at` | Signup timestamp | `2025-10-18 09:00:00` |
| `updated_at` | Last update | `2025-10-18 09:00:00` |

🔐 **Note:** Passwords are **never** stored in plain text! They are encrypted using bcrypt hashing.

---

## 🛠️ Quick Commands:

| Action | Command |
|--------|---------|
| Start Database | `.\start-database.ps1` or `docker-compose up -d db` |
| Start Backend | `python app.py` |
| Start Frontend | `.\start-frontend.ps1` |
| View Users | `.\view-users.ps1` |
| Check Database Status | `docker ps \| Select-String "backend-db"` |
| Stop Everything | `docker-compose down` |

---

## 💡 Data Persistence:

✅ **Your data is PERMANENT!**
- Data survives container restarts
- Stored in Docker volume: `backend_db_data`
- Only deleted if you run: `docker-compose down -v` (⚠️ warning!)

---

## 📖 Full Documentation:

For detailed information, see:
- **`DATABASE_INFO.md`** - Complete database guide
- **`RUNNING.md`** - How to run the application
- **`CLEANUP_SUMMARY.md`** - Recent cleanup details

---

**That's it! Your signup data is safe in PostgreSQL at localhost:5432** ✨
