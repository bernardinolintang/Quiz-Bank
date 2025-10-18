# Multi-Format Upload Feature

## Overview
The application now supports uploading questions from multiple file formats beyond CSV and JSON, including PDF, HTML, Word documents, R scripts, and ZIP archives.

## Supported File Formats

### 1. **PDF Files (.pdf)**
- **Processing**: Converts PDF documents to LaTeX format
- **Features**:
  - Text extraction from all pages
  - Math symbol conversion (×, ÷, ≤, ≥, Greek letters → LaTeX)
  - LaTeX special character escaping
  - Image extraction as PNG files
  - OCR support for image-only PDFs (requires pytesseract)
- **Output**: Questions stored with LaTeX-formatted content
- **Use Case**: Academic papers, textbooks, mathematical content

### 2. **HTML Files (.html, .htm)**
- **Processing**: Extracts clean text from web pages
- **Features**:
  - Removes scripts, styles, and navigation elements
  - Cleans whitespace and formatting
  - Preserves semantic structure
- **Output**: Plain text questions with auto-detected type
- **Use Case**: Web-based content, online resources

### 3. **Word Documents (.docx)**
- **Processing**: Extracts text from Microsoft Word files
- **Features**:
  - Paragraph extraction
  - Table content extraction
  - Preserves document structure
- **Output**: Plain text questions with metadata
- **Use Case**: Question banks in Word format, instructor materials

### 4. **R Scripts (.r)**
- **Processing**: Extracts comments and code
- **Features**:
  - Comment extraction (documentation/questions)
  - Full code extraction
  - Preserves code structure
- **Output**: Questions with R code context
- **Use Case**: Statistics courses, R programming assignments

### 5. **Markdown/Text Files (.md, .txt)**
- **Processing**: Parses plain text
- **Features**:
  - Auto-detects question types (MCQ, FITB, Essay)
  - Extracts course/subject from text patterns
  - Keyword-based question detection
- **Output**: Structured questions from free text
- **Use Case**: Quick text-based question entry

### 6. **ZIP Archives (.zip)**
- **Processing**: Unpacks and processes all contained files
- **Features**:
  - Recursive file processing
  - Handles mixed file types
  - Batch processing
- **Output**: Multiple questions from multiple files
- **Use Case**: Bulk uploads, course material packages

## Auto-Detection Features

### Question Type Detection
The system automatically detects question types based on keywords:
- **MCQ**: "multiple choice", "select one", "choose the", "which of the following"
- **FITB**: "fill in blank", "complete the", "fill in the"
- **Essay**: "essay", "explain", "describe", "discuss", "analyze"

### Course/Subject Extraction
Automatically extracts course information from patterns like:
- "Course: DSA3101"
- "Subject: Statistics"
- "DSA3101:", "STAT3001:"

## Backend Implementation

### API Endpoint
```
POST /api/questions/upload_multi_format
Content-Type: multipart/form-data
Authorization: Bearer <token>

Body:
  file: <file-object>
```

### Response Format
```json
{
  "success": true,
  "inserted": 5,
  "question_ids": ["uuid1", "uuid2", "uuid3", ...],
  "errors": ["Error in file X: ...", ...]
}
```

### Database Storage
Questions are stored in the `questions` table with:
- `content` JSON field containing:
  - `stem_md`: Question text
  - `latex_full`: Full LaTeX content (for PDFs)
  - `source_file`: Original filename
  - `source_format`: File format (pdf, html, docx, etc.)
- Standard metadata: title, course, q_type, difficulty, tags

## Frontend Usage

### Upload Page (pages/5_Upload.py)

#### Two Upload Modes:

1. **Structured (CSV/JSON)** - Traditional format
   - Pre-formatted question files
   - Strict schema validation
   - Direct import with no processing

2. **Multi-Format (PDF/HTML/Word/R/ZIP)** - New feature
   - Content extraction and parsing
   - Auto-detection of questions
   - Requires post-upload review

