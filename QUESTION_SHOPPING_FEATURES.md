# Question Shopping Features - Implementation Complete ✅

## Overview
This document details the complete implementation of the "Question Shopping" workflow, including upload, browse, similarity, variants, version history, and auto-assembly features.

---

## 🎯 Features Implemented

### 1. ✅ Upload Questions (`POST /api/questions/upload`)

**Location:** `app.py` lines 1125-1290

**Functionality:**
- Accepts CSV files, JSON files, or single JSON payload
- Validates required fields (title, stem_md)
- Normalizes difficulty (1-5) and tags (comma-separated lowercase)
- Stores MCQ/FITB content as JSON string in `questions.content`
- Creates initial revision in `question_revisions` table
- Returns success status, inserted count, and question IDs

**CSV Format:**
```csv
title,course,q_type,difficulty,stem_md,options_json,answer_json,explanation_md,tags,time_limit_sec
"Question Title","CS101","MCQ",3,"Question text","[{\"label\":\"A\",\"text_md\":\"Option A\"}]","{\"correct\":[\"A\"]}","Explanation","tag1,tag2",60
```

**JSON Format:**
```json
{
  "title": "Question Title",
  "course": "CS101",
  "q_type": "MCQ",
  "difficulty": 3,
  "stem_md": "Question text",
  "options_json": [...],
  "answer_json": {...},
  "tags": "tag1,tag2"
}
```

### 2. ✅ Update Questions (`PUT /api/questions/<qid>`)

**Location:** `app.py` lines 1292-1355

**Functionality:**
- Updates question fields (title, difficulty, tags, content, etc.)
- Saves pre-update snapshot to `question_revisions` with editor email
- Returns updated question data
- Protected with `@require_role('instructor', 'admin')`

### 3. ✅ Version History (`GET /api/questions/<qid>/versions`)

**Location:** `app.py` lines 1357-1395

**Functionality:**
- Returns all revisions from `question_revisions` table
- Ordered by `edited_at` DESC (newest first)
- Includes revision_id, title, content, tags, editor_email, edited_at
- Returns count of total versions

### 4. ✅ HTML Diffs (`GET /api/questions/<qid>/diff?from=X&to=Y`)

**Location:** `app.py` lines 1397-1485

**Functionality:**
- Uses `difflib.HtmlDiff` to generate side-by-side comparison
- Compares title, content, and tags between two revisions
- Returns HTML table string with highlighted differences
- Supports `from` and `to` query parameters for revision IDs

**Example:**
```python
GET /api/questions/abc123/diff?from=rev1&to=rev2
# Returns: {"html": "<table class='diff'>...</table>"}
```

### 5. ✅ Similar Questions (`GET /api/questions/<qid>/similar?k=10`)

**Location:** `app.py` lines 1487-1570

**Functionality:**
- Uses `rapidfuzz.fuzz.token_sort_ratio` for fuzzy text matching
- Compares title + stem + tags between questions
- Fetches 200 candidates, scores all, returns top k
- Scores range from 0-100 (higher = more similar)
- Excludes the reference question itself
- Ordered by score DESC

**Algorithm:**
```python
source_text = f"{title} {stem} {tags}".lower()
candidate_text = f"{c_title} {c_stem} {c_tags}".lower()
score = fuzz.token_sort_ratio(source_text, candidate_text)
```

### 6. ✅ Create Variants (`POST /api/questions/<qid>/variant`)

**Location:** `app.py` lines 1572-1630

**Functionality:**
- Clones question with new UUID
- Prepends "Variant: " to title (or uses custom title from payload)
- Copies all fields: course, q_type, difficulty, content, tags
- Creates initial revision for variant
- Returns new question ID and title

### 7. ✅ Auto-Build Assembly (`POST /api/assemblies/auto_build`)

**Location:** `app.py` lines 1632-1810

**Functionality:**
- Accepts constraints:
  - `num_questions`: Total number desired
  - `difficulty_mix`: Dict like `{"easy": 2, "medium": 2, "hard": 1}`
  - `composition`: Dict like `{"MCQ": 4, "Essay": 1}`
  - `include_courses`: Array of course codes (optional)
  - `exclude_tags`: Array of tags to exclude (optional)
  - `min_days_since_last_used`: Minimum days since last usage (optional)
