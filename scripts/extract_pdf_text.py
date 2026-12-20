"""Path B, step 4: render a slide-deck PDF to page images and extract its text.

    python extract_pdf_text.py <deck.pdf> <out_dir> [--zoom 2.0] [--force]

Writes, under ``<out_dir>`` (the lecture's working directory):

    pdf_text.json         [{"page": N, "text": "...", "image_filename": "page_NN.jpg"}, ...]
    slides/page_NN.jpg    one render per page (zoom 2.0 = ~144 dpi, the scale Stage B uses)

That is exactly the input ``build_slides_from_pdf.py`` reads. The deck is only read.
An existing ``pdf_text.json`` is never overwritten without ``--force``. Text comes
from the PDF itself (PyMuPDF), not from OCR: pages that are pure images have an
empty ``text`` and are reported, so a human knows OCR/VLM is all they will get.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from _common import atomic_write_json  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description="PDF deck -> pdf_text.json + slides/page_NN.jpg")
    ap.add_argument("pdf")
    ap.add_argument("out_dir")
    ap.add_argument("--zoom", type=float, default=2.0, help="render scale (default 2.0)")
    ap.add_argument("--force", action="store_true", help="overwrite an existing pdf_text.json")
    args = ap.parse_args()

    if not os.path.isfile(args.pdf):
        print(f"ERROR: not a file: {args.pdf}", file=sys.stderr)
        return 2
    out_dir = os.path.abspath(args.out_dir)
    json_path = os.path.join(out_dir, "pdf_text.json")
    if os.path.exists(json_path) and not args.force:
        print(f"ERROR: {json_path} exists; pass --force to rebuild it.", file=sys.stderr)
        return 2

    import fitz  # PyMuPDF
    slides_dir = os.path.join(out_dir, "slides")
    os.makedirs(slides_dir, exist_ok=True)
    doc = fitz.open(args.pdf)
    pages, empty = [], []
    for i, page in enumerate(doc, start=1):
        name = f"page_{i:02d}.jpg"
        page.get_pixmap(matrix=fitz.Matrix(args.zoom, args.zoom)).save(os.path.join(slides_dir, name))
        text = page.get_text().strip()
        if not text:
            empty.append(i)
        pages.append({"page": i, "text": text, "image_filename": name})
    atomic_write_json(json_path, pages)
    print(f"extract_pdf_text: {len(pages)} pages -> {json_path}")
    if empty:
        print(f"  {len(empty)} page(s) without extractable text (image-only): "
              f"{', '.join(map(str, empty[:20]))}{' …' if len(empty) > 20 else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