#### Upload Flow:
1. Select upload mode
2. Choose file
3. Preview file information
4. Click "Upload File"
5. View results (success count, question IDs, errors)

### API Client Methods

```python
# Multi-format upload
api_client.upload_multi_format(file=uploaded_file)

# Traditional upload (CSV/JSON)
api_client.upload_questions(file=uploaded_file)

# Single question upload
api_client.upload_questions(questions=question_dict)
```

## Dependencies

### Required Python Packages
```
PyPDF2>=3.0.0           # PDF reading
python-docx>=0.8.11     # Word document parsing
beautifulsoup4>=4.12.0  # HTML parsing
pytesseract>=0.3.10     # OCR for images
Pillow>=10.0.0          # Image processing
```

### Installation
```bash
pip install -r requirements.txt
```

### System Requirements
- **For OCR**: Install Tesseract-OCR
  - Windows: Download from https://github.com/UB-Mannheim/tesseract/wiki
  - macOS: `brew install tesseract`
  - Linux: `sudo apt-get install tesseract-ocr`

## Error Handling

### Graceful Degradation
All new libraries are optional with try/except blocks:
- If PyPDF2 not installed: Falls back to text extraction
- If pytesseract not available: Skips OCR
- If python-docx missing: Returns error for .docx files

### Common Errors
1. **"Library not installed"**: Install missing dependency
2. **"Auto-detection failed"**: Manually edit question after upload
3. **"File format not recognized"**: Use Structured mode or convert file
4. **"ZIP file too large"**: Extract and upload files individually

## Best Practices

### For PDF Upload:
- Ensure text is selectable (not scanned images)
- For scanned PDFs, install pytesseract for OCR
- Mathematical content will be converted to LaTeX

### For HTML Upload:
- Clean HTML works best (avoid heavily styled pages)
- Remove navigation/header/footer before uploading
- Preview content before finalizing

### For Word Documents:
- Use .docx format (not .doc)
- Keep formatting simple
- Tables are extracted as plain text

### For ZIP Archives:
- Keep archive size reasonable (<100MB)
- Mix of file types is supported
- Invalid files are skipped with errors reported

## Question Bank Integration

After upload:
1. Navigate to "Browse Questions" (pages/6_Question_Bank.py)
2. Search, filter, and review uploaded questions
3. Add questions to cart for exam assembly
4. Edit questions if auto-detection needs refinement

## AI Recommendations

The system also includes AI-powered question recommendations:
- Analyzes user's course preferences
- Considers question type usage
- Matches difficulty level
- Provides human-readable explanations

Access via:
```python
api_client.get_recommendations(limit=10)
```

## Future Enhancements

Planned features:
- [ ] Version history for questions
- [ ] Question variants (create similar questions)
- [ ] Similarity search (find similar questions)
- [ ] Version diffs (compare question revisions)
- [ ] Auto-build assemblies (constraint-based exam creation)

## Testing

Test files included:
- `tests/test_upload_questions.py` - Upload flow tests
- `tests/test_pdf_to_latex.py` - PDF conversion tests
- Sample files in `tests/fixtures/` for each format

## Troubleshooting

### Import Errors
```bash
# Check installed packages
pip list | grep -E "PyPDF2|beautifulsoup4|python-docx|pytesseract|Pillow"

# Reinstall if needed
pip install --upgrade PyPDF2 beautifulsoup4 python-docx pytesseract Pillow
```

### OCR Not Working
```bash
# Check tesseract installation
tesseract --version

# Install if missing (Windows example)
# Download installer from: https://github.com/UB-Mannheim/tesseract/wiki
```

### File Upload Fails
1. Check file size limit (default: 16MB for Flask)
2. Verify file extension is supported
3. Check backend logs for detailed error
4. Ensure authentication token is valid

## Support

For issues or questions:
1. Check backend logs: `python app.py` output
2. Review error messages in upload UI
3. Test with sample files first
4. Verify all dependencies installed

---

**Last Updated**: 2024
**Version**: 1.0.0
