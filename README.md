# NASA-class-9-public

## Gravitation Worksheet Webpage

Files added:
- `index.html`
- `styles.css`
- `script.js`

Place your `Gravitation.pdf` in the same folder (next to `index.html`). Then serve the folder with any static server.

Quick preview locally:

```bash
python3 -m http.server 8000 --directory /workspace
# open http://localhost:8000/
```

Features:
- Embedded PDF viewer
- Student response form with autosave (localStorage)
- Download response as TXT and print/save to PDF
- Optional image attachments with thumbnails
- Mobile-friendly, dark theme