"""
Multi-format File Extractors
Extracts content from HTML, Word, R, and other file formats
"""

import os
import re
import json
import logging
from typing import Tuple, Optional, Dict, Any
from pathlib import Path

logger = logging.getLogger(__name__)

# Try importing format-specific libraries
try:
    from bs4 import BeautifulSoup
    BS4_AVAILABLE = True
except ImportError:
    BS4_AVAILABLE = False
    logger.warning("BeautifulSoup not available - HTML extraction will be limited")

try:
    from docx import Document
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    logger.warning("python-docx not available - Word document extraction disabled")


def extract_html(file_path: str) -> Tuple[str, Optional[str]]:
    """
    Extract text content from HTML file
    
    Args:
        file_path: Path to HTML file
        
    Returns:
        Tuple of (extracted_text, error_message)
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        
        if BS4_AVAILABLE:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Get text
            text = soup.get_text()
            
            # Clean up whitespace
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = '\n'.join(chunk for chunk in chunks if chunk)
            
            return text, None
        else:
            # Fallback: basic regex-based extraction
            text = re.sub(r'<script[^>]*>.*?</script>', '', html_content, flags=re.DOTALL)
            text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL)
            text = re.sub(r'<[^>]+>', '', text)
            text = re.sub(r'\s+', ' ', text).strip()
            return text, None
    
    except Exception as e:
        logger.error(f"Error extracting HTML from {file_path}: {str(e)}")
        return "", f"Failed to extract HTML: {str(e)}"


def extract_word(file_path: str) -> Tuple[str, Optional[str]]:
    """
    Extract text content from Word document (.docx)
    
    Args:
        file_path: Path to Word document
        
    Returns:
        Tuple of (extracted_text, error_message)
    """
    if not DOCX_AVAILABLE:
        return "", "python-docx not installed. Install with: pip install python-docx"
    
    try:
        doc = Document(file_path)
        
        text_parts = []
        
        # Extract paragraphs
        for para in doc.paragraphs:
            if para.text.strip():
                text_parts.append(para.text)
        
        # Extract tables
        for table in doc.tables:
            for row in table.rows:
                row_text = ' | '.join(cell.text.strip() for cell in row.cells)
                if row_text.strip():
                    text_parts.append(row_text)
        
        text = '\n\n'.join(text_parts)
        return text, None
    
    except Exception as e:
        logger.error(f"Error extracting Word document from {file_path}: {str(e)}")
        return "", f"Failed to extract Word document: {str(e)}"


def extract_r_file(file_path: str) -> Tuple[str, Optional[str]]:
    """
    Extract text content from R script file
    
    Args:
        file_path: Path to R file
        
    Returns:
        Tuple of (extracted_text, error_message)
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            r_content = f.read()
        
        # Extract comments (questions/documentation)
        comments = []
        for line in r_content.split('\n'):
            line = line.strip()
            if line.startswith('#'):
                comment = line[1:].strip()
                if comment:
                    comments.append(comment)
        
        # Return both comments and full code
        if comments:
            text = "# Extracted Comments:\n" + '\n'.join(comments)
            text += "\n\n# Full Code:\n" + r_content
        else:
            text = r_content
        
        return text, None
    
    except Exception as e:
        logger.error(f"Error extracting R file from {file_path}: {str(e)}")
        return "", f"Failed to extract R file: {str(e)}"


def parse_question_from_text(text: str, file_format: str) -> Dict[str, Any]:
    """
    Parse question data from extracted text
    
    Args:
        text: Extracted text content
        file_format: Source file format (html, docx, r, etc.)
        
    Returns:
        Dictionary with question data
    """
    question = {
        "title": "",
        "course": "",
        "q_type": "Essay",
        "difficulty": 3,
        "stem_md": text[:500],  # First 500 chars as stem
        "explanation_md": "",
        "tags": file_format,
        "concepts": "",
        "time_limit_sec": 300
    }
    
    # Try to extract title from first line
    lines = [l.strip() for l in text.split('\n') if l.strip()]
    if lines:
        question["title"] = lines[0][:200]  # First line as title
    
    # Try to detect question type
    text_lower = text.lower()
    if any(keyword in text_lower for keyword in ['multiple choice', 'select one', 'choose', 'options:']):
        question["q_type"] = "MCQ"
    elif any(keyword in text_lower for keyword in ['fill in', 'blank', 'complete']):
        question["q_type"] = "FITB"
    
    # Try to extract course/subject
    course_patterns = [
        r'(?:course|subject|topic):\s*([^\n]+)',
        r'(?:for|from)\s+([\w\s]+)\s+(?:course|class)',
    ]
    for pattern in course_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            question["course"] = match.group(1).strip()[:100]
            break
    
    return question


def extract_any_file(file_path: str) -> Tuple[str, Optional[str]]:
    """
    Extract text from any supported file format
    
    Args:
        file_path: Path to file
        
    Returns:
        Tuple of (extracted_text, error_message)
    """
    ext = Path(file_path).suffix.lower()
    
    extractors = {
        '.html': extract_html,
        '.htm': extract_html,
        '.docx': extract_word,
        '.r': extract_r_file,
        '.csv': lambda p: (open(p, 'r', encoding='utf-8').read(), None),
        '.json': lambda p: (open(p, 'r', encoding='utf-8').read(), None),
        '.txt': lambda p: (open(p, 'r', encoding='utf-8').read(), None),
        '.md': lambda p: (open(p, 'r', encoding='utf-8').read(), None),
    }
    
    if ext in extractors:
        return extractors[ext](file_path)
    else:
        # Try as plain text
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read(), None
        except:
            return "", f"Unsupported file format: {ext}"
