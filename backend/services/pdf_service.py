"""
PDF processing service — converts PDF documents to images for OCR.
"""

from __future__ import annotations

import fitz  # PyMuPDF


def pdf_to_images(pdf_bytes: bytes, dpi: int = 200) -> list[tuple[bytes, str]]:
    """
    Convert each page of a PDF to a PNG image.

    Args:
        pdf_bytes: Raw PDF file bytes.
        dpi: Resolution for rasterization (default 200).

    Returns:
        List of (png_bytes, "image/png") tuples, one per page.
    """
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    images = []
    zoom = dpi / 72
    matrix = fitz.Matrix(zoom, zoom)

    for page in doc:
        pix = page.get_pixmap(matrix=matrix)
        images.append((pix.tobytes("png"), "image/png"))

    doc.close()
    return images
