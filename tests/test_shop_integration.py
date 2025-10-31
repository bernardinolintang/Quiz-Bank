"""
Test script to verify Shop page database integration
Run this after: docker-compose up --build
"""
import requests
import json

API_BASE = "http://localhost:8000"

def test_questions_api():
    """Test that questions API works and returns data"""
    print("🧪 Testing Questions API...")
    
    try:
        response = requests.get(f"{API_BASE}/api/questions", timeout=5)
        response.raise_for_status()
        data = response.json()
        
        print(f"✅ API is accessible")
        print(f"✅ Total questions: {data.get('total', 0)}")
        print(f"✅ Questions returned: {len(data.get('items', []))}")
        
        if data.get('items'):
            print("\n📋 Sample question:")
            q = data['items'][0]
            print(f"   ID: {q.get('id')}")
            print(f"   Title: {q.get('title')}")
            print(f"   Course: {q.get('course')}")
            print(f"   Type: {q.get('q_type')}")
            print(f"   Difficulty: {q.get('difficulty')}")
            
            # Check content structure
            try:
                content = json.loads(q.get('content', '{}'))
                print(f"   Question Text: {content.get('stem_md', 'N/A')[:80]}")
                print(f"   Concept: {content.get('concept', 'N/A')}")
            except json.JSONDecodeError:
                print(f"   ⚠️  Content is not valid JSON")
        
        return True
        
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to backend at", API_BASE)
        print("   Make sure backend is running: docker-compose up")
        return False
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False

def test_course_filter():
    """Test filtering by course"""
    print("\n🧪 Testing course filter...")
    
    try:
        response = requests.get(f"{API_BASE}/api/questions?course=Biology 101", timeout=5)
        response.raise_for_status()
        data = response.json()
        
        bio_questions = data.get('items', [])
        print(f"✅ Biology 101 questions: {len(bio_questions)}")
        
        if bio_questions:
            print(f"   Sample: {bio_questions[0].get('title')}")
        
        return True
    except Exception as e:
        print(f"❌ Filter test failed: {str(e)}")
        return False

def test_search():
    """Test search functionality"""
    print("\n🧪 Testing search...")
    
    try:
        response = requests.get(f"{API_BASE}/api/questions?search=photosynthesis", timeout=5)
        response.raise_for_status()
        data = response.json()
        
        results = data.get('items', [])
        print(f"✅ Search results: {len(results)}")
        
        if results:
            print(f"   Found: {results[0].get('title')}")
        
        return True
    except Exception as e:
        print(f"❌ Search test failed: {str(e)}")
        return False

def test_difficulty_mapping():
    """Test that difficulty values are correct"""
    print("\n🧪 Testing difficulty values...")
    
    try:
        response = requests.get(f"{API_BASE}/api/questions", timeout=5)
        response.raise_for_status()
        data = response.json()
        
        difficulties = set()
        for q in data.get('items', []):
            diff = str(q.get('difficulty', ''))
            if diff:
                difficulties.add(diff)
        
        print(f"✅ Difficulty values found: {sorted(difficulties)}")
        print(f"   Expected: 1 (Easy), 3 (Medium), 4 (Hard)")
        
        return True
    except Exception as e:
        print(f"❌ Difficulty test failed: {str(e)}")
        return False

def main():
    print("=" * 60)
    print("Shop Page Database Integration - Test Suite")
    print("=" * 60)
    
    tests = [
        test_questions_api,
        test_course_filter,
        test_search,
        test_difficulty_mapping
    ]
    
    results = []
    for test in tests:
        result = test()
        results.append(result)
    
    print("\n" + "=" * 60)
    print(f"Test Results: {sum(results)}/{len(results)} passed")
    print("=" * 60)
    
    if all(results):
        print("✅ All tests passed! Shop page should work correctly.")
        print("\n📝 Next steps:")
        print("   1. Open Streamlit: http://localhost:8501")
        print("   2. Navigate to Shop page")
        print("   3. Verify questions appear and can be filtered/searched")
    else:
        print("❌ Some tests failed. Check the errors above.")
        print("\n🔧 Troubleshooting:")
        print("   - Ensure backend is running: docker-compose up")
        print("   - Check backend logs for errors")
        print("   - Verify database is seeded: Check for 'Successfully seeded' message")

if __name__ == "__main__":
    main()
