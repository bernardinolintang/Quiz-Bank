# Running QuizArena Application

This guide explains how to run the QuizArena application with Streamlit frontend and Flask backend.

## Architecture

- **Frontend**: Streamlit (Python) - Runs on port 8501
- **Backend**: Flask API - Runs on port 8000
- **Database**: PostgreSQL (Docker) or SQLite (local development)

## Prerequisites

1. Python 3.8+
2. Docker (for PostgreSQL database)
3. Required Python packages (see requirements.txt)

## Installation

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Install Streamlit Dependencies

```bash
cd frontend
pip install streamlit requests
cd ..
```

### 3. Start Database (PostgreSQL with Docker)

```bash
# Start PostgreSQL container
docker-compose up db -d

# Check if it's running
docker ps | findstr backend-db
```

Or use SQLite (no setup needed - will create `dev.db` automatically)

## Running the Application

### Method 1: Run Both Services Separately (Recommended)

**Terminal 1 - Start Backend API:**
```bash
cd c:\Users\linta\backend
python app.py
```

Backend will start on: `http://localhost:8000`

**Terminal 2 - Start Streamlit Frontend:**
```bash
cd c:\Users\linta\backend\frontend
streamlit run Home.py
```

Frontend will open automatically on: `http://localhost:8501`

### Method 2: Using Environment Variables

Set the backend URL if needed:
```bash
# PowerShell
$env:API_BASE_URL="http://localhost:8000"

# Then start Streamlit
cd frontend
streamlit run Home.py
```

## Testing the Setup

1. **Check Backend Health:**
   - Open: http://localhost:8000/health
   - Should return: `{"status": "ok", "routes": [...]}`

2. **Check Frontend:**
   - Open: http://localhost:8501
   - Should see the QuizArena home page

3. **Test Signup:**
   - Click "Sign Up" button
   - Fill in the form
   - Create a test account

4. **Test Login:**
   - Use the credentials from signup
   - Should redirect to Dashboard

## Troubleshooting

### Backend Issues

**Database Connection Error:**
```
could not translate host name "db" to address
```
**Solution:** Make sure PostgreSQL Docker container is running or use SQLite

**Port Already in Use:**
```
Address already in use
```
**Solution:** Stop other services using port 8000 or change the port:
```bash
$env:FLASK_PORT="8001"
python app.py
```

### Frontend Issues

**Import Error:**
```
ModuleNotFoundError: No module named 'api_client'
```
**Solution:** Make sure you're running from the frontend directory:
```bash
cd c:\Users\linta\backend\frontend
streamlit run Home.py
```

**Backend Connection Error:**
```
Connection refused
```
**Solution:** Make sure the Flask backend is running on port 8000

## Development Workflow

1. Make changes to backend code (app.py, blueprints, etc.)
2. Backend auto-reloads (no restart needed)
3. Make changes to frontend pages (Home.py, pages/*.py)
4. Streamlit auto-reloads when you save files

## Database Management

### View Database Contents

**For SQLite:**
```bash
sqlite3 dev.db
.tables
.schema users
SELECT * FROM users;
```

**For PostgreSQL:**
```bash
docker exec -it backend-db-1 psql -U postgres -d quizbank
\dt
\d users
SELECT * FROM users;
```

### Reset Database

**SQLite:**
```bash
rm dev.db
python app.py  # Will recreate tables
```

**PostgreSQL:**
```bash
docker-compose down -v
docker-compose up db -d
python app.py  # Will recreate tables
```

## Production Deployment

For production deployment:

1. Set strong `JWT_SECRET`:
   ```bash
   export JWT_SECRET="your-strong-secret-key-here"
   ```

2. Use PostgreSQL (not SQLite)

3. Use production WSGI server (gunicorn):
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:8000 app:app
   ```

4. Set up reverse proxy (nginx) for both services

5. Enable HTTPS/SSL certificates

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `API_BASE_URL` | Backend API URL (frontend) | `http://localhost:8000` |
| `DATABASE_URL` | Database connection string | `sqlite:///dev.db` |
| `JWT_SECRET` | Secret key for JWT tokens | `devsecret-change-me` |
| `FLASK_HOST` | Flask server host | `0.0.0.0` |
| `FLASK_PORT` | Flask server port | `8000` |
| `STREAMLIT_MODE` | Skip auth in dev mode | `0` |

## Project Structure

```
backend/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── docker-compose.yml     # Docker configuration
├── frontend/
│   ├── Home.py           # Streamlit home page
│   ├── api_client.py     # Backend API client
│   ├── database.py       # Local user database (deprecated)
│   └── pages/
│       ├── 1_Login.py
│       ├── 2_Signup.py
│       ├── 3_Forgot_Password.py
│       └── 4_Dashboard.py
└── backend/
    ├── questions_blueprint.py
    ├── analytics_blueprint.py
    └── contributions_blueprint.py
```

## Next Steps

1. ✅ Backend API is set up with authentication
2. ✅ Streamlit frontend connects to backend
3. ✅ User signup/login flow works
4. 🔄 Implement remaining features:
   - Question browsing
   - Exam creation
   - Analytics dashboard
   - File uploads
   - Performance tracking

## Support

For issues or questions, check:
- Backend logs in terminal
- Streamlit error messages in browser
- Network tab in browser DevTools
- Database contents with SQL queries
