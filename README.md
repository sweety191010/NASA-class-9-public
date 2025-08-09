# Gravitation Questions Webpage

This repository contains a beautiful static webpage and a simple extractor script to list all questions from `Gravitation.pdf`.

## Quick start

1. Place your PDF at `/workspace/Gravitation.pdf` (or provide an absolute path when running the script).
2. Generate `public/questions.json`:

```bash
bash /workspace/generate.sh /absolute/path/to/Gravitation.pdf
```

3. Open `/workspace/public/index.html` in your browser (or serve the `public/` folder).

## Details

- Web assets: `public/index.html`, `public/styles.css`, `public/app.js`
- Output JSON: `public/questions.json`
- Extractor: `scripts/extract_questions_from_pdf.py` (uses PyMuPDF)
- Dependencies: `requirements.txt`

### Extractor heuristics
- Detects starts like `Q1.`, `Q. 2`, `1)`, `(1)`, `1.`
- Merges subsequent lines and subparts like `(a)`, `(b)` until next question start
- Falls back to lines ending with `?` when numbering is absent

If extraction misses some cases, adjust regexes in `scripts/extract_questions_from_pdf.py`.

---

If `Gravitation.pdf` is not yet in the repo, add it and re-run the generator.