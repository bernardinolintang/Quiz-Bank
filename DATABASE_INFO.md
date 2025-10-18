# 📊 Database Storage Guide

## Where Your Signup Data is Stored

When you sign up through the application, your information is stored in a **PostgreSQL database**.

---

## 🗄️ Database Details

### Connection Information
- **Database Type:** PostgreSQL 16
- **Host:** localhost
- **Port:** 5432
- **Database Name:** `quizbank`
- **Username:** `postgres`
- **Password:** `postgres`
- **Connection String:** `postgresql://postgres:postgres@localhost:5432/quizbank`

### Storage Location
- **Container Name:** `backend-db-1`
- **Docker Volume:** `backend_db_data` (persistent storage)
- **Inside Container:** `/var/lib/postgresql/data`
- **Windows Host:** `\\wsl$\docker-desktop-data\data\docker\volumes\backend_db_data\_data\`

---

## 📋 User Table Schema

Your signup data is stored in the `users` table:

```sql
CREATE TABLE users (
    id TEXT PRIMARY KEY,              -- Unique UUID (e.g., "user_abc123xyz")
    email TEXT UNIQUE NOT NULL,       -- Email address (unique)
    username TEXT UNIQUE,             -- Username (unique)
    password_hash TEXT NOT NULL,      -- Encrypted password (bcrypt)
    first_name TEXT,                  -- First name
    last_name TEXT,                   -- Last name
    dob DATE,                         -- Date of birth
    institution TEXT,                 -- Institution name
    role TEXT DEFAULT 'student',      -- Role: student/instructor/admin
    created_at TIMESTAMP DEFAULT NOW(), -- Account creation timestamp
    updated_at TIMESTAMP DEFAULT NOW()  -- Last update timestamp
);
```

**Security:** Passwords are **never stored in plain text**. They are encrypted using bcrypt hashing before storage.

---

## 🚀 Quick Commands

### 1. Start the Database
```powershell
.\start-database.ps1
```
or
```powershell
docker-compose up -d db
```

### 2. View All Users
```powershell
.\view-users.ps1
```
or
```powershell
docker exec backend-db-1 psql -U postgres -d quizbank -c "SELECT * FROM users;"
```

### 3. Connect to Database (Interactive)
```powershell
docker exec -it backend-db-1 psql -U postgres -d quizbank
```

Once connected, you can run SQL queries:
```sql
-- View all users
SELECT * FROM users;

-- Count users
SELECT COUNT(*) FROM users;

-- View recent signups
SELECT username, email, created_at FROM users ORDER BY created_at DESC LIMIT 5;

-- Find user by email
SELECT * FROM users WHERE email = 'user@example.com';

-- Exit psql
\q
```

### 4. Stop the Database
```powershell
docker-compose down
```

### 5. Stop and Delete All Data (⚠️ WARNING)
```powershell
docker-compose down -v
```

---

## 🔍 Check Database Status

### Is Database Running?
```powershell
docker ps | Select-String "backend-db"
```

### Test Database Connection
```powershell
Test-NetConnection -ComputerName localhost -Port 5432
```

### View Database Logs
```powershell
docker-compose logs db
```

### View Real-time Logs
```powershell
docker-compose logs -f db
```

---

## 📊 Example Queries

### View User Information (No Passwords)
```sql
SELECT 
    username, 
    email, 
    first_name, 
    last_name, 
    institution, 
    role,
    created_at 
FROM users 
ORDER BY created_at DESC;
```

### Count Users by Role
```sql
SELECT role, COUNT(*) as count 
FROM users 
GROUP BY role;
```

### Find Users by Institution
```sql
SELECT username, email, first_name, last_name 
FROM users 
WHERE institution LIKE '%University%';
```

### Recent Signups (Last 24 Hours)
```sql
SELECT username, email, created_at 
FROM users 
WHERE created_at > NOW() - INTERVAL '24 hours';
```

---

## 🔐 Security Notes

1. **Password Hashing:** All passwords are hashed using bcrypt with 72-byte limit
2. **JWT Tokens:** Authentication uses JWT tokens (stored in session, not database)
3. **Unique Constraints:** Email and username must be unique
4. **Default Password:** `postgres` - **Change this in production!**
5. **Network:** Database is exposed on localhost:5432 for development only

---

## 🛠️ Troubleshooting

### Database Not Starting
```powershell
# Check Docker Desktop is running
Get-Process "Docker Desktop"

# View error logs
docker-compose logs db

# Restart database
docker-compose restart db
```

### Can't Connect to Database
```powershell
# Check port is available
Test-NetConnection localhost -Port 5432

# Check if container is running
docker ps

# Check database is accepting connections
docker exec backend-db-1 pg_isready -U postgres
```

### Reset Database (Delete All Data)
```powershell
# Stop everything
docker-compose down

# Remove volumes (⚠️ deletes all data!)
docker volume rm backend_db_data

# Start fresh
docker-compose up -d db
```

### View Database Size
```sql
SELECT pg_size_pretty(pg_database_size('quizbank')) as database_size;
```

### View Table Sizes
```sql
SELECT 
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
```

---

## 📁 Data Persistence

Your data is **persistent** even when containers stop:

- **Volume:** `backend_db_data` stores all database files
- **Survives:** `docker-compose down` (stops containers but keeps data)
- **Deleted by:** `docker-compose down -v` (removes volumes)

### Backup Database
```powershell
# Create backup
docker exec backend-db-1 pg_dump -U postgres quizbank > backup.sql

# Restore backup
docker exec -i backend-db-1 psql -U postgres quizbank < backup.sql
```

---

## 🔄 Data Flow

```
User Signs Up
    ↓
Streamlit Form (frontend/pages/2_Signup.py)
    ↓
API Request (frontend/api_client.py)
    ↓
Flask Backend (app.py → /auth/signup)
    ↓
Validate & Hash Password (bcrypt)
    ↓
SQLAlchemy ORM
    ↓
PostgreSQL Database (backend-db-1)
    ↓
users table → Persistent storage (db_data volume)
```

---

## 📝 Summary

✅ **Database:** PostgreSQL 16 in Docker container  
✅ **Location:** localhost:5432  
✅ **Table:** `users`  
✅ **Persistent:** Data survives restarts  
✅ **Secure:** Passwords are bcrypt-hashed  
✅ **Access:** Scripts provided for easy viewing  

**Your signup data is safe and persistent in the PostgreSQL database!** 🎉
