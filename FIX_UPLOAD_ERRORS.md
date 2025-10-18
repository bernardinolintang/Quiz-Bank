# Fix for Upload Issues

## Issues Found

### 1. ZIP Upload - "cannot access local variable 'text'"
**Error**: `{'error':"cannot access local variable 'text' where it is not associated with a value", 'file': 'questions/dsa3101/...pdf'}`

**Root Cause**: 
The variable name `text` conflicts with the SQLAlchemy `text` import. When processing files in the ZIP, the code tries to use `text` as a variable to store extracted text, but `text` is already imported from `sqlalchemy`.

```python
from sqlalchemy import text  # ← This is a function
# ...
text, _ = extract_any_file(tf)  # ← This tries to assign to 'text' variable
content_str = json.dumps({'stem_md': text[:1000]})  # ← Fails because 'text' is still the function
```

**Fix**: Renamed the variable from `text` to `extracted_text` to avoid the naming conflict.

---

### 2. ZIP Upload - "'str' object is not callable"
**Error**: `{'error':"'str' object is not callable", 'file': 'questions/dsa3101/...docx'}`

**Root Cause**:
Same issue - after the variable name conflict, `text` becomes a string on the first file, then subsequent uses of `text()` from SQLAlchemy fail because Python thinks it's a string.

**Fix**: Same as above - use `extracted_text` variable name.

---

### 3. Single Question Creation - "IndexError: list index out of range"
**Error**: In `5_Upload.py` line 215

**Root Cause**:
```python
st.info(f"Question ID: {result.get('question_ids', [''])[0]}")
```

If the result doesn't have `question_ids` or it's an empty list, accessing `[0]` fails.

**Fix**: Added check before accessing the list:
```python
question_ids = result.get('question_ids', [])
if question_ids:
    st.info(f"Question ID: {question_ids[0]}")
```

---

### 4. ZIP Upload - 0 questions inserted
**Root Cause**: Even though errors occurred, the code continued but didn't successfully insert any questions due to the variable naming issues above.

**Fix**: After fixing the variable name conflict, questions should be inserted successfully.

---

## Files Changed

### 1. `backend/questions_blueprint.py`
Changed variable name from `text` to `extracted_text` to avoid conflict with SQLAlchemy's `text`:

```python
# Before:
text, _ = extract_any_file(tf)
content_str = json.dumps({'stem_md': text[:1000], 'full_text': text})

# After:
extracted_text, extract_error = extract_any_file(tf)
if not extract_error:
    content_str = json.dumps({'stem_md': extracted_text[:1000], 'full_text': extracted_text})
else:
    raise Exception(f"Text extraction error: {extract_error}")
```

Also added better error handling:
- Check for errors from `pdf_to_latex()` and `extract_any_file()`
- Only insert question if content was successfully extracted
- Raise meaningful exceptions with error details

### 2. `frontend/pages/5_Upload.py`
Fixed IndexError when accessing question IDs:

```python
# Before:
st.info(f"Question ID: {result.get('question_ids', [''])[0]}")

# After:
question_ids = result.get('question_ids', [])
if question_ids:
    st.info(f"Question ID: {question_ids[0]}")
```

---

## How to Apply Fixes

### Step 1: Restart Backend
The backend code has been updated, so you need to restart the Flask server:

```powershell
# In the terminal running python app.py
# Press Ctrl + C to stop

# Then restart
python app.py
```

### Step 2: Refresh Frontend
Refresh your browser page:
- Press `F5` or `Ctrl + R`

### Step 3: Test ZIP Upload Again
1. Go to Upload page
2. Select "Multi-Format (PDF/HTML/Word/R/ZIP)"
3. Upload `questions.zip`
4. Should see: ✅ **Successfully uploaded X questions!** (where X > 0)

### Step 4: Test Single Question Creation
1. Fill in the single question form on the right side
2. Click "Create Question"
3. Should see: ✅ **Question created successfully!**

---

## What to Expect After Fix

### ZIP Upload Success:
```
✅ Successfully uploaded 67 questions!
```

Instead of:
```
✅ Successfully uploaded 0 questions!
⚠️ 67 questions had errors:
- {'error':"cannot access local variable 'text'", 'file': '...'}
```

### Single Question Success:
```
✅ Question created successfully!
Question ID: abc123-def456-...
🎈 (balloons animation)
```

Instead of:
```
IndexError: list index out of range
```

---

## Supported File Formats in ZIP

After the fix, the following file types in the ZIP will be processed correctly:

| Format | Extension | Processing |
|--------|-----------|------------|
| PDF | `.pdf` | Converts to LaTeX |
| HTML | `.html`, `.htm` | Extracts clean text |
| Word | `.docx` | Extracts paragraphs |
| R Script | `.r` | Extracts comments |
| Other | `.txt`, `.md` | Basic text extraction |

**Note**: Files like `.doc` (old Word format) are not supported. Convert to `.docx` first.

---

## Debugging

### If ZIP upload still shows errors:

1. **Check file types in ZIP**:
   - Ensure files are in supported formats
   - Convert old formats (e.g., `.doc` → `.docx`)

2. **Check file contents**:
   - PDFs should have text (not just images)
   - For scanned PDFs, install Tesseract OCR

3. **Check backend logs**:
   Look for specific error messages:
   ```
   Error processing XYZ.pdf from ZIP: ...
   ```

4. **Test individual files first**:
   - Extract a problematic file from the ZIP
   - Upload it individually in Multi-Format mode
   - See the specific error

### If single question still fails:

1. **Check required fields**:
   - Title and Question Stem are required
   - For MCQ: Options and correct answers required

2. **Check backend logs**:
   Look for authentication or database errors

3. **Verify API client**:
   - Frontend should call `/api/questions/upload`
   - Check Network tab in browser DevTools

---

## Additional Notes

### Variable Naming Best Practice
This issue highlights why it's important to avoid shadowing built-in or imported names:

❌ **Bad**:
```python
from sqlalchemy import text
text, _ = extract_file()  # Shadows the import
```

✅ **Good**:
```python
from sqlalchemy import text
extracted_text, _ = extract_file()  # Clear, no conflict
```

### Error Handling Improvement
The fix also improves error handling:
- Errors from extractors are now caught and logged
- Questions are only inserted if extraction succeeds
- Error messages are more descriptive

---

## Verification Checklist

After applying fixes:
- [ ] Backend restarted successfully
- [ ] No import errors in backend logs
- [ ] ZIP upload shows N questions inserted (N > 0)
- [ ] ZIP upload errors are now meaningful (if any)
- [ ] Single question creation works without IndexError
- [ ] Questions appear in Question Bank
- [ ] Can view uploaded question details

---

**Status**: ✅ Fixes Applied
**Restart Required**: Yes (backend only)
**Expected Result**: ZIP uploads work, single question creation works