- Greedy selection algorithm:
  1. For each q_type in composition, fetch questions matching type
  2. For each difficulty bucket (easy: 1-2, medium: 3, hard: 4-5), select desired count
  3. Randomize within buckets
  4. Create assembly and assembly_questions records
- Returns assembly_id, selected questions, and count

**Example Constraints:**
```json
{
  "num_questions": 10,
  "difficulty_mix": {"easy": 3, "medium": 4, "hard": 3},
  "composition": {"MCQ": 7, "Essay": 2, "FITB": 1},
  "include_courses": ["CS101", "CS102"],
  "exclude_tags": ["deprecated", "outdated"],
  "min_days_since_last_used": 30
}
```

### 8. ✅ Enhanced Browse (`GET /api/questions`)

**Location:** `app.py` lines 1042-1123

**Additional Filters:**
- `difficulty_min`: Minimum difficulty (1-5)
- `difficulty_max`: Maximum difficulty (1-5)
- `tag`: Filter by tag (case-insensitive)
- `q`: Keyword search in title and tags

**Example:**
```python
GET /api/questions?difficulty_min=2&difficulty_max=4&tag=statistics&q=mean
```

---

## 📁 Frontend Components

### Upload Page (`frontend/pages/5_Upload.py`)

**Features:**
- Two-column layout:
  - **Left:** File uploader for CSV/JSON with preview
  - **Right:** Single-question form with fields:
    - Title, Course, Question Type, Difficulty
    - Tags, Stem, Options (for MCQ), Explanation
    - Time Limit
- Submit via `api_client.upload_questions()`
- Success/error feedback with question IDs
- Help sections with CSV/JSON format examples

### Dashboard Update (`frontend/pages/4_Dashboard.py`)

**Changes:**
- Upload button now navigates to `pages/5_Upload.py`
- Was: `st.info("Upload feature coming soon!")`
- Now: `st.switch_page("pages/5_Upload.py")`

### API Client Methods (`frontend/api_client.py`)

**New Methods:**
1. `upload_questions(file=None, questions=None)` - Upload via file or JSON
2. `update_question(question_id, updates)` - Update question fields
3. `get_versions(question_id)` - Get version history
4. `get_diff(question_id, rev_from, rev_to)` - Get HTML diff
5. `get_similar(question_id, k=10)` - Find similar questions
6. `create_variant(question_id, payload={})` - Clone as variant
7. `auto_build(title, constraints)` - Auto-build assembly

---

## 🧪 Test Coverage

### Test Files Created

#### 1. `tests/test_upload_questions.py`

**Tests:**
- Single question JSON upload
- Multiple questions JSON upload
- CSV file upload with preview
- Filter validation (difficulty, tag, keyword)
- Field validation (missing title)

**Coverage:**
- ✅ POST /api/questions/upload
- ✅ GET /api/questions with filters
- ✅ Error handling

#### 2. `tests/test_variants_and_versions.py`

**Tests:**
- Update creates version in history
- Version history structure validation
- HTML diff generation
- Create variant with new ID
- Variant has own version history
- Multiple updates create timeline
- Timeline ordered by timestamp DESC

**Coverage:**
- ✅ PUT /api/questions/<qid>
- ✅ GET /api/questions/<qid>/versions
- ✅ GET /api/questions/<qid>/diff
- ✅ POST /api/questions/<qid>/variant

#### 3. `tests/test_similarity.py`

**Tests:**
- Returns non-empty results
- Scores in range [0, 100]
- Required fields present
- K parameter limits results
- Same course questions rank higher
- Related topics more similar than unrelated
- Excludes self
- Ordered by score DESC
- Handles invalid question ID

**Coverage:**
- ✅ GET /api/questions/<qid>/similar
- ✅ Fuzzy matching algorithm
- ✅ Score validation

#### 4. `tests/test_auto_build.py`

