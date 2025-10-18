# Fix for ZIP Upload 405 Error

## Problem
When uploading a ZIP file in Multi-Format mode, the upload fails with:
```
❌ Upload failed: Server error: 405
```

## Root Cause
The questions blueprint had the wrong URL prefix. It was using `/questions` but the frontend was calling `/api/questions/upload_multi_format`.

HTTP 405 error means "Method Not Allowed" - the route existed but wasn't accepting POST requests, or more likely, the route didn't exist at all at that path.

## Solution
Changed the blueprint URL prefix from `/questions` to `/api/questions` in `backend/questions_blueprint.py`:

```python
# Before:
bp = Blueprint('questions', __name__, url_prefix='/questions')

# After:
bp = Blueprint('questions', __name__, url_prefix='/api/questions')
```

This makes all routes in the blueprint accessible under `/api/questions/*`:
- `/api/questions/ingest_zip`
- `/api/questions/upload_multi_format` ✅ (this is what we need)
- `/api/questions/generate_from_dataset`
- `/api/questions/<qid>/history`
- `/api/questions/<qid>/revert`
- `/api/questions/<qid>/analytics`

## How to Apply the Fix

### Method 1: Restart Backend (Recommended)
1. **Stop the backend**:
   - In the PowerShell terminal where `python app.py` is running
   - Press `Ctrl + C`

2. **Start the backend**:
   ```powershell
   python app.py
   ```

3. **Verify**: You should see:
   ```
   * Running on http://127.0.0.1:8000
   ```

### Method 2: Kill and Restart Process
If the terminal is not responsive:

```powershell
# Kill all Python processes (WARNING: This kills ALL Python processes)
Get-Process python | Stop-Process -Force

# Start backend again
python app.py
```

### Method 3: Use the Start Script
```powershell
.\start-backend.ps1
```

## Testing After Fix

1. **Navigate to Upload page**: http://localhost:8501/Upload

2. **Select Multi-Format mode**:
   - Choose "Multi-Format (PDF/HTML/Word/R/ZIP)"

3. **Upload questions.zip**:
   - Click "Browse files"
   - Select `questions.zip`
   - Click "Upload File"

4. **Expected result**:
   ```
   ✅ Successfully uploaded X questions!
   ```

5. **Verify in Question Bank**:
   - Click "Browse Questions"
   - You should see the uploaded questions

## Debugging

### Check if route exists
In browser, visit: http://localhost:8000/api/questions/upload_multi_format

- **Before fix**: 404 Not Found (route doesn't exist)
- **After fix**: 405 Method Not Allowed (route exists but needs POST, not GET) ✅

### Check backend logs
Look for this line in the terminal where `python app.py` is running:
```
upload_multi_format called; file=questions.zip, ext=.zip
```

### Check all registered routes
Create a test script `list_routes.py`:
```python
from app import app

for rule in app.url_map.iter_rules():
    print(f"{rule.endpoint:40s} {rule.methods:20s} {rule.rule}")
```

Run:
```powershell
python list_routes.py | Select-String "upload"
```

Should show:
```
questions.upload_multi_format    {'POST'}        /api/questions/upload_multi_format
```

## Additional Notes

### Other routes affected
All routes in `questions_blueprint.py` are now under `/api/questions` prefix:
- `/api/questions/ingest_zip` (was `/questions/ingest_zip`)
- `/api/questions/generate_from_dataset` (was `/questions/generate_from_dataset`)
- `/api/questions/<qid>/history` (was `/questions/<qid>/history`)
- `/api/questions/<qid>/revert` (was `/questions/<qid>/revert`)
- `/api/questions/<qid>/analytics` (was `/questions/<qid>/analytics`)

If any code was calling these old paths, it will break and needs to be updated.

### Route conflicts
There are already routes in `app.py` under `/api/questions/*`:
- `/api/questions` (GET) - List questions
- `/api/questions/<qid>` (GET) - Get single question
- `/api/questions/upload` (POST) - CSV/JSON upload
- `/api/questions/<qid>` (PUT) - Update question
- `/api/questions/<qid>/versions` (GET)
- `/api/questions/<qid>/diff` (GET)
- `/api/questions/<qid>/similar` (GET)
- `/api/questions/<qid>/variant` (POST)

The blueprint routes are registered after app routes, so:
- Blueprint routes take precedence for exact matches
- App routes handle the rest

This should work fine as long as there are no exact path conflicts.

## Verification Checklist

After restarting backend:
- [ ] Backend starts without errors
- [ ] Can navigate to Upload page
- [ ] Can select Multi-Format mode
- [ ] Can upload a ZIP file successfully
- [ ] Questions appear in Question Bank
- [ ] No 405 errors in browser console

## If Still Not Working

1. **Check frontend API client** (`frontend/api_client.py`):
   - Ensure `upload_multi_format()` method uses correct URL
   - Current: `self.base_url + "/api/questions/upload_multi_format"` ✅

2. **Check backend logs** for errors:
   - Import errors for PyPDF2, beautifulsoup4, etc.
   - Database connection errors
   - File permission errors

3. **Install missing dependencies**:
   ```powershell
   pip install PyPDF2 beautifulsoup4 pytesseract Pillow
   ```

4. **Check file permissions**:
   - Ensure temp directory is writable
   - Check: `os.makedirs(tmpdir, exist_ok=True)` in code

5. **Enable debug mode** in `app.py`:
   ```python
   app.run(host='0.0.0.0', port=8000, debug=True)
   ```

## Success Criteria

✅ Backend starts without errors
✅ Route `/api/questions/upload_multi_format` is registered
✅ ZIP file uploads successfully
✅ Questions extracted and saved to database
✅ Questions visible in Question Bank

---

**Fixed By**: URL prefix change in questions_blueprint.py
**File Changed**: `backend/questions_blueprint.py` line 11
**Requires**: Backend restart
**Status**: Ready to test
