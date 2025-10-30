# Quick Reference: My Profile Changes

## 🚀 Quick Start (3 Steps)

```powershell
# 1. Run migration
$env:DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/postgres"
python scripts/migrate_014_user_courses.py

# 2. Start backend
python app.py

# 3. Start frontend (in new terminal)
cd frontend
streamlit run Homepage.py
```

## 📁 What Changed?

| File | Changes | Lines Added |
|------|---------|-------------|
| `app.py` | 6 new API endpoints + table | ~250 |
| `frontend/api_client.py` | 5 new methods | ~120 |
| `frontend/pages/My Profile.py` | Complete rewrite | ~280 |
| `requirements.txt` | Added `requests` | 1 |

## 🔗 New API Endpoints

```
GET    /api/users/me                    # User profile with name
GET    /api/users/me/courses            # List courses
POST   /api/users/me/courses            # Add course
PUT    /api/users/me/courses/{id}       # Update course
DELETE /api/users/me/courses/{id}       # Delete course
GET    /api/nusmods/modules             # NUSMods modules
```

## 🎯 Features Implemented

✅ Dynamic user name from database  
✅ NUSMods API integration (DSA/DSE/DSS/ST modules)  
✅ Ordered semester dropdown (AY23/24 to AY25/26)  
✅ Status dropdown (Completed/In Progress/To Be Taught)  
✅ Add/Edit/Delete rows  
✅ Persistent storage  
✅ Auto-refresh  
✅ Error handling  

## 🧪 Test Commands

```bash
# Test NUSMods endpoint
curl http://localhost:8000/api/nusmods/modules

# Test with authentication (replace TOKEN)
curl -H "Authorization: Bearer TOKEN" \
  http://localhost:8000/api/users/me/courses
```

## 📚 Documentation

- `IMPLEMENTATION_SUMMARY.md` - Complete overview
- `PROFILE_UPDATES.md` - Technical details
- `TESTING_GUIDE.md` - Testing instructions
- `scripts/test_user_courses_api.py` - Test script

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| Migration fails | Check DATABASE_URL env var |
| Backend error | Check logs, verify DB connection |
| Empty dropdowns | Check internet for NUSMods API |
| "Unauthorized" | Login first, check token |
| Changes don't save | Click "Save Changes" button |

## 📞 Quick Help

```python
# In Python console or script:
from frontend.api_client import api_client

# Login
result = api_client.login("user@example.com", "password")
token = result.get("token")
api_client.set_token(token)

# Get courses
courses = api_client.get_user_courses()
print(courses)

# Add course
api_client.add_user_course("DSA3101", "AY25/26 Sem 1", "In Progress")
```

---
**Ready to test!** See `TESTING_GUIDE.md` for detailed instructions.