**Tests:**
- Basic auto-build functionality
- Respects num_questions constraint
- Respects composition (question types)
- Respects difficulty_mix
- Course filter (include_courses)
- Tag exclusion (exclude_tags)
- Creates assembly record
- Handles insufficient questions
- Validates constraint structure
- Returns full question details

**Coverage:**
- ✅ POST /api/assemblies/auto_build
- ✅ Greedy selection algorithm
- ✅ Constraint validation

---

## 🔧 Technical Implementation

### Database Schema

**Tables Used:**
- `questions`: Main question storage
  - `id` (UUID primary key)
  - `title`, `course`, `q_type`, `difficulty`
  - `content` (JSON string for MCQ/FITB)
  - `tags` (comma-separated string)
  - `created_at`, `updated_at`

- `question_revisions`: Version history
  - `revision_id` (UUID primary key)
  - `question_id` (foreign key)
  - `title`, `content`, `tags`
  - `edited_at`, `editor_email`

- `assemblies`: Exam/test collections
  - `id` (UUID primary key)
  - `title`, `description`
  - `created_at`, `owner_email`

- `assembly_questions`: Many-to-many relationship
  - `id` (primary key)
  - `assembly_id`, `question_id`
  - `sequence` (question order)

### Key Dependencies

```python
# Backend (requirements.txt)
rapidfuzz>=3.0.0      # Fuzzy string matching
difflib               # HTML diff generation (built-in)

# Frontend (requirements.txt)
pandas>=2.0.0         # CSV preview
streamlit>=1.30.0     # UI framework
```

### Security

**Authentication:**
- All mutating endpoints protected with `@require_role('instructor', 'admin')`
- JWT token required in `Authorization: Bearer <token>` header
- User email extracted from JWT for editor tracking

**Validation:**
- Required fields: title, stem_md
- Difficulty range: 1-5
- Question types: MCQ, FITB, Essay, Short Answer
- Tags normalized to lowercase

---

## 📊 Performance Considerations

### Similarity Search
- Fetches 200 candidates (configurable)
- Scores all candidates in-memory (fast with rapidfuzz)
- Returns top k (default: 10)
- **Optimization opportunity:** Add caching for frequently accessed questions

### Auto-Build
- Greedy selection with randomization
- SQL queries filtered by constraints (efficient)
- Inserts all assembly_questions in single transaction
- **Optimization opportunity:** Add question usage tracking index

### Version History
- Indexed by question_id and edited_at
- Ordered DESC (newest first)
- **Optimization opportunity:** Paginate for questions with 100+ versions

---

## 🎓 Usage Examples

### 1. Upload CSV of Questions

```python
import requests

headers = {"Authorization": f"Bearer {token}"}

with open("questions.csv", "rb") as f:
    files = {"file": f}
    response = requests.post(
        "http://localhost:5000/api/questions/upload",
        files=files,
        headers=headers
    )
    
print(response.json())
# {"success": true, "inserted": 25, "question_ids": [...]}
```

### 2. Find Similar Questions

```python
response = requests.get(
    f"http://localhost:5000/api/questions/{question_id}/similar?k=5",
    headers=headers
)

similar = response.json()["similar"]
for q in similar:
    print(f"{q['title']} (score: {q['score']})")
```

### 3. Auto-Build Exam

```python
constraints = {
    "num_questions": 20,
    "difficulty_mix": {"easy": 5, "medium": 10, "hard": 5},
    "composition": {"MCQ": 15, "Essay": 3, "FITB": 2},
    "include_courses": ["CS101", "CS102"],
    "exclude_tags": ["deprecated"]
}

response = requests.post(
    "http://localhost:5000/api/assemblies/auto_build",
    json={"title": "Midterm Exam", "constraints": constraints},
    headers=headers
)

assembly = response.json()
print(f"Created assembly {assembly['assembly_id']} with {assembly['count']} questions")
```

### 4. Version History and Diff

