# Quick Start Guide - Question Shopping Features

## 🚀 Start the Application

### 1. Start Backend
```powershell
cd c:\Users\linta\backend
.\start-backend.ps1
```
Backend runs on: `http://localhost:5000`

### 2. Start Frontend
```powershell
cd c:\Users\linta\backend
.\start-frontend.ps1
```
Frontend runs on: `http://localhost:8501`

---

## 📝 Upload Questions

### Option 1: Via Frontend UI
1. Navigate to Dashboard (`http://localhost:8501/Dashboard`)
2. Click **"⬆️ Upload Questions"** button
3. Choose method:
   - **Left Column:** Upload CSV or JSON file
   - **Right Column:** Fill single question form
4. Click **Upload** or **Create Question**

### Option 2: Via API

**Upload Single Question:**
```python
import requests

headers = {"Authorization": f"Bearer {your_token}"}

question = {
    "title": "What is 2+2?",
    "course": "MATH101",
    "q_type": "MCQ",
    "difficulty": 1,
    "stem_md": "Calculate 2 + 2",
    "options_json": '[{"label":"A","text_md":"3"},{"label":"B","text_md":"4"}]',
    "answer_json": '{"correct":["B"]}',
    "tags": "arithmetic,basic"
}

response = requests.post(
    "http://localhost:5000/api/questions/upload",
    json=question,
    headers=headers
)
print(response.json())
```

**Upload CSV File:**
```python
with open("questions.csv", "rb") as f:
    response = requests.post(
        "http://localhost:5000/api/questions/upload",
        files={"file": f},
        headers=headers
    )
```

---

## 🔍 Browse Questions with Filters

```python
# Filter by difficulty
response = requests.get(
    "http://localhost:5000/api/questions",
    params={"difficulty_min": 2, "difficulty_max": 4},
    headers=headers
)

# Filter by tag
response = requests.get(
    "http://localhost:5000/api/questions",
    params={"tag": "statistics"},
    headers=headers
)

# Keyword search
response = requests.get(
    "http://localhost:5000/api/questions",
    params={"q": "mean"},
    headers=headers
)

# Combine filters
response = requests.get(
    "http://localhost:5000/api/questions",
    params={
        "difficulty_min": 2,
        "difficulty_max": 4,
        "tag": "statistics",
        "q": "mean"
    },
    headers=headers
)
```

---

## 🔄 Find Similar Questions

```python
question_id = "your-question-id"

response = requests.get(
    f"http://localhost:5000/api/questions/{question_id}/similar?k=5",
    headers=headers
)

similar_questions = response.json()["similar"]

for q in similar_questions:
    print(f"Title: {q['title']}")
    print(f"Score: {q['score']}/100")
    print(f"Course: {q['course']}, Difficulty: {q['difficulty']}")
    print("---")
```

---

## 📋 Create Variant

```python
question_id = "your-question-id"

# Create variant with default title
response = requests.post(
    f"http://localhost:5000/api/questions/{question_id}/variant",
    json={},
    headers=headers
)

# Or with custom title
response = requests.post(
    f"http://localhost:5000/api/questions/{question_id}/variant",
    json={"title": "Custom Variant Title"},
    headers=headers
)

new_question_id = response.json()["new_id"]
print(f"Created variant: {new_question_id}")
```

---

## 📚 Version History & Diffs

### Get Version History
```python
question_id = "your-question-id"

response = requests.get(
    f"http://localhost:5000/api/questions/{question_id}/versions",
    headers=headers
)

versions = response.json()["versions"]

for v in versions:
    print(f"Version: {v['revision_id']}")
    print(f"Edited: {v['edited_at']} by {v['editor_email']}")
    print(f"Title: {v['title']}")
    print("---")
```

### Get HTML Diff
```python
# Get two revision IDs from version history
rev_from = versions[1]["revision_id"]  # Older
rev_to = versions[0]["revision_id"]    # Newer

response = requests.get(
    f"http://localhost:5000/api/questions/{question_id}/diff",
    params={"from": rev_from, "to": rev_to},
    headers=headers
)

html_diff = response.json()["html"]

# Save to file and open in browser
with open("diff.html", "w", encoding="utf-8") as f:
    f.write(html_diff)
```

---

## 🎯 Auto-Build Exam

