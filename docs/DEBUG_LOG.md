# Debug log

## Large PDF extraction stalls

PyMuPDF's `page.find_tables()` can invoke expensive table-detection machinery
on large annual-report PDFs. PDF extraction now flags likely tables using
already-extracted page text instead: lines with columns separated by repeated
spaces, tabs, or pipes, or lines containing multiple numeric values. This
avoids table-detection model work and prioritizes extraction speed over perfect
table recall; pages with less obvious layouts may not be marked as containing
tables.

## Large PDF text extraction stalls

Large annual reports were still stalling because the document-wide
pdfplumber fallback runs pdfminer on every page, even when PyMuPDF successfully
returns no text. PyMuPDF is now the primary extractor, and empty text does not
trigger a fallback. pdfplumber is limited to a PyMuPDF document-open failure or
an individual PyMuPDF page failure; page failures are logged and isolated so
the remaining pages continue. The quality report records `pages_successful`
and `pages_failed` so incomplete extraction is visible.
