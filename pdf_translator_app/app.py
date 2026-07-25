#!/usr/bin/env python3
"""
PDF Translator (English -> Vietnamese) — local web app.

Run with:  python app.py
Then open: http://127.0.0.1:5000  (opens automatically)

Requires an ANTHROPIC_API_KEY in a .env file next to this script
(see .env.example) and Noto Sans fonts in fonts/ (see README.md).
"""

import os
import time
import uuid
import threading
import webbrowser
from pathlib import Path

from flask import Flask, request, render_template, redirect, url_for, send_file, jsonify
from dotenv import load_dotenv
import fitz  # PyMuPDF
from fpdf import FPDF
import anthropic

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"
FONT_REGULAR = BASE_DIR / "fonts" / "NotoSans-Regular.ttf"
FONT_BOLD = BASE_DIR / "fonts" / "NotoSans-Bold.ttf"
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

MODEL = "claude-sonnet-4-6"
PAGES_PER_CHUNK = 3
MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 5
MAX_UPLOAD_MB = 50

SYSTEM_PROMPT = (
    "You are a professional literary translator. Translate the given English "
    "book text into natural, fluent Vietnamese, as it would appear in a "
    "professionally published book. Preserve paragraph breaks exactly as in "
    "the source. Do not add commentary, notes, headers, or explanations of "
    "any kind. Output ONLY the translated Vietnamese text, nothing else."
)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024

# In-memory job tracking. Fine for a single-user local app.
# job = {status: "processing"|"done"|"error", current, total, output_path, error, filename}
JOBS = {}


# ---------- Translation pipeline ----------

def extract_pages(pdf_path):
    doc = fitz.open(pdf_path)
    pages = [page.get_text("text") for page in doc]
    doc.close()
    return pages


def chunk_pages(pages, pages_per_chunk=PAGES_PER_CHUNK):
    return [
        "\n\n".join(pages[i:i + pages_per_chunk])
        for i in range(0, len(pages), pages_per_chunk)
    ]


def translate_chunk(client, text):
    if not text.strip():
        return ""
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = client.messages.create(
                model=MODEL,
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": text}],
            )
            return "".join(b.text for b in response.content if b.type == "text")
        except Exception:
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY_SECONDS)
            else:
                raise


def build_pdf(translated_chunks, output_path, title=None):
    pdf = FPDF()
    pdf.add_font("NotoSans", "", str(FONT_REGULAR), uni=True)
    pdf.add_font("NotoSans", "B", str(FONT_BOLD), uni=True)
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    if title:
        pdf.set_font("NotoSans", "B", 18)
        pdf.multi_cell(0, 10, title)
        pdf.ln(6)

    pdf.set_font("NotoSans", "", 12)
    full_text = "\n\n".join(translated_chunks)
    for paragraph in full_text.split("\n\n"):
        paragraph = paragraph.strip()
        if paragraph:
            pdf.multi_cell(0, 7, paragraph)
            pdf.ln(4)

    pdf.output(str(output_path))


def process_job(job_id, input_path, title):
    job = JOBS[job_id]
    try:
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError(
                "No ANTHROPIC_API_KEY found. Add it to the .env file and restart the app."
            )
        client = anthropic.Anthropic(api_key=api_key)

        pages = extract_pages(input_path)
        chunks = chunk_pages(pages)
        job["total"] = len(chunks)

        translated = []
        for i, chunk in enumerate(chunks, start=1):
            translated.append(translate_chunk(client, chunk))
            job["current"] = i

        output_path = OUTPUT_DIR / f"{job_id}.pdf"
        build_pdf(translated, output_path, title=title)

        job["output_path"] = str(output_path)
        job["status"] = "done"
    except Exception as e:
        job["status"] = "error"
        job["error"] = str(e)


# ---------- Routes ----------

@app.route("/")
def index():
    fonts_ok = FONT_REGULAR.exists() and FONT_BOLD.exists()
    key_ok = bool(os.environ.get("ANTHROPIC_API_KEY"))
    return render_template("index.html", fonts_ok=fonts_ok, key_ok=key_ok)


@app.route("/upload", methods=["POST"])
def upload():
    file = request.files.get("pdf_file")
    if not file or file.filename == "":
        return redirect(url_for("index"))

    job_id = uuid.uuid4().hex[:12]
    input_path = UPLOAD_DIR / f"{job_id}_{file.filename}"
    file.save(input_path)

    title = request.form.get("title") or Path(file.filename).stem

    JOBS[job_id] = {
        "status": "processing",
        "current": 0,
        "total": 0,
        "filename": file.filename,
        "output_path": None,
        "error": None,
    }

    thread = threading.Thread(target=process_job, args=(job_id, input_path, title), daemon=True)
    thread.start()

    return redirect(url_for("status_page", job_id=job_id))


@app.route("/status/<job_id>")
def status_page(job_id):
    if job_id not in JOBS:
        return redirect(url_for("index"))
    return render_template("status.html", job_id=job_id, filename=JOBS[job_id]["filename"])


@app.route("/api/status/<job_id>")
def api_status(job_id):
    job = JOBS.get(job_id)
    if not job:
        return jsonify({"status": "not_found"}), 404
    return jsonify({
        "status": job["status"],
        "current": job["current"],
        "total": job["total"],
        "error": job["error"],
    })


@app.route("/download/<job_id>")
def download(job_id):
    job = JOBS.get(job_id)
    if not job or job["status"] != "done":
        return redirect(url_for("index"))
    download_name = f"{Path(job['filename']).stem}_vi.pdf"
    return send_file(job["output_path"], as_attachment=True, download_name=download_name)


def open_browser():
    time.sleep(1.2)
    webbrowser.open("http://127.0.0.1:5000")


if __name__ == "__main__":
    threading.Thread(target=open_browser, daemon=True).start()
    app.run(host="127.0.0.1", port=5000, debug=False)
