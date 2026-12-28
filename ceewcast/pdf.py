from __future__ import annotations

import pypdfium2 as pdfium


def page_texts(path):
    """Text of each page, in order. Index 0 is PDF page 1."""
    doc = pdfium.PdfDocument(str(path))
    try:
        return [doc[i].get_textpage().get_text_bounded().replace("\r", "") for i in range(len(doc))]
    finally:
        doc.close()
