# NASA-class-9-public

## Gravitation Questions Webpage

- Input PDF: `Gravitation.pdf`
- Generated HTML: `web/gravitation.html`

How to regenerate the webpage:

```bash
# Option 1: Use system Python (installs dependency for current user)
python3 -m pip install --user --break-system-packages PyMuPDF
python3 /workspace/scripts/extract_questions.py

# Output will be at:
# /workspace/web/gravitation.html
```

Open `web/gravitation.html` in a browser to view, search, and copy questions. A JSON export is also available from the page header.