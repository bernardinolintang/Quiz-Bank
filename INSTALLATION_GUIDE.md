# Installation Guide - New Dependencies

## Overview
This guide helps you install the new dependencies required for multi-format question upload.

## Required Dependencies

### Core Dependencies (Already Installed)
```bash
flask
flask_sqlalchemy
psycopg2-binary
pdfplumber
rapidfuzz
python-docx==1.1.2
PyJWT
passlib[bcrypt]>=1.7.4
bcrypt>=4.0.0
lxml
flask-cors
pytest>=7.0.0
```

### New Dependencies (To Install)
```bash
PyPDF2>=3.0.0           # PDF reading and text extraction
beautifulsoup4>=4.12.0  # HTML parsing
pytesseract>=0.3.10     # OCR for image-based PDFs (optional)
Pillow>=10.0.0          # Image processing
```

## Installation Steps

### Option 1: Install All Dependencies (Recommended)
```bash
# Navigate to backend directory
cd c:\Users\linta\backend

# Install all dependencies from requirements.txt
pip install -r requirements.txt
```

### Option 2: Install Only New Dependencies
```bash
# Install new dependencies individually
pip install PyPDF2>=3.0.0
pip install beautifulsoup4>=4.12.0
pip install pytesseract>=0.3.10
pip install Pillow>=10.0.0
```

## Optional: Install Tesseract OCR

### What is Tesseract?
Tesseract is an OCR (Optical Character Recognition) engine that extracts text from images and scanned PDFs.

### When Do You Need It?
- **Required if**: You need to process scanned PDFs or image-only PDFs
- **Not required if**: You only process text-based PDFs, Word, HTML, etc.

### Installation Instructions

#### Windows:
1. **Download Installer**:
   - Visit: https://github.com/UB-Mannheim/tesseract/wiki
   - Download: `tesseract-ocr-w64-setup-v5.x.x.exe` (or latest version)

2. **Install**:
   - Run the installer
   - Use default installation path: `C:\Program Files\Tesseract-OCR`
   - Check "Add to PATH" during installation

3. **Verify Installation**:
   ```powershell
   tesseract --version
   ```
   Should output: `tesseract v5.x.x`

4. **Configure Python**:
   ```python
   # If not in PATH, set manually in pdf_to_latex.py:
   pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
   ```

#### macOS:
```bash
# Install via Homebrew
brew install tesseract

# Verify
tesseract --version
```

#### Linux (Ubuntu/Debian):
```bash
# Install via apt
sudo apt-get update
sudo apt-get install tesseract-ocr

# Verify
tesseract --version
```

## Verification

### Check Installed Packages
```bash
# List all installed packages
pip list

# Check specific packages
pip list | grep -E "PyPDF2|beautifulsoup4|pytesseract|Pillow"
```

Expected output:
```
beautifulsoup4      4.12.3
Pillow              10.4.0
PyPDF2              3.0.1
pytesseract         0.3.13
```

### Test Imports
Create a test file `test_imports.py`:
```python
# Test all new imports
try:
    from PyPDF2 import PdfReader
    print("✅ PyPDF2 installed")
except ImportError:
    print("❌ PyPDF2 missing")

try:
    from bs4 import BeautifulSoup
    print("✅ BeautifulSoup4 installed")
except ImportError:
    print("❌ BeautifulSoup4 missing")

try:
    import pytesseract
    print("✅ pytesseract installed")
except ImportError:
    print("❌ pytesseract missing")

try:
    from PIL import Image
    print("✅ Pillow installed")
except ImportError:
    print("❌ Pillow missing")

# Test Tesseract (if installed)
try:
    import pytesseract
    version = pytesseract.get_tesseract_version()
    print(f"✅ Tesseract OCR version: {version}")
except Exception as e:
    print(f"⚠️ Tesseract OCR not available: {e}")
```

Run the test:
```bash
python test_imports.py
```

## Troubleshooting

### PyPDF2 ImportError
```bash
# Uninstall old version (if exists)
pip uninstall PyPDF2

# Install latest version
pip install PyPDF2>=3.0.0
```

### BeautifulSoup4 ImportError
```bash
# Check if bs4 is installed
pip show beautifulsoup4

# Reinstall if needed
pip install --upgrade beautifulsoup4
```

### Pytesseract ImportError
```bash
# Install pytesseract
pip install pytesseract

# Install Tesseract OCR (see above)
```

### Pillow ImportError
```bash
# Check if PIL/Pillow is installed
pip show Pillow

# Reinstall if needed
pip install --upgrade Pillow
```

### Tesseract Not Found Error
```python
# Error: pytesseract.pytesseract.TesseractNotFoundError

# Solution: Set tesseract path manually
import pytesseract
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
```

## Dependency Conflicts

### Python Version
- **Required**: Python 3.8+
- **Recommended**: Python 3.12+ (your current version)

### Virtual Environment (Recommended)
```bash
# Create virtual environment
python -m venv venv

# Activate (Windows)
.\venv\Scripts\activate

# Activate (macOS/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Upgrade pip
```bash
# Upgrade pip to latest
python -m pip install --upgrade pip
```

## Testing After Installation

### Test Multi-Format Upload

1. **Start Backend**:
   ```bash
   python app.py
   ```

2. **Start Frontend**:
   ```bash
   cd frontend
   streamlit run Home.py
   ```

3. **Test Upload**:
   - Login to application
   - Navigate to "Upload Questions"
   - Select "Multi-Format" mode
   - Upload a PDF file
   - Verify questions are created

### Test PDF to LaTeX
```python
# Test PDF conversion
from backend.pdf_to_latex import pdf_to_latex

latex_content, error = pdf_to_latex("sample.pdf", "output.tex")

if error:
    print(f"Error: {error}")
else:
    print(f"Success! LaTeX content: {latex_content[:100]}...")
```

### Test File Extractors
```python
# Test HTML extraction
from backend.file_extractors import extract_html

text, error = extract_html("sample.html")

if error:
    print(f"Error: {error}")
else:
    print(f"Success! Extracted text: {text[:100]}...")
```

## Performance Considerations

### Large Files
- PDF processing can be slow for large files (>100 pages)
- Consider setting timeout limits
- Use pagination for large question lists

### OCR Performance
- OCR is CPU-intensive (can take several seconds per page)
- Consider running OCR in background tasks
- Cache OCR results

### Memory Usage
- Pillow loads entire images in memory
- ZIP extraction can use significant memory
- Monitor memory usage for large uploads

## Optional Optimizations

### Install Additional Libraries
```bash
# For better PDF processing
pip install pdfplumber

# For faster text processing
pip install lxml

# For better similarity search
pip install rapidfuzz
```

### Configure Flask Limits
```python
# app.py
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
```

## Next Steps

After installation:
1. ✅ Verify all imports work
2. ✅ Test with sample files
3. ✅ Check backend logs for errors
4. ✅ Test upload flow end-to-end
5. ✅ Review uploaded questions in Question Bank

## Support

If you encounter issues:
1. Check Python version: `python --version`
2. Check pip version: `pip --version`
3. Check installed packages: `pip list`
4. Review error logs in backend terminal
5. Test imports individually

---

**Installation Status**: Ready to install new dependencies
**Estimated Time**: 5-10 minutes
**Disk Space Required**: ~50MB
