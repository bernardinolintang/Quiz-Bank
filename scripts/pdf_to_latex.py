"""Convert PDF to a best-effort LaTeX string.

This is intentionally conservative: it extracts text using pdfplumber and
applies OCR to images only if pytesseract is available. It returns a string
that is LaTeX friendly (escaped). Errors are logged and the function returns
an empty string on failure.
"""
import logging
from typing import Optional

log = logging.getLogger(__name__)


def _escape_latex(s: str) -> str:
    # minimal escaping for common LaTeX special chars
    replacements = {
        '\\': r'\\textbackslash{}',
        '&': r'\&',
        '%': r'\%',
        '$': r'\$',
        '#': r'\#',
        '_': r'\_',
        '{': r'\{',
        '}': r'\}',
        '~': r'\\textasciitilde{}',
        '^': r'\\^{}',
        '\n': r'\\\\\n',
    }
    out = s
    for k, v in replacements.items():
        out = out.replace(k, v)
    return out


def convert_pdf_to_latex(pdf_path: str) -> str:
    try:
        import pdfplumber
    except Exception as e:
        log.warning('pdfplumber not available: %s', e)
        return ''

    text_parts = []
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                txt = page.extract_text() or ''
                if txt.strip():
                    text_parts.append(txt.strip())

                # attempt OCR on images if pytesseract available
                try:
                    import pytesseract
                    from PIL import Image
                    for im in page.images or []:
                        # pdfplumber gives bbox info; try to crop image region
                        try:
                            x0, top, x1, bottom = im.get('x0'), im.get('top'), im.get('x1'), im.get('bottom')
                            # guard: page.to_image() may be heavy — skip if unavailable
                            pil = page.to_image(resolution=150).original
                            crop = pil.crop((x0, top, x1, bottom))
                            ocr = pytesseract.image_to_string(crop)
                            if ocr.strip():
                                text_parts.append(ocr.strip())
                        except Exception:
                            # best-effort only
                            continue
                except Exception:
                    # pytesseract not present or image processing failed; ignore
                    pass
    except Exception as e:
        log.exception('error reading pdf %s: %s', pdf_path, e)
        return ''

    if not text_parts:
        return ''

    combined = '\n\n'.join(text_parts)
    return _escape_latex(combined)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('pdf')
    args = parser.parse_args()
    print(convert_pdf_to_latex(args.pdf))
