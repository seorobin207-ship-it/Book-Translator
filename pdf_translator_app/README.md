# PDF Translator (English → Vietnamese)

A tiny local web app: upload an English PDF, get a translated Vietnamese PDF back.
Runs entirely on your own computer — nothing is hosted online.

## One-time setup

### 1. Install Python
If you don't already have it: https://www.python.org/downloads/ (any recent Python 3 version).
On Windows, check "Add Python to PATH" during install.

### 2. Get an Anthropic API key
Go to https://console.anthropic.com → API Keys → Create Key.
This is a paid-as-you-go key (not the same as a claude.ai subscription) — translating
a book will cost some amount based on its length, but it's inexpensive per page.

### 3. Add the key
Copy `.env.example` to a new file named `.env` in this same folder, and paste your key in:
```
ANTHROPIC_API_KEY=sk-ant-your-actual-key-here
```

### 4. Add the Vietnamese font
Download **Noto Sans** from https://fonts.google.com/noto/specimen/Noto+Sans
Unzip it and copy these two files into the `fonts/` folder here:
- `NotoSans-Regular.ttf`
- `NotoSans-Bold.ttf`

(This is required — without a Unicode font, Vietnamese diacritics won't render correctly.)

Your folder should now look like:
```
pdf_translator_app/
├── app.py
├── .env                  <- you created this, contains your API key
├── fonts/
│   ├── NotoSans-Regular.ttf
│   └── NotoSans-Bold.ttf
└── ...
```

## Running it

**Mac:** double-click `start_mac.command`
(First time only: right-click → Open, to bypass the "unidentified developer" warning.)

**Windows:** double-click `start_windows.bat`

A browser window will open automatically at `http://127.0.0.1:5000` with the upload page.
The first run will take a minute longer while it installs dependencies.

## Using it
1. Choose a PDF file
2. (Optional) type a title
3. Click Translate
4. Wait for the progress bar — a book-length PDF can take several minutes
5. Click "Download Vietnamese PDF" when done

## Notes / limitations
- Works best on text-based PDFs (ebooks). Scanned/photographed pages won't extract properly — ask me if you need OCR support added.
- Output is a fresh, plainly-formatted PDF (text only) — original layout, images, and page numbers are not preserved.
- Max upload size is 50MB (adjustable in `app.py` via `MAX_UPLOAD_MB`).
- Everything runs locally — the PDF and its content are only sent to Anthropic's API for translation, not stored anywhere else.

## Putting this on GitHub for your dad
You can host the *code* on GitHub (private repo recommended, since the `.env` with
your API key should never be committed — the included `.gitignore` already excludes it).
Your dad would then:
1. Download the repo (Code → Download ZIP, or `git clone`)
2. Follow steps 1–4 above once
3. Double-click the start script whenever he wants to translate a book
