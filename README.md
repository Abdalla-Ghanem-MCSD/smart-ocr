# Smart OCR — Scanned PDF → editable Word

A Flask web app that turns **scanned PDFs into editable Word (.docx)** files
using OCR. Built for a translation office that constantly receives scanned
Arabic/English documents and needs them as editable text. Handles Arabic + English
(`ara+eng`) out of the box.

## Screenshot

![Smart OCR](docs/screenshot.png)

## Features

- **Scanned PDF → DOCX** in one upload.
- **Arabic + English** recognition together.
- **Runs locally** — your documents never leave the machine.
- Portable Tesseract lookup — bundle it, point an env var at it, or just have
  it on `PATH`.

## Requirements

- Python 3.9+
- **Tesseract OCR** engine (with the Arabic language data)
- Python packages in [`requirements.txt`](requirements.txt)

### Install Tesseract

The app does **not** ship the Tesseract engine. Install it once:

- **Windows:** download the installer from
  [UB-Mannheim/tesseract](https://github.com/UB-Mannheim/tesseract/wiki),
  and during setup tick **Arabic** under "Additional language data".
- **macOS:** `brew install tesseract tesseract-lang`
- **Linux:** `sudo apt install tesseract-ocr tesseract-ocr-ara`

Then make sure the app can find it, in any one of these ways:

1. Add Tesseract's folder to your system **PATH** (simplest), **or**
2. set an environment variable `TESSERACT_CMD` to the full path of
   `tesseract.exe`, **or**
3. drop a `Tesseract-OCR/` folder (containing `tesseract.exe`) next to
   `ocr_web.py` — the app uses it automatically if present.

## Run

```bash
pip install -r requirements.txt
python ocr_web.py
```

Open **http://127.0.0.1:5001**, upload a scanned PDF, get a `.docx` back.

```bash
# custom port
PORT=8000 python ocr_web.py        # macOS/Linux
$env:PORT=8000; python ocr_web.py  # Windows PowerShell
```

## How it works

`ocr_web.py` renders each PDF page to an image with PyMuPDF, runs Tesseract
(`ara+eng`) over it via pytesseract, and writes the recognized text into a Word
document with python-docx. Served by waitress in production.

## License

MIT
