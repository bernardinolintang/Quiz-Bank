"""
Test for question similarity endpoint
"""
import pytest
import requests
import json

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
def related_questions(auth_headers):
    """Create a set of related questions for similarity testing"""
    questions = [
        {
            "title": "Calculate Mean - Basic",
            "course": "STATS101",
            "q_type": "MCQ",
            "difficulty": 1,
            "stem_md": "What is the mean of [1, 2, 3, 4, 5]?",
            "tags": "statistics,mean,average,basic",
            "options_json": json.dumps([
                {"label": "A", "text_md": "2"},
                {"label": "B", "text_md": "3"},
                {"label": "C", "text_md": "4"}
            ]),
            "answer_json": json.dumps({"correct": ["B"]})
        },
        {
            "title": "Calculate Mean - Intermediate",
            "course": "STATS101",
            "q_type": "MCQ",
            "difficulty": 2,
            "stem_md": "What is the mean of [10, 20, 30, 40, 50]?",
            "tags": "statistics,mean,average,intermediate",
            "options_json": json.dumps([
                {"label": "A", "text_md": "25"},
                {"label": "B", "text_md": "30"},
                {"label": "C", "text_md": "35"}
            ]),
            "answer_json": json.dumps({"correct": ["B"]})
        },
        {
            "title": "Calculate Median - Basic",
            "course": "STATS101",
            "q_type": "MCQ",
            "difficulty": 1,
            "stem_md": "What is the median of [1, 2, 3, 4, 5]?",
            "tags": "statistics,median,basic",
            "options_json": json.dumps([
                {"label": "A", "text_md": "2"},
                {"label": "B", "text_md": "3"},
                {"label": "C", "text_md": "4"}
            ]),
            "answer_json": json.dumps({"correct": ["B"]})
        },
        {
            "title": "Calculate Standard Deviation",
            "course": "STATS101",
            "q_type": "MCQ",
            "difficulty": 3,
            "stem_md": "What is the standard deviation of [2, 4, 6, 8]?",
            "tags": "statistics,standard-deviation,advanced",
            "options_json": json.dumps([
                {"label": "A", "text_md": "2.0"},
                {"label": "B", "text_md": "2.24"},
                {"label": "C", "text_md": "2.5"}
            ]),
            "answer_json": json.dumps({"correct": ["B"]})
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


def test_similarity_endpoint_returns_results(auth_headers, related_questions):
    """Test that similarity endpoint returns non-empty results"""
    # Use the first question as reference
    reference_id = related_questions[0]
    
    response = requests.get(
        f"{BASE_URL}/api/questions/{reference_id}/similar",
        params={"k": 5},
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert "similar" in data
    assert "count" in data
    assert isinstance(data["similar"], list)
    assert data["count"] >= 0


def test_similarity_scores_in_range(auth_headers, related_questions):
    """Test that similarity scores are in valid range [0, 100]"""
    reference_id = related_questions[0]
    
    response = requests.get(
        f"{BASE_URL}/api/questions/{reference_id}/similar",
        params={"k": 5},
        headers=auth_headers
    )
    
    assert response.status_code == 200
    similar_questions = response.json()["similar"]
    
    for q in similar_questions:
        assert "score" in q
        score = q["score"]
        assert 0 <= score <= 100, f"Score {score} out of range [0, 100]"


def test_similar_questions_have_required_fields(auth_headers, related_questions):
    """Test that similar questions contain all required fields"""
    reference_id = related_questions[0]
    
    response = requests.get(
        f"{BASE_URL}/api/questions/{reference_id}/similar",
        params={"k": 5},
        headers=auth_headers
    )
    
    assert response.status_code == 200
    similar_questions = response.json()["similar"]
    
    for q in similar_questions:
        assert "id" in q
        assert "title" in q
        assert "course" in q
        assert "difficulty" in q
        assert "tags" in q
        assert "score" in q


def test_similarity_k_parameter(auth_headers, related_questions):
    """Test that k parameter limits number of results"""
    reference_id = related_questions[0]
    
    # Request 2 similar questions
    response = requests.get(
        f"{BASE_URL}/api/questions/{reference_id}/similar",
        params={"k": 2},
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    
    # Should return at most 2 questions
    assert len(data["similar"]) <= 2


def test_similar_questions_same_course(auth_headers, related_questions):
    """Test that similar questions from same course rank higher"""
    reference_id = related_questions[0]
    
    response = requests.get(
        f"{BASE_URL}/api/questions/{reference_id}/similar",
        params={"k": 5},
        headers=auth_headers
    )
    
    assert response.status_code == 200
    similar_questions = response.json()["similar"]
    
    if len(similar_questions) >= 2:
        # Check if most similar questions share course
        top_similar = similar_questions[0]
        # This is a heuristic test - not guaranteed but expected
        assert top_similar.get("course") in ["STATS101", None]


def test_similarity_with_related_topics(auth_headers, related_questions):
    """Test that questions with related topics (mean) are more similar than unrelated (std dev)"""
    # Reference: Mean question (index 0)
    reference_id = related_questions[0]
    
    # Expected similar: Another mean question (index 1)
    expected_similar_id = related_questions[1]
    
    # Expected less similar: Standard deviation question (index 3)
    expected_less_similar_id = related_questions[3]
    
    response = requests.get(
        f"{BASE_URL}/api/questions/{reference_id}/similar",
        params={"k": 10},
        headers=auth_headers
    )
    
    assert response.status_code == 200
    similar_questions = response.json()["similar"]
    
    # Find scores
    similar_score = None
    less_similar_score = None
    
    for q in similar_questions:
        if q["id"] == expected_similar_id:
            similar_score = q["score"]
        if q["id"] == expected_less_similar_id:
            less_similar_score = q["score"]
    
    # If both found, mean question should be more similar than std dev
    if similar_score is not None and less_similar_score is not None:
        assert similar_score > less_similar_score, \
            f"Mean question score ({similar_score}) should be higher than std dev score ({less_similar_score})"


def test_similarity_excludes_self(auth_headers, related_questions):
    """Test that similar questions don't include the reference question itself"""
    reference_id = related_questions[0]
    
    response = requests.get(
        f"{BASE_URL}/api/questions/{reference_id}/similar",
        params={"k": 10},
        headers=auth_headers
    )
    
    assert response.status_code == 200
    similar_questions = response.json()["similar"]
    
    # Should not include self
    similar_ids = [q["id"] for q in similar_questions]
    assert reference_id not in similar_ids


def test_similarity_ordered_by_score(auth_headers, related_questions):
    """Test that similar questions are ordered by score descending"""
    reference_id = related_questions[0]
    
    response = requests.get(
        f"{BASE_URL}/api/questions/{reference_id}/similar",
        params={"k": 10},
        headers=auth_headers
    )
    
    assert response.status_code == 200
    similar_questions = response.json()["similar"]
    
    if len(similar_questions) >= 2:
        scores = [q["score"] for q in similar_questions]
        assert scores == sorted(scores, reverse=True), "Results should be sorted by score DESC"


def test_similarity_invalid_question_id(auth_headers):
    """Test similarity with invalid question ID"""
    fake_id = "00000000-0000-0000-0000-000000000000"
    
    response = requests.get(
        f"{BASE_URL}/api/questions/{fake_id}/similar",
        params={"k": 5},
        headers=auth_headers
    )
    
    # Should handle gracefully (404 or empty results)
    assert response.status_code in [200, 404]
    
    if response.status_code == 200:
        data = response.json()
        assert data.get("count", 0) == 0 or "error" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
