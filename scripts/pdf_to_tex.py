import os
import sys
from pathlib import Path
from typing import Optional
from pypdf import PdfReader
from pdf2image import convert_from_path
import pytesseract
from PIL import Image
from pylatexenc.latexencode import unicode_to_latex


def extract_text_pdf(path: Path) -> str:
    # try to extract selectable text with pypdf
    reader = PdfReader(str(path))
    pages_text = []
    for p in reader.pages:
        try:
            t = p.extract_text() or ""
        except Exception:
            t = ""
        pages_text.append(t)
    return "\n\n".join(pages_text).strip()


def ocr_pdf_to_pages(path: Path, dpi: int = 300, poppler_path: Optional[str] = None):
    # returns list of (page_image, ocr_text)
    imgs = convert_from_path(str(path), dpi=dpi, poppler_path=poppler_path)
    results = []
    for img in imgs:
        txt = pytesseract.image_to_string(img, lang='eng')
        results.append((img, txt.strip()))
    return results


def make_tex_from_text(title: str, pages_text: str) -> str:
    # simple LaTeX wrapper; escape text
    body_lines = []
    body_lines.append(r"\documentclass{article}")
    body_lines.append(r"\usepackage{graphicx}")
    body_lines.append(r"\usepackage[utf8]{inputenc}")
    body_lines.append(r"\begin{document}")
    body_lines.append(f"\\section*{{{unicode_to_latex(title)}}}")
    for p in pages_text.split("\n\n"):
        p = p.strip()
        if not p:
            continue
        # escape unicode to latex and preserve paragraphs
        body_lines.append(unicode_to_latex(p))
        body_lines.append("\n")
    body_lines.append(r"\end{document}")
    return "\n".join(body_lines)


def make_tex_with_images(title: str, ocr_pages, out_dir: Path) -> str:
    out_dir.mkdir(parents=True, exist_ok=True)
    body_lines = []
    body_lines.append(r"\documentclass{article}")
    body_lines.append(r"\usepackage{graphicx}")
    body_lines.append(r"\usepackage[utf8]{inputenc}")
    body_lines.append(r"\begin{document}")
    body_lines.append(f"\\section*{{{unicode_to_latex(title)}}}")
    for i, (img, ocr_text) in enumerate(ocr_pages, start=1):
        img_name = f"page_{i}.png"
        img_path = out_dir / img_name
        img.save(img_path, format="PNG")
        body_lines.append(r"\begin{figure}[ht]")
        body_lines.append(r"\centering")
        body_lines.append(rf"\includegraphics[width=\linewidth]{{{img_name}}}")
        body_lines.append(r"\end{figure}")
        if ocr_text:
            body_lines.append("% OCR text (machine-extracted) — check and edit")
            body_lines.append(unicode_to_latex(ocr_text))
            body_lines.append("\n")
    body_lines.append(r"\end{document}")
    return "\n".join(body_lines)


def convert_pdf_to_tex(input_pdf: str, out_tex: Optional[str] = None,
                       image_dir: Optional[str] = None,
                       poppler_path: Optional[str] = None):
    inp = Path(input_pdf)
    if not inp.exists():
        raise FileNotFoundError(str(inp))
    title = inp.stem
    out_tex = Path(out_tex) if out_tex else inp.with_suffix(".tex")
    # attempt selectable text extraction
    text = extract_text_pdf(inp)
    if len(text) > 200:   # heuristic: textful PDF
        tex = make_tex_from_text(title, text)
        out_tex.write_text(tex, encoding="utf8")
        return {"mode": "text", "out": str(out_tex)}
    # fallback to OCR
    ocr_pages = ocr_pdf_to_pages(inp, poppler_path=poppler_path)
    img_dir = Path(image_dir or (out_tex.parent / (out_tex.stem + "_assets")))
    tex = make_tex_with_images(title, ocr_pages, img_dir)
    out_tex.write_text(tex, encoding="utf8")
    return {"mode": "ocr", "out": str(out_tex), "assets": str(img_dir)}


def main():
    if len(sys.argv) < 2:
        print("Usage: pdf_to_tex.py input.pdf [--out out.tex] [--assets-dir assets] [--poppler POPPLER_PATH]")
        sys.exit(2)
    inp = sys.argv[1]
    out = None
    assets = None
    poppler = None
    args = sys.argv[2:]
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("--out", "-o"):
            i += 1
            out = args[i]
        elif a == "--assets-dir":
            i += 1
            assets = args[i]
        elif a == "--poppler":
            i += 1
            poppler = args[i]
        i += 1
    res = convert_pdf_to_tex(inp, out_tex=out, image_dir=assets, poppler_path=poppler)
    print(res)


if __name__ == "__main__":
    main()