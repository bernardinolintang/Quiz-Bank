"""
Test for uploading questions via POST /api/questions/upload
"""
import pytest
import requests
import json
from io import BytesIO

BASE_URL = "http://localhost:5000"

@pytest.fixture
def auth_headers():
    """Get authentication token for instructor user"""
    # Login as instructor
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": "instructor@test.com", "password": "password123"}
    )
    
    if response.status_code != 200:
        # Try to create instructor if login fails
        requests.post(
            f"{BASE_URL}/api/auth/signup",
            json={
                "email": "instructor@test.com",
                "password": "password123",
                "first_name": "Test",
                "last_name": "Instructor",
                "role": "instructor"
            }
        )
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": "instructor@test.com", "password": "password123"}
        )
    
    assert response.status_code == 200
    data = response.json()
    token = data.get("token")
    return {"Authorization": f"Bearer {token}"}


def test_upload_single_question_json(auth_headers):
    """Test uploading a single MCQ question via JSON payload"""
    question = {
        "title": "Test MCQ - What is 2+2?",
        "course": "MATH101",
        "q_type": "MCQ",
        "difficulty": 1,
        "stem_md": "Calculate 2 + 2",
        "options_json": json.dumps([
            {"label": "A", "text_md": "3"},
            {"label": "B", "text_md": "4"},
            {"label": "C", "text_md": "5"}
        ]),
        "answer_json": json.dumps({"correct": ["B"]}),
        "explanation_md": "2 + 2 = 4",
        "tags": "arithmetic,basic,addition",
        "time_limit_sec": 60
    }
    
    response = requests.post(
        f"{BASE_URL}/api/questions/upload",
        json=question,
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data.get("success") is True
    assert data.get("inserted") == 1
    assert len(data.get("question_ids", [])) == 1
    
    # Verify question appears in /api/questions
    question_id = data["question_ids"][0]
    get_response = requests.get(
        f"{BASE_URL}/api/questions",
        params={"q": "2+2"},
        headers=auth_headers
    )
    assert get_response.status_code == 200
    questions = get_response.json().get("items", [])
    assert any(q["id"] == question_id for q in questions)


def test_upload_multiple_questions_json(auth_headers):
    """Test uploading multiple questions via JSON array"""
    questions = [
        {
            "title": "Test Q1 - Simple Addition",
            "course": "MATH101",
            "q_type": "MCQ",
            "difficulty": 1,
            "stem_md": "What is 1 + 1?",
            "options_json": json.dumps([
                {"label": "A", "text_md": "1"},
                {"label": "B", "text_md": "2"},
                {"label": "C", "text_md": "3"}
            ]),
            "answer_json": json.dumps({"correct": ["B"]}),
            "tags": "arithmetic,basic"
        },
        {
            "title": "Test Q2 - Simple Subtraction",
            "course": "MATH101",
            "q_type": "MCQ",
            "difficulty": 1,
            "stem_md": "What is 5 - 3?",
            "options_json": json.dumps([
                {"label": "A", "text_md": "1"},
                {"label": "B", "text_md": "2"},
                {"label": "C", "text_md": "3"}
            ]),
            "answer_json": json.dumps({"correct": ["B"]}),
            "tags": "arithmetic,basic"
        }
    ]
    
    response = requests.post(
        f"{BASE_URL}/api/questions/upload",
        json=questions,
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data.get("success") is True
    assert data.get("inserted") == 2
    assert len(data.get("question_ids", [])) == 2


def test_upload_csv_file(auth_headers):
    """Test uploading questions via CSV file"""
    csv_content = """title,course,q_type,difficulty,stem_md,options_json,answer_json,tags
"CSV Test Q1","CS101","MCQ",2,"What is a variable?","[{\"label\":\"A\",\"text_md\":\"A constant\"},{\"label\":\"B\",\"text_md\":\"A container for data\"}]","{\"correct\":[\"B\"]}","programming,basics"
"CSV Test Q2","CS101","MCQ",2,"What is a function?","[{\"label\":\"A\",\"text_md\":\"A loop\"},{\"label\":\"B\",\"text_md\":\"A reusable block of code\"}]","{\"correct\":[\"B\"]}","programming,functions"
"""
    
    # Create file-like object
    csv_file = BytesIO(csv_content.encode('utf-8'))
    files = {'file': ('test_questions.csv', csv_file, 'text/csv')}
    
    response = requests.post(
        f"{BASE_URL}/api/questions/upload",
        files=files,
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data.get("success") is True
    assert data.get("inserted") >= 2  # Should insert at least 2 questions


def test_upload_with_filters(auth_headers):
    """Test that uploaded questions can be filtered correctly"""
    question = {
        "title": "Filter Test Question",
        "course": "DSA3101",
        "q_type": "MCQ",
        "difficulty": 3,
        "stem_md": "What is the mean?",
        "tags": "statistics,mean,filter-test",
        "options_json": json.dumps([{"label": "A", "text_md": "Average"}]),
        "answer_json": json.dumps({"correct": ["A"]})
    }
    
    # Upload
    upload_response = requests.post(
        f"{BASE_URL}/api/questions/upload",
        json=question,
        headers=auth_headers
    )
    assert upload_response.status_code == 200
    question_id = upload_response.json()["question_ids"][0]
    
    # Test difficulty filter
    response = requests.get(
        f"{BASE_URL}/api/questions",
        params={"difficulty_min": 3, "difficulty_max": 3},
        headers=auth_headers
    )
    assert response.status_code == 200
    questions = response.json().get("items", [])
    assert any(q["id"] == question_id for q in questions)
    
    # Test tag filter
    response = requests.get(
        f"{BASE_URL}/api/questions",
        params={"tag": "filter-test"},
        headers=auth_headers
    )
    assert response.status_code == 200
    questions = response.json().get("items", [])
    assert any(q["id"] == question_id for q in questions)
    
    # Test keyword filter
    response = requests.get(
        f"{BASE_URL}/api/questions",
        params={"q": "Filter Test"},
        headers=auth_headers
    )
    assert response.status_code == 200
    questions = response.json().get("items", [])
    assert any(q["id"] == question_id for q in questions)


def test_upload_validation(auth_headers):
    """Test that upload validates required fields"""
    # Missing title
    invalid_question = {
        "course": "TEST101",
        "stem_md": "Some question"
    }
    
    response = requests.post(
        f"{BASE_URL}/api/questions/upload",
        json=invalid_question,
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    # Should have errors
    assert data.get("errors") is not None or data.get("inserted", 0) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
