import re
import sys
import os
from html import escape

try:
    import fitz  # PyMuPDF
except ImportError as e:
    print("PyMuPDF is not installed. Please install it with: pip install PyMuPDF", file=sys.stderr)
    sys.exit(1)


def extract_text_from_pdf(pdf_path: str) -> str:
    doc = fitz.open(pdf_path)
    page_texts = []
    for page in doc:
        text = page.get_text("text")
        page_texts.append(text)
    doc.close()
    full_text = "\n".join(page_texts)
    return full_text


def normalize_text_for_questions(text: str) -> str:
    # Join hyphenated line breaks and normalize whitespace
    text = text.replace("\r", "")
    text = re.sub(r"-\n", "", text)
    # Collapse multiple blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Preserve paragraph breaks while flattening single newlines
    text = text.replace("\n\n", "\u2029")  # paragraph separator placeholder
    text = text.replace("\n", " ")
    text = re.sub(r"\s+", " ", text)
    text = text.replace("\u2029", "\n\n")
    return text.strip()


def clean_candidate(text: str) -> str:
    text = text.strip()
    # Remove leading numbering like: Q1., Q. 2, 1), (1), 1., etc.
    text = re.sub(r"^(Q\.?\s*\d+\s*[:.)-]\s*)", "", text, flags=re.IGNORECASE)
    text = re.sub(r"^\(?\s*\d+\s*\)?\s*[:.)-]?\s*", "", text)
    # Normalize spaces
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def extract_questions(text: str) -> list[str]:
    normalized = normalize_text_for_questions(text)

    questions: list[str] = []
    seen: set[str] = set()

    # Heuristic 1: Any substring ending with a question mark
    for match in re.finditer(r"(.{8,}?\?)", normalized):
        candidate = match.group(1)
        candidate = clean_candidate(candidate)
        if 12 <= len(candidate) <= 500:
            key = candidate.lower()
            if key not in seen:
                seen.add(key)
                questions.append(candidate)

    # Heuristic 2: Scan original text line-wise for lines containing '?' (in case markup broke sentence boundaries)
    for line in text.splitlines():
        if "?" in line:
            candidate = clean_candidate(line)
            if 8 <= len(candidate) <= 500:
                key = candidate.lower()
                if key not in seen:
                    seen.add(key)
                    questions.append(candidate)

    return questions