```python
constraints = {
    "num_questions": 10,
    "difficulty_mix": {
        "easy": 3,    # 3 easy questions (difficulty 1-2)
        "medium": 4,  # 4 medium questions (difficulty 3)
        "hard": 3     # 3 hard questions (difficulty 4-5)
    },
    "composition": {
        "MCQ": 7,     # 7 multiple choice
        "Essay": 2,   # 2 essay questions
        "FITB": 1     # 1 fill in the blank
    },
    "include_courses": ["CS101", "CS102"],  # Optional
    "exclude_tags": ["deprecated"],          # Optional
    "min_days_since_last_used": 30          # Optional
}

response = requests.post(
    "http://localhost:5000/api/assemblies/auto_build",
    json={
        "title": "Midterm Exam",
        "constraints": constraints
    },
    headers=headers
)

result = response.json()
print(f"Assembly ID: {result['assembly_id']}")
print(f"Questions selected: {result['count']}")

for q in result["selected"]:
    print(f"- {q['title']} ({q['q_type']}, difficulty {q['difficulty']})")
```

---

## 🧪 Run Tests

```powershell
# Make sure backend is running first!

# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_upload_questions.py -v
pytest tests/test_similarity.py -v
pytest tests/test_variants_and_versions.py -v
pytest tests/test_auto_build.py -v

# Run with detailed output
pytest tests/ -v -s

# Run with coverage report
pytest tests/ --cov=backend --cov-report=html
```

---

## 📊 Common Workflows

### Workflow 1: Upload and Browse
1. Upload questions via CSV or form
2. Browse questions with filters
3. Add desired questions to cart
4. Create exam from cart

### Workflow 2: Find Similar and Create Variant
1. Browse questions
2. Find similar questions to existing question
3. Create variant of selected question
4. Edit variant for different difficulty level

### Workflow 3: Version Control
1. Create question
2. Update question multiple times
3. View version history
4. Compare versions with HTML diff
5. Rollback if needed (use earlier version ID)

### Workflow 4: Auto-Build Smart Exam
1. Define constraints (difficulty mix, composition, filters)
2. Auto-build assembly
3. Review selected questions
4. Manual adjustments if needed
5. Publish exam

---

## 🐛 Troubleshooting

### Backend Issues

**Port 5000 already in use:**
```powershell
# Find process using port 5000
netstat -ano | findstr :5000

# Kill process (replace PID)
taskkill /PID <PID> /F
```

**Database connection error:**
```powershell
# Check if PostgreSQL is running
Get-Service postgresql*

# Start database
.\start-database.ps1
```

### Frontend Issues

**Port 8501 already in use:**
```powershell
# Find and kill process
netstat -ano | findstr :8501
taskkill /PID <PID> /F
```

**API client errors:**
- Verify backend is running on `http://localhost:5000`
- Check JWT token is valid
- Ensure user has correct role (instructor/admin)

### Test Failures

**Authentication errors:**
- Create test user manually:
  ```python
  python scripts/create_user.py
  # Email: instructor@test.com
  # Password: password123
  # Role: instructor
  ```

**Database errors:**
- Run migrations: `python scripts/migrate_013_cart_assemblies.py`
- Check tables exist: `python scripts/print_users.py`

---

## 📞 Quick Reference

### API Endpoints
- Upload: `POST /api/questions/upload`
- Browse: `GET /api/questions?difficulty_min=X&difficulty_max=Y&tag=Z&q=keyword`
- Similar: `GET /api/questions/<id>/similar?k=10`
- Variant: `POST /api/questions/<id>/variant`
- Versions: `GET /api/questions/<id>/versions`
- Diff: `GET /api/questions/<id>/diff?from=X&to=Y`
- Auto-build: `POST /api/assemblies/auto_build`

### Question Types
- `MCQ`: Multiple Choice Question
- `FITB`: Fill In The Blank
- `Essay`: Essay Question
- `Short Answer`: Short Answer Question

### Difficulty Levels
- `1`: Very Easy
- `2`: Easy
- `3`: Medium
- `4`: Hard
- `5`: Very Hard

### CSV Headers
```
title,course,q_type,difficulty,stem_md,options_json,answer_json,explanation_md,tags,time_limit_sec
```

---

**For detailed documentation, see:** `QUESTION_SHOPPING_FEATURES.md`
