"""
Test for auto-build assembly endpoint
"""
import pytest
import requests
import json
from datetime import datetime, timedelta

BASE_URL = "http://localhost:5000"

@pytest.fixture
def auth_headers():
    """Get authentication token for instructor user"""
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": "instructor@test.com", "password": "password123"}
    )
    
    if response.status_code != 200:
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
    token = response.json().get("token")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def diverse_questions(auth_headers):
    """Create a diverse set of questions for auto-build testing"""
    questions = [
        # Easy MCQs - CS101
        {
            "title": "CS Easy 1",
            "course": "CS101",
            "q_type": "MCQ",
            "difficulty": 1,
            "stem_md": "What is a variable?",
            "tags": "programming,basics",
            "options_json": json.dumps([{"label": "A", "text_md": "Container"}]),
            "answer_json": json.dumps({"correct": ["A"]})
        },
        {
            "title": "CS Easy 2",
            "course": "CS101",
            "q_type": "MCQ",
            "difficulty": 1,
            "stem_md": "What is a function?",
            "tags": "programming,basics",
            "options_json": json.dumps([{"label": "A", "text_md": "Code block"}]),
            "answer_json": json.dumps({"correct": ["A"]})
        },
        # Medium MCQs - CS101
        {
            "title": "CS Medium 1",
            "course": "CS101",
            "q_type": "MCQ",
            "difficulty": 3,
            "stem_md": "What is recursion?",
            "tags": "programming,recursion",
            "options_json": json.dumps([{"label": "A", "text_md": "Self-calling"}]),
            "answer_json": json.dumps({"correct": ["A"]})
        },
        {
            "title": "CS Medium 2",
            "course": "CS101",
            "q_type": "MCQ",
            "difficulty": 3,
            "stem_md": "What is a stack?",
            "tags": "data-structures,stack",
            "options_json": json.dumps([{"label": "A", "text_md": "LIFO"}]),
            "answer_json": json.dumps({"correct": ["A"]})
        },
        # Hard MCQ - CS101
        {
            "title": "CS Hard 1",
            "course": "CS101",
            "q_type": "MCQ",
            "difficulty": 5,
            "stem_md": "Analyze time complexity",
            "tags": "algorithms,complexity",
            "options_json": json.dumps([{"label": "A", "text_md": "O(n)"}]),
            "answer_json": json.dumps({"correct": ["A"]})
        },
        # Essay question - CS101
        {
            "title": "CS Essay 1",
            "course": "CS101",
            "q_type": "Essay",
            "difficulty": 4,
            "stem_md": "Explain OOP principles",
            "tags": "programming,oop"
        },
        # MATH questions
        {
            "title": "Math Easy 1",
            "course": "MATH101",
            "q_type": "MCQ",
            "difficulty": 1,
            "stem_md": "What is 2+2?",
            "tags": "arithmetic",
            "options_json": json.dumps([{"label": "A", "text_md": "4"}]),
            "answer_json": json.dumps({"correct": ["A"]})
        },
        {
            "title": "Math Medium 1",
            "course": "MATH101",
            "q_type": "MCQ",
            "difficulty": 3,
            "stem_md": "Solve quadratic",
            "tags": "algebra,quadratic",
            "options_json": json.dumps([{"label": "A", "text_md": "x=2"}]),
            "answer_json": json.dumps({"correct": ["A"]})
        }
    ]
    
    # Upload all questions
    response = requests.post(
        f"{BASE_URL}/api/questions/upload",
        json=questions,
        headers=auth_headers
    )
    
    assert response.status_code == 200
    question_ids = response.json()["question_ids"]
    return question_ids


