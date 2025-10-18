"""
PDF to LaTeX Conversion Module
Extracts text and images from PDFs and converts to LaTeX format
"""

import os
import io
import re
import logging
from typing import Tuple, Optional
from pathlib import Path

logger = logging.getLogger(__name__)

# Try importing PDF processing libraries
try:
    from PyPDF2 import PdfReader
    PYPDF2_AVAILABLE = True
except ImportError:
    PYPDF2_AVAILABLE = False
    logger.warning("PyPDF2 not available - PDF text extraction will be limited")

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    logger.warning("PIL not available - image extraction will be limited")

try:
    import pytesseract
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False
    logger.warning("pytesseract not available - OCR will be disabled")


def extract_text_from_pdf(pdf_path: str) -> Tuple[str, Optional[str]]:
    """
    Extract text from PDF file
    
    Args:
        pdf_path: Path to PDF file
        
    Returns:
        Tuple of (extracted_text, error_message)
    """
    if not PYPDF2_AVAILABLE:
        return "", "PyPDF2 not installed. Install with: pip install PyPDF2"
    
    try:
        reader = PdfReader(pdf_path)
        text_parts = []
        
        for page_num, page in enumerate(reader.pages):
            try:
                text = page.extract_text()
                if text and text.strip():
                    text_parts.append(f"% Page {page_num + 1}\n{text}")
            except Exception as e:
                logger.warning(f"Error extracting text from page {page_num + 1}: {str(e)}")
        
        if text_parts:
            return "\n\n".join(text_parts), None
        else:
            return "", "No text could be extracted from PDF"
    
    except Exception as e:
        logger.error(f"Error reading PDF {pdf_path}: {str(e)}")
        return "", f"Failed to read PDF: {str(e)}"


def convert_text_to_latex(text: str) -> str:
    """
    Convert plain text to LaTeX format with basic formatting
    
    Args:
        text: Plain text content
        
    Returns:
        LaTeX formatted text
    """
    if not text or not text.strip():
        return ""
    
    latex_parts = []
    latex_parts.append("\\documentclass{article}")
    latex_parts.append("\\usepackage[utf8]{inputenc}")
    latex_parts.append("\\usepackage{amsmath}")
    latex_parts.append("\\usepackage{amssymb}")
    latex_parts.append("\\usepackage{graphicx}")
    latex_parts.append("")
    latex_parts.append("\\begin{document}")
    latex_parts.append("")
    
    # Process text line by line
    lines = text.split('\n')
    in_equation = False
    
    for line in lines:
        line = line.strip()
        
        if not line:
            latex_parts.append("")
            continue
        
        # Detect math expressions (simple heuristic)
        if re.search(r'[∫∑∏√±≤≥≠∞]|[=<>]\s*\d|[a-z]\s*[²³]|\b(sin|cos|tan|log|ln)\b', line):
            # Likely contains math
            line = convert_math_to_latex(line)
        
        # Escape special LaTeX characters
        line = escape_latex(line)
        
        # Detect headings (ALL CAPS or ending with :)
        if line.isupper() and len(line) > 10:
            latex_parts.append(f"\\section{{{line.title()}}}")
        elif line.endswith(':') and len(line) < 80:
            latex_parts.append(f"\\subsection{{{line[:-1]}}}")
        else:
            latex_parts.append(line)
    
    latex_parts.append("")
    latex_parts.append("\\end{document}")
    
    return "\n".join(latex_parts)


def convert_math_to_latex(text: str) -> str:
    """
    Convert mathematical expressions to LaTeX format
    
    Args:
        text: Text containing math expressions
        
    Returns:
        Text with math in LaTeX format
    """
    # Replace common math symbols
    replacements = {
        '×': r'\times',
        '÷': r'\div',
        '≤': r'\leq',
        '≥': r'\geq',
        '≠': r'\neq',
        '±': r'\pm',
        '∞': r'\infty',
        '√': r'\sqrt',
        '∑': r'\sum',
        '∫': r'\int',
        '∏': r'\prod',
        'α': r'\alpha',
        'β': r'\beta',
        'γ': r'\gamma',
        'δ': r'\delta',
        'θ': r'\theta',
        'λ': r'\lambda',
        'μ': r'\mu',
        'π': r'\pi',
        'σ': r'\sigma',
        'τ': r'\tau',
        'φ': r'\phi',
        'ω': r'\omega',
    }
    
    for symbol, latex in replacements.items():
        text = text.replace(symbol, f'${latex}$')
    
    # Detect fractions like "1/2" -> \frac{1}{2}
    text = re.sub(r'(\d+)/(\d+)', r'$\\frac{\1}{\2}$', text)
    
    # Detect exponents like "x^2" -> x^{2}
    text = re.sub(r'([a-zA-Z])²', r'$\1^{2}$', text)
    text = re.sub(r'([a-zA-Z])³', r'$\1^{3}$', text)
    text = re.sub(r'([a-zA-Z])\^(\d+)', r'$\1^{\2}$', text)
    
    return text


