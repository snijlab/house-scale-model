#!/usr/bin/env python3
"""Render PDF pages to PNG (brochures, measurement reports), on any platform.

  python3 pdfrender.py in.pdf outdir [--scale 2] [--pages 1,2,6]      # pages are 1-based; default all

Writes outdir/p<N>.png. Scale 2 is enough for photos; plans that are raster images inside the PDF want scale 6 or
more before you measure on them. Needs PyMuPDF (pip install pymupdf). On macOS without it, use pdfrender.swift:
  swiftc -O pdfrender.swift -o pdfrender && ./pdfrender in.pdf outdir 2 0,1,5      (pages 0-based there)
"""
import argparse, os, sys

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf"); ap.add_argument("outdir")
    ap.add_argument("--scale", type=float, default=2.0)
    ap.add_argument("--pages", default="", help="1-based page numbers, comma separated (default: all)")
    a = ap.parse_args()
    try:
        import fitz   # PyMuPDF
    except ImportError:
        sys.exit("PyMuPDF is not installed: pip install pymupdf (or on macOS use pdfrender.swift)")
    doc = fitz.open(a.pdf)
    os.makedirs(a.outdir, exist_ok=True)
    pages = [int(p) for p in a.pages.split(",") if p] or range(1, doc.page_count + 1)
    print("pages:", doc.page_count)
    for n in pages:
        pix = doc[n - 1].get_pixmap(matrix=fitz.Matrix(a.scale, a.scale), alpha=False)
        out = os.path.join(a.outdir, f"p{n}.png")
        pix.save(out)
        print(out, pix.width, "x", pix.height)

if __name__ == "__main__":
    main()