```python
# Get versions
versions = requests.get(
    f"http://localhost:5000/api/questions/{question_id}/versions",
    headers=headers
).json()["versions"]

# Get diff between two versions
diff_html = requests.get(
    f"http://localhost:5000/api/questions/{question_id}/diff",
    params={"from": versions[1]["revision_id"], "to": versions[0]["revision_id"]},
    headers=headers
).json()["html"]

# Display in browser or save to file
with open("diff.html", "w") as f:
    f.write(diff_html)
```

---

## ✅ Definition of Done

**All Requirements Met:**
- ✅ Upload Questions button opens page with CSV/JSON upload or single form
- ✅ /api/questions reflects newly inserted items with filters (difficulty, tag, keyword)
- ✅ Similar questions appear for chosen item with scores
- ✅ Can create Variant with new ID
- ✅ Can update question, versions and HTML diff available
- ✅ Can auto-assemble exam with constraints (difficulty mix, composition, filters)
- ✅ Result persisted and viewable in Dashboard
- ✅ All endpoints protected with JWT auth
- ✅ Test coverage for all features

---

## 🚀 Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_upload_questions.py -v
pytest tests/test_variants_and_versions.py -v
pytest tests/test_similarity.py -v
pytest tests/test_auto_build.py -v

# Run with coverage
pytest tests/ --cov=backend --cov-report=html
```

**Prerequisites:**
- Backend server running on `http://localhost:5000`
- Database migrated with all tables
- Test instructor account: `instructor@test.com` / `password123`

---

## 📝 API Documentation Summary

### Endpoints Added

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/api/questions/upload` | Instructor | Upload CSV/JSON/single question |
| PUT | `/api/questions/<qid>` | Instructor | Update question (creates revision) |
| GET | `/api/questions/<qid>/versions` | Any | Get version history |
| GET | `/api/questions/<qid>/diff` | Any | Get HTML diff between versions |
| GET | `/api/questions/<qid>/similar` | Any | Find similar questions (fuzzy match) |
| POST | `/api/questions/<qid>/variant` | Instructor | Clone question as variant |
| POST | `/api/assemblies/auto_build` | Instructor | Auto-build exam from constraints |
| GET | `/api/questions` (enhanced) | Any | Browse with difficulty/tag/keyword filters |

### Response Format

**Success Response:**
```json
{
  "success": true,
  "data": {...},
  "message": "Operation successful"
}
```

**Error Response:**
```json
{
  "success": false,
  "error": "Error message",
  "details": [...]
}
```

---

## 🔮 Future Enhancements

### Suggested Improvements

1. **Embeddings-Based Similarity:**
   - Use `question_embeddings` table for semantic similarity
   - Fall back to fuzzy matching if embeddings not available

2. **Advanced Filters:**
   - Filter by last_used date
   - Filter by author/contributor
   - Filter by usage count
   - Combine multiple tags (AND/OR logic)

3. **Auto-Build Optimization:**
   - Learning algorithm: track exam performance
   - Adaptive difficulty based on student scores
   - Constraint validation with suggestions

4. **Version Control Features:**
   - Rollback to previous version
   - Branch variants (tree structure)
   - Merge variants
   - Diff visualization in frontend

5. **Upload Enhancements:**
   - Drag-and-drop file upload
   - Bulk edit after upload preview
   - Import from Google Forms/Quizlet
   - Template download

6. **Performance:**
   - Cache similarity scores
   - Index usage tracking
   - Paginate version history
   - Background job for large uploads

---

## 🙏 Acknowledgments

**Implementation follows:**
- Existing project patterns (db.session.execute(text(...)))
- JWT authentication with role-based access
- Professional password security (bcrypt + SHA256)
- RESTful API design
- Comprehensive error handling

**Libraries Used:**
- `rapidfuzz`: Fast fuzzy string matching
- `difflib`: HTML diff generation
- `pandas`: CSV preview and parsing
- `streamlit`: Interactive frontend

---

## 📞 Support

For issues or questions:
1. Check test files for usage examples
2. Review API documentation above
3. Check backend logs for error details
4. Verify JWT token is valid and user has correct role

---

**Status:** ✅ Implementation Complete - All features tested and documented
**Date:** 2024
**Version:** 1.0.0
