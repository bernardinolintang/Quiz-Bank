"""
Test script for user courses API endpoints
Run this after starting the backend to verify the new endpoints work
"""
import requests
import json

BASE_URL = "http://localhost:8000"

def test_nusmods_endpoint():
    """Test NUSMods module fetching"""
    print("\n=== Testing NUSMods Modules Endpoint ===")
    response = requests.get(f"{BASE_URL}/api/nusmods/modules")
    print(f"Status: {response.status_code}")
    if response.ok:
        data = response.json()
        print(f"Found {data.get('count', 0)} modules")
        print(f"Sample modules: {data.get('modules', [])[:5]}")
    else:
        print(f"Error: {response.text}")

def test_user_courses_flow(token):
    """Test full CRUD flow for user courses"""
    print("\n=== Testing User Courses CRUD ===")
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # 1. Get current courses
    print("\n1. GET /api/users/me/courses")
    response = requests.get(f"{BASE_URL}/api/users/me/courses", headers=headers)
    print(f"Status: {response.status_code}")
    if response.ok:
        data = response.json()
        print(f"Current courses: {data.get('count', 0)}")
    else:
        print(f"Error: {response.text}")
        return
    
    # 2. Add a new course
    print("\n2. POST /api/users/me/courses")
    new_course = {
        "course_code": "DSA3101",
        "semester": "AY25/26 Sem 1",
        "status": "In Progress"
    }
    response = requests.post(
        f"{BASE_URL}/api/users/me/courses",
        headers=headers,
        json=new_course
    )
    print(f"Status: {response.status_code}")
    if response.ok:
        data = response.json()
        course_id = data.get("course", {}).get("id")
        print(f"Created course ID: {course_id}")
        
        # 3. Update the course
        if course_id:
            print("\n3. PUT /api/users/me/courses/{id}")
            update_data = {"status": "Completed"}
            response = requests.put(
                f"{BASE_URL}/api/users/me/courses/{course_id}",
                headers=headers,
                json=update_data
            )
            print(f"Status: {response.status_code}")
            if response.ok:
                print("Course updated successfully")
            else:
                print(f"Error: {response.text}")
            
            # 4. Delete the course
            print("\n4. DELETE /api/users/me/courses/{id}")
            response = requests.delete(
                f"{BASE_URL}/api/users/me/courses/{course_id}",
                headers=headers
            )
            print(f"Status: {response.status_code}")
            if response.ok:
                print("Course deleted successfully")
            else:
                print(f"Error: {response.text}")
    else:
        print(f"Error: {response.text}")

def main():
    print("User Courses API Test")
    print("=" * 50)
    
    # Test NUSMods endpoint (no auth required)
    test_nusmods_endpoint()
    
    # For user courses, you need a valid JWT token
    print("\n" + "=" * 50)
    print("To test user courses endpoints, you need to:")
    print("1. Start the backend: python backend/app.py")
    print("2. Login to get a token")
    print("3. Pass the token to test_user_courses_flow()")
    print("\nExample:")
    print("  token = 'your-jwt-token-here'")
    print("  test_user_courses_flow(token)")

if __name__ == "__main__":
    main()