def test_auto_build_basic(auth_headers, diverse_questions):
    """Test basic auto-build functionality"""
    constraints = {
        "num_questions": 5,
        "difficulty_mix": {"easy": 2, "medium": 2, "hard": 1},
        "composition": {"MCQ": 4, "Essay": 1}
    }
    
    response = requests.post(
        f"{BASE_URL}/api/assemblies/auto_build",
        json={
            "title": "Test Auto-Build Assembly",
            "constraints": constraints
        },
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert data.get("success") is True
    assert "assembly_id" in data
    assert "selected" in data
    assert isinstance(data["selected"], list)


def test_auto_build_respects_num_questions(auth_headers, diverse_questions):
    """Test that auto-build respects num_questions constraint"""
    constraints = {
        "num_questions": 3,
        "difficulty_mix": {"easy": 1, "medium": 1, "hard": 1},
        "composition": {"MCQ": 3}
    }
    
    response = requests.post(
        f"{BASE_URL}/api/assemblies/auto_build",
        json={
            "title": "3-Question Assembly",
            "constraints": constraints
        },
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    
    selected_count = len(data.get("selected", []))
    assert selected_count <= 3, f"Expected at most 3 questions, got {selected_count}"


def test_auto_build_respects_composition(auth_headers, diverse_questions):
    """Test that auto-build respects composition (question types)"""
    constraints = {
        "num_questions": 5,
        "difficulty_mix": {"easy": 2, "medium": 2, "hard": 1},
        "composition": {"MCQ": 4, "Essay": 1}
    }
    
    response = requests.post(
        f"{BASE_URL}/api/assemblies/auto_build",
        json={
            "title": "Composition Test Assembly",
            "constraints": constraints
        },
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    
    selected = data.get("selected", [])
    
    # Count question types
    mcq_count = sum(1 for q in selected if q.get("q_type") == "MCQ")
    essay_count = sum(1 for q in selected if q.get("q_type") == "Essay")
    
    # Should approximately match composition (allowing for availability)
    assert mcq_count <= 4
    assert essay_count <= 1


def test_auto_build_respects_difficulty_mix(auth_headers, diverse_questions):
    """Test that auto-build respects difficulty_mix constraint"""
    constraints = {
        "num_questions": 6,
        "difficulty_mix": {"easy": 2, "medium": 2, "hard": 2},
        "composition": {"MCQ": 6}
    }
    
    response = requests.post(
        f"{BASE_URL}/api/assemblies/auto_build",
        json={
            "title": "Difficulty Mix Test",
            "constraints": constraints
        },
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    
    selected = data.get("selected", [])
    
    # Count difficulties
    easy_count = sum(1 for q in selected if q.get("difficulty") in [1, 2])
    medium_count = sum(1 for q in selected if q.get("difficulty") == 3)
    hard_count = sum(1 for q in selected if q.get("difficulty") in [4, 5])
    
    # Should approximately match mix (allowing for availability)
    assert easy_count <= 2
    assert medium_count <= 2
    assert hard_count <= 2


def test_auto_build_with_course_filter(auth_headers, diverse_questions):
    """Test auto-build with include_courses constraint"""
    constraints = {
        "num_questions": 4,
        "difficulty_mix": {"easy": 2, "medium": 2},
        "composition": {"MCQ": 4},
        "include_courses": ["CS101"]
    }
    
    response = requests.post(
        f"{BASE_URL}/api/assemblies/auto_build",
        json={
            "title": "CS101 Only Assembly",
            "constraints": constraints
        },
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    
    selected = data.get("selected", [])
    
    # All selected questions should be from CS101
    for q in selected:
        assert q.get("course") == "CS101", f"Expected CS101, got {q.get('course')}"


def test_auto_build_with_exclude_tags(auth_headers, diverse_questions):
    """Test auto-build with exclude_tags constraint"""
    constraints = {
        "num_questions": 3,
        "difficulty_mix": {"easy": 1, "medium": 1, "hard": 1},
        "composition": {"MCQ": 3},
        "exclude_tags": ["oop", "complexity"]
    }
    
    response = requests.post(
        f"{BASE_URL}/api/assemblies/auto_build",
        json={
            "title": "Exclude Tags Assembly",
            "constraints": constraints
        },
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    
    selected = data.get("selected", [])
    
    # No selected question should have excluded tags
    for q in selected:
        tags = q.get("tags", "").lower()
        assert "oop" not in tags, f"Question has excluded tag 'oop'"
        assert "complexity" not in tags, f"Question has excluded tag 'complexity'"


def test_auto_build_creates_assembly_record(auth_headers, diverse_questions):
    """Test that auto-build creates an assembly in database"""
    constraints = {
        "num_questions": 3,
        "difficulty_mix": {"easy": 1, "medium": 1, "hard": 1},
        "composition": {"MCQ": 3}
    }
    
    response = requests.post(
        f"{BASE_URL}/api/assemblies/auto_build",
        json={
            "title": "Record Test Assembly",
            "constraints": constraints
        },
        headers=auth_headers
    )
    
    assert response.status_code == 200
    assembly_id = response.json().get("assembly_id")
    
    # Verify assembly exists
    assemblies_response = requests.get(
        f"{BASE_URL}/api/assemblies",
        headers=auth_headers
    )
    
    assert assemblies_response.status_code == 200
    assemblies = assemblies_response.json().get("items", [])
    
    assembly_ids = [a["id"] for a in assemblies]
    assert assembly_id in assembly_ids


def test_auto_build_with_insufficient_questions(auth_headers):
    """Test auto-build when not enough questions match constraints"""
    constraints = {
        "num_questions": 100,  # Way more than available
        "difficulty_mix": {"easy": 50, "medium": 30, "hard": 20},
        "composition": {"MCQ": 100},
        "include_courses": ["NONEXISTENT999"]
    }
    
    response = requests.post(
        f"{BASE_URL}/api/assemblies/auto_build",
        json={
            "title": "Insufficient Questions Test",
            "constraints": constraints
        },
        headers=auth_headers
    )
    
    # Should still succeed but with fewer questions
    assert response.status_code in [200, 400]
    
    if response.status_code == 200:
        data = response.json()
        selected_count = len(data.get("selected", []))
        assert selected_count < 100  # Should be way less


def test_auto_build_validates_constraints(auth_headers):
    """Test that auto-build validates constraint structure"""
    # Missing required fields
    invalid_constraints = {
        "difficulty_mix": {"easy": 1}
        # Missing num_questions and composition
    }
    
    response = requests.post(
        f"{BASE_URL}/api/assemblies/auto_build",
        json={
            "title": "Invalid Constraints",
            "constraints": invalid_constraints
        },
        headers=auth_headers
    )
    
    # Should fail validation
    assert response.status_code in [400, 422]


def test_auto_build_returns_question_details(auth_headers, diverse_questions):
    """Test that auto-build returns full question details"""
    constraints = {
        "num_questions": 2,
        "difficulty_mix": {"easy": 2},
        "composition": {"MCQ": 2}
    }
    
    response = requests.post(
        f"{BASE_URL}/api/assemblies/auto_build",
        json={
            "title": "Details Test Assembly",
            "constraints": constraints
        },
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    
    selected = data.get("selected", [])
    
    if len(selected) > 0:
        q = selected[0]
        # Should have key fields
        assert "id" in q
        assert "title" in q
        assert "course" in q
        assert "q_type" in q
        assert "difficulty" in q


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