def escape_latex(text: str) -> str:
    """
    Escape special LaTeX characters
    
    Args:
        text: Plain text
        
    Returns:
        Escaped text safe for LaTeX
    """
    # Characters that need escaping in LaTeX
    special_chars = {
        '&': r'\&',
        '%': r'\%',
        '$': r'\$',
        '#': r'\#',
        '_': r'\_',
        '{': r'\{',
        '}': r'\}',
        '~': r'\textasciitilde{}',
        '^': r'\textasciicircum{}',
        '\\': r'\textbackslash{}',
    }
    
    # Don't escape if already in math mode
    if text.startswith('$') and text.endswith('$'):
        return text
    
    for char, escaped in special_chars.items():
        text = text.replace(char, escaped)
    
    return text


def pdf_to_latex(pdf_path: str, output_path: Optional[str] = None) -> Tuple[str, Optional[str]]:
    """
    Convert PDF to LaTeX format
    
    Args:
        pdf_path: Path to input PDF file
        output_path: Optional path to save .tex file
        
    Returns:
        Tuple of (latex_content, error_message)
    """
    logger.info(f"Converting PDF to LaTeX: {pdf_path}")
    
    # Extract text from PDF
    text, error = extract_text_from_pdf(pdf_path)
    
    if error:
        return "", error
    
    if not text or not text.strip():
        return "", "No text could be extracted from PDF. The PDF may contain only images."
    
    # Convert to LaTeX
    latex_content = convert_text_to_latex(text)
    
    # Save to file if output path provided
    if output_path:
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(latex_content)
            logger.info(f"Saved LaTeX to: {output_path}")
        except Exception as e:
            logger.error(f"Failed to save LaTeX file: {str(e)}")
    
    return latex_content, None


def extract_images_from_pdf(pdf_path: str, output_dir: str) -> Tuple[list, Optional[str]]:
    """
    Extract images from PDF
    
    Args:
        pdf_path: Path to PDF file
        output_dir: Directory to save extracted images
        
    Returns:
        Tuple of (list of image paths, error_message)
    """
    if not PYPDF2_AVAILABLE or not PIL_AVAILABLE:
        return [], "Required libraries not installed. Install with: pip install PyPDF2 Pillow"
    
    try:
        reader = PdfReader(pdf_path)
        image_paths = []
        
        os.makedirs(output_dir, exist_ok=True)
        
        for page_num, page in enumerate(reader.pages):
            if '/XObject' in page['/Resources']:
                x_object = page['/Resources']['/XObject'].get_object()
                
                for obj_name in x_object:
                    obj = x_object[obj_name]
                    
                    if obj['/Subtype'] == '/Image':
                        try:
                            size = (obj['/Width'], obj['/Height'])
                            data = obj.get_data()
                            
                            if obj['/ColorSpace'] == '/DeviceRGB':
                                mode = "RGB"
                            else:
                                mode = "P"
                            
                            image = Image.frombytes(mode, size, data)
                            
                            image_filename = f"page{page_num + 1}_{obj_name[1:]}.png"
                            image_path = os.path.join(output_dir, image_filename)
                            image.save(image_path)
                            image_paths.append(image_path)
                            
                            logger.info(f"Extracted image: {image_filename}")
                        except Exception as e:
                            logger.warning(f"Failed to extract image from page {page_num + 1}: {str(e)}")
        
        return image_paths, None
    
    except Exception as e:
        logger.error(f"Error extracting images from PDF: {str(e)}")
        return [], f"Failed to extract images: {str(e)}"


def ocr_image_to_text(image_path: str) -> Tuple[str, Optional[str]]:
    """
    Extract text from image using OCR
    
    Args:
        image_path: Path to image file
        
    Returns:
        Tuple of (extracted_text, error_message)
    """
    if not TESSERACT_AVAILABLE or not PIL_AVAILABLE:
        return "", "OCR not available. Install with: pip install pytesseract pillow"
    
    try:
        image = Image.open(image_path)
        text = pytesseract.image_to_string(image)
        return text, None
    except Exception as e:
        logger.error(f"OCR failed for {image_path}: {str(e)}")
        return "", f"OCR failed: {str(e)}"