def build_html(title: str, questions: list[str]) -> str:
    css = """
    :root {
      --bg: #0b1020;
      --card: #111834;
      --muted: #a9b4d0;
      --text: #eaf0ff;
      --accent: #7aa2f7;
      --accent-2: #9ece6a;
      --border: #22305a;
      --shadow: rgba(0,0,0,0.35);
    }
    * { box-sizing: border-box; }
    html, body { height: 100%; }
    body {
      margin: 0; padding: 0; font-family: ui-sans-serif, system-ui, Segoe UI, Roboto, Helvetica, Arial, "Apple Color Emoji", "Segoe UI Emoji";
      background: radial-gradient(1200px 800px at 10% -10%, #1a2454 0%, transparent 60%),
                  radial-gradient(1000px 700px at 90% 10%, #1b3b6f 0%, transparent 55%),
                  var(--bg);
      color: var(--text);
      -webkit-font-smoothing: antialiased;
      -moz-osx-font-smoothing: grayscale;
    }
    .container { max-width: 1100px; margin: 0 auto; padding: 40px 20px 60px; }
    header { position: sticky; top: 0; backdrop-filter: blur(8px); background: rgba(11,16,32,0.6); border-bottom: 1px solid var(--border); z-index: 10; }
    .header-inner { max-width: 1100px; margin: 0 auto; padding: 16px 20px; display: flex; gap: 16px; align-items: center; }
    h1 { font-size: 24px; margin: 0; letter-spacing: 0.2px; }
    .badge { display: inline-block; background: linear-gradient(135deg, var(--accent), var(--accent-2)); color: #0a1020; font-weight: 700; padding: 6px 10px; border-radius: 10px; font-size: 12px; }
    .tools { margin-left: auto; display: flex; gap: 8px; }
    .btn { background: #0d1430; border: 1px solid var(--border); color: var(--text); padding: 8px 12px; border-radius: 10px; cursor: pointer; transition: 0.2s ease; }
    .btn:hover { border-color: var(--accent); box-shadow: 0 6px 18px var(--shadow), inset 0 0 0 1px rgba(122,162,247,0.15); }

    .search { margin: 24px 0 8px; position: sticky; top: 62px; z-index: 9; }
    .search input { width: 100%; padding: 14px 16px; border-radius: 12px; border: 1px solid var(--border); background: rgba(13,20,48,0.85); color: var(--text); outline: none; box-shadow: 0 8px 24px var(--shadow); }
    .search input::placeholder { color: var(--muted); }

    .count { color: var(--muted); margin: 6px 2px 16px; font-size: 14px; }

    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 16px; }
    .card { background: linear-gradient(180deg, rgba(255,255,255,0.02), rgba(255,255,255,0.01)); border: 1px solid var(--border); border-radius: 14px; padding: 16px; box-shadow: 0 10px 28px var(--shadow); position: relative; }
    .card:hover { border-color: rgba(122,162,247,0.5); box-shadow: 0 16px 36px rgba(0,0,0,0.45); }
    .q-index { position: absolute; top: 10px; right: 12px; font-size: 12px; color: var(--muted); }
    .q-text { white-space: pre-wrap; line-height: 1.45; font-size: 15px; }
    .card-actions { margin-top: 12px; display: flex; gap: 8px; }

    .footer { text-align: center; color: var(--muted); margin-top: 36px; font-size: 13px; }
    """

    questions_items = []
    for idx, q in enumerate(questions, 1):
        questions_items.append(
            f"""
            <article class=\"card\" data-text=\"{escape(q).lower()}\">
              <div class=\"q-index\">#{idx}</div>
              <div class=\"q-text\">{escape(q)}</div>
              <div class=\"card-actions\">
                <button class=\"btn\" onclick=\"copyText('{escape(q).replace("'", "&apos;")}')\">Copy</button>
              </div>
            </article>
            """
        )

    html = f"""
    <!doctype html>
    <html lang=\"en\">
    <head>
      <meta charset=\"utf-8\" />
      <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
      <title>{escape(title)} – Questions</title>
      <meta name=\"description\" content=\"Extracted questions from {escape(title)} PDF\" />
      <style>{css}</style>
    </head>
    <body>
      <header>
        <div class=\"header-inner\">
          <span class=\"badge\">PDF → Web</span>
          <h1>{escape(title)} – Questions</h1>
          <div class=\"tools\">
            <button class=\"btn\" onclick=\"exportJSON()\">Download JSON</button>
          </div>
        </div>
      </header>

      <div class=\"container\">
        <div class=\"search\">
          <input id=\"search\" type=\"search\" placeholder=\"Search questions...\" oninput=\"filterQuestions()\" />
        </div>
        <div id=\"count\" class=\"count\">{len(questions)} questions</div>
        <section id=\"grid\" class=\"grid\">
          {''.join(questions_items)}
        </section>
        <div class=\"footer\">Generated from {escape(title)}. Questions detected by heuristics may include false positives/negatives.</div>
      </div>

      <script>
        const cards = () => Array.from(document.querySelectorAll('.card'));
        function filterQuestions() {{
          const q = document.getElementById('search').value.toLowerCase();
          let visible = 0;
          cards().forEach(card => {{
            const text = card.getAttribute('data-text');
            const show = !q || text.includes(q);
            card.style.display = show ? '' : 'none';
            if (show) visible++;
          }});
          document.getElementById('count').textContent = `${{visible}} question${{visible === 1 ? '' : 's'}}`;
        }}
        async function copyText(text) {{
          try {{
            await navigator.clipboard.writeText(text);
          }} catch (e) {{
            const ta = document.createElement('textarea');
            ta.value = text; document.body.appendChild(ta); ta.select(); document.execCommand('copy'); ta.remove();
          }}
        }}
        function exportJSON() {{
          const data = cards().map(c => c.querySelector('.q-text').innerText);
          const blob = new Blob([JSON.stringify(data, null, 2)], {{ type: 'application/json' }});
          const url = URL.createObjectURL(blob);
          const a = document.createElement('a');
          a.href = url; a.download = '{escape(title).lower().replace(' ', '_')}_questions.json';
          document.body.appendChild(a); a.click(); a.remove();
          URL.revokeObjectURL(url);
        }}
      </script>
    </body>
    </html>
    """
    return html


def main():
    pdf_path = "/workspace/Gravitation.pdf"
    output_html = "/workspace/web/gravitation.html"

    if not os.path.exists(pdf_path):
        print(f"PDF not found at {pdf_path}", file=sys.stderr)
        sys.exit(2)

    print("Extracting text from PDF...")
    text = extract_text_from_pdf(pdf_path)

    print("Finding questions...")
    questions = extract_questions(text)

    if not questions:
        print("Warning: No questions detected. The PDF might be image-based. OCR is not implemented in this script.")

    print(f"Building HTML with {len(questions)} questions...")
    html = build_html("Gravitation", questions)

    os.makedirs(os.path.dirname(output_html), exist_ok=True)
    with open(output_html, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"Saved: {output_html}")


if __name__ == "__main__":
    main()