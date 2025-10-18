"""
Test for question variants and version history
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
def sample_question(auth_headers):
    """Create a sample question for testing"""
    question = {
        "title": "Original Question for Testing",
        "course": "TEST101",
        "q_type": "MCQ",
        "difficulty": 2,
        "stem_md": "What is the original answer?",
        "options_json": json.dumps([
            {"label": "A", "text_md": "Option 1"},
            {"label": "B", "text_md": "Option 2"}
        ]),
        "answer_json": json.dumps({"correct": ["A"]}),
        "tags": "version-test,original",
        "explanation_md": "Original explanation"
    }
    
    response = requests.post(
        f"{BASE_URL}/api/questions/upload",
        json=question,
        headers=auth_headers
    )
    
    assert response.status_code == 200
    question_id = response.json()["question_ids"][0]
    return question_id


def test_update_question_creates_version(auth_headers, sample_question):
    """Test that updating a question creates a version in history"""
    question_id = sample_question
    
    # Get initial versions (should have 1 - the initial creation)
    versions_response = requests.get(
        f"{BASE_URL}/api/questions/{question_id}/versions",
        headers=auth_headers
    )
    assert versions_response.status_code == 200
    initial_versions = versions_response.json()
    assert initial_versions.get("count", 0) >= 1
    
    # Update the question
    update_data = {
        "title": "Updated Question Title",
        "difficulty": 3,
        "tags": "version-test,updated"
    }
    
    update_response = requests.put(
        f"{BASE_URL}/api/questions/{question_id}",
        json=update_data,
        headers=auth_headers
    )
    assert update_response.status_code == 200
    
    # Get versions again (should have 1 more)
    versions_response = requests.get(
        f"{BASE_URL}/api/questions/{question_id}/versions",
        headers=auth_headers
    )
    assert versions_response.status_code == 200
    new_versions = versions_response.json()
    assert new_versions.get("count", 0) > initial_versions.get("count", 0)


def test_version_history_structure(auth_headers, sample_question):
    """Test that version history returns correct structure"""
    question_id = sample_question
    
    response = requests.get(
        f"{BASE_URL}/api/questions/{question_id}/versions",
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert "versions" in data
    assert "count" in data
    assert isinstance(data["versions"], list)
    
    if len(data["versions"]) > 0:
        version = data["versions"][0]
        assert "revision_id" in version
        assert "title" in version
        assert "edited_at" in version
        assert "editor_email" in version


def test_diff_endpoint(auth_headers, sample_question):
    """Test HTML diff generation between versions"""
    question_id = sample_question
    
    # Update question to create a new version
    update_data = {
        "title": "Modified Title for Diff Test",
        "tags": "version-test,modified,diff-test"
    }
    
    requests.put(
        f"{BASE_URL}/api/questions/{question_id}",
        json=update_data,
        headers=auth_headers
    )
    
    # Get versions
    versions_response = requests.get(
        f"{BASE_URL}/api/questions/{question_id}/versions",
        headers=auth_headers
    )
    versions = versions_response.json()["versions"]
    
    if len(versions) >= 2:
        # Get diff between first and second version
        rev_from = versions[1]["revision_id"]  # Older
        rev_to = versions[0]["revision_id"]    # Newer
        
        diff_response = requests.get(
            f"{BASE_URL}/api/questions/{question_id}/diff",
            params={"from": rev_from, "to": rev_to},
            headers=auth_headers
        )
        
        assert diff_response.status_code == 200
        diff_data = diff_response.json()
        
        assert "html" in diff_data
        assert isinstance(diff_data["html"], str)
        assert len(diff_data["html"]) > 0
        assert "<table" in diff_data["html"].lower()  # Should be HTML table


def test_create_variant(auth_headers, sample_question):
    """Test creating a variant of a question"""
    question_id = sample_question
    
    # Create variant
    variant_payload = {
        "title": "Custom Variant Title"
    }
    
    response = requests.post(
        f"{BASE_URL}/api/questions/{question_id}/variant",
        json=variant_payload,
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert data.get("success") is True
    assert "new_id" in data
    assert "title" in data
    assert data["new_id"] != question_id  # Should be different ID
    
    # Verify variant exists
    variant_id = data["new_id"]
    get_response = requests.get(
        f"{BASE_URL}/api/questions",
        params={"q": data["title"]},
        headers=auth_headers
    )
    
    assert get_response.status_code == 200
    questions = get_response.json().get("items", [])
    assert any(q["id"] == variant_id for q in questions)


def test_variant_has_version_history(auth_headers, sample_question):
    """Test that variant has its own version history"""
    question_id = sample_question
    
    # Create variant
    response = requests.post(
        f"{BASE_URL}/api/questions/{question_id}/variant",
        json={},
        headers=auth_headers
    )
    
    assert response.status_code == 200
    variant_id = response.json()["new_id"]
    
    # Get variant's versions
    versions_response = requests.get(
        f"{BASE_URL}/api/questions/{variant_id}/versions",
        headers=auth_headers
    )
    
    assert versions_response.status_code == 200
    versions = versions_response.json()
    
    # Variant should have at least 1 version (initial creation)
    assert versions.get("count", 0) >= 1


def test_multiple_updates_create_timeline(auth_headers, sample_question):
    """Test that multiple updates create a proper version timeline"""
    question_id = sample_question
    
    # Make 3 updates
    for i in range(3):
        update_data = {
            "title": f"Update {i+1}",
            "tags": f"version-test,update-{i+1}"
        }
        
        response = requests.put(
            f"{BASE_URL}/api/questions/{question_id}",
            json=update_data,
            headers=auth_headers
        )
        assert response.status_code == 200
    
    # Get versions
    versions_response = requests.get(
        f"{BASE_URL}/api/questions/{question_id}/versions",
        headers=auth_headers
    )
    
    assert versions_response.status_code == 200
    versions = versions_response.json()["versions"]
    
    # Should have at least 4 versions (1 initial + 3 updates)
    assert len(versions) >= 4
    
    # Versions should be ordered by edited_at DESC
    timestamps = [v["edited_at"] for v in versions]
    assert timestamps == sorted(timestamps, reverse=True)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
