"""
OCR Web — واجهة ويب لأداة Smart OCR.
ارفع PDF → يرجعلك DOCX.
"""
import io
import os
import tempfile
from pathlib import Path

from flask import Flask, request, send_file, render_template_string

BASE_DIR = Path(__file__).resolve().parent

# Locate the Tesseract engine, in order of preference:
#   1. TESSERACT_CMD env var (explicit override)
#   2. a Tesseract-OCR folder placed next to this script (portable/bundled)
#   3. whatever is on PATH (pytesseract's default) — install Tesseract-OCR and
#      add it to PATH, or set TESSERACT_CMD. See the README.
import pytesseract
_bundled = BASE_DIR / "Tesseract-OCR" / "tesseract.exe"
_tess = os.environ.get("TESSERACT_CMD") or (str(_bundled) if _bundled.exists() else "")
if _tess:
    pytesseract.pytesseract.tesseract_cmd = _tess

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 200 * 1024 * 1024

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Smart OCR — PDF to Word</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Sora:wght@400;600;700&display=swap');
  :root{--g:#8FC63F;--g2:#76A82F;--gray:#808285;--ink:#54565a;--bg:#f4f7f1;--card:#fff;--line:#e6eade}
  *{box-sizing:border-box}
  body{margin:0;font-family:'Sora',sans-serif;background:var(--bg);min-height:100vh;display:grid;place-items:center;padding:20px}
  .card{background:var(--card);border:1px solid var(--line);border-radius:20px;padding:40px;max-width:500px;width:100%;text-align:center}
  h1{color:#3c3d3f;margin:0 0 6px;font-size:22px}
  p{color:var(--gray);font-size:14px;margin:0 0 24px}
  .drop{border:2px dashed var(--line);border-radius:14px;padding:32px 20px;cursor:pointer;transition:.15s;margin-bottom:20px}
  .drop:hover,.drop.hot{border-color:var(--g);background:rgba(143,198,63,.06)}
  .drop input{display:none}
  .drop .ico{font-size:40px}
  .drop b{display:block;color:#3c3d3f;margin-top:8px;font-size:15px}
  .drop small{color:#9aa09a;font-size:12px}
  .btn{width:100%;padding:13px;border-radius:12px;font-size:15px;font-weight:700;
       background:linear-gradient(135deg,var(--g),var(--g2));color:#fff;border:none;cursor:pointer}
  .btn:disabled{opacity:.5;cursor:not-allowed}
  #msg{margin-top:16px;font-size:14px;color:var(--gray);min-height:20px}
  .spin{display:inline-block;animation:sp 1s linear infinite}
  @keyframes sp{to{transform:rotate(360deg)}}
</style>
</head>
<body>
<div class="card">
  <h1>🔎 Smart OCR — PDF to Word</h1>
  <p>Upload a PDF and get a DOCX with extracted text via OCR</p>
  <form id="frm">
    <label class="drop" id="drop">
      <input type="file" id="file" accept=".pdf" required>
      <div class="ico">📄</div>
      <b id="fname">Click or drag a PDF here</b>
      <small>Max size: 200 MB</small>
    </label>
    <button class="btn" type="submit" id="btn">Convert</button>
  </form>
  <div id="msg"></div>
</div>
<script>
const drop=document.getElementById('drop'),file=document.getElementById('file');
file.addEventListener('change',()=>{if(file.files[0])document.getElementById('fname').textContent=file.files[0].name});
['dragenter','dragover'].forEach(e=>drop.addEventListener(e,ev=>{ev.preventDefault();drop.classList.add('hot')}));
['dragleave','drop'].forEach(e=>drop.addEventListener(e,ev=>{ev.preventDefault();drop.classList.remove('hot')}));
drop.addEventListener('drop',ev=>{
  const f=ev.dataTransfer.files[0];
  if(f&&f.name.toLowerCase().endsWith('.pdf')){
    const dt=new DataTransfer();dt.items.add(f);file.files=dt.files;
    document.getElementById('fname').textContent=f.name;
  }
});
document.getElementById('frm').onsubmit=async e=>{
  e.preventDefault();
  if(!file.files[0])return;
  const btn=document.getElementById('btn'),msg=document.getElementById('msg');
  btn.disabled=true;btn.textContent='Processing…';
  msg.innerHTML='<span class="spin">⏳</span> Analysing and converting, may take a minute…';
  const fd=new FormData();fd.append('file',file.files[0]);
  try{
    const r=await fetch('/convert',{method:'POST',body:fd});
    if(!r.ok){let em=r.status;try{const d=await r.json();em=d.error||em;}catch(e){}msg.textContent='Error: '+em;return;}
    const blob=await r.blob();
    const a=document.createElement('a');
    a.href=URL.createObjectURL(blob);
    a.download=file.files[0].name.replace(/\.pdf$/i,'.docx');
    a.click();msg.textContent='✅ Done! File downloaded.';
  }catch(err){msg.textContent='Connection error: '+err;}
  finally{btn.disabled=false;btn.textContent='Convert';}
};
</script>
</body>
</html>"""


@app.route("/")
def index():
    return render_template_string(PAGE)


@app.route("/convert", methods=["POST"])
def convert():
    import fitz
    from PIL import Image
    from docx import Document

    f = request.files.get("file")
    if not f or not f.filename.lower().endswith(".pdf"):
        return {"error": "ارفع ملف PDF"}, 400

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        f.save(tmp.name)
        pdf_path = tmp.name

    try:
        doc = fitz.open(pdf_path)
        word_doc = Document()

        for i, page in enumerate(doc):
            word_doc.add_paragraph(f"صفحة {i + 1}", style="Heading 2")
            text = page.get_text("text").strip()
            if len(text) > 20:
                word_doc.add_paragraph(text)
            else:
                pix = page.get_pixmap(dpi=300)
                img = Image.open(io.BytesIO(pix.tobytes("png")))
                ocr_text = pytesseract.image_to_string(img, lang="ara+eng")
                word_doc.add_paragraph(ocr_text)
            word_doc.add_page_break()

        out = io.BytesIO()
        word_doc.save(out)
        out.seek(0)
        name = Path(f.filename).stem + ".docx"
        return send_file(out, as_attachment=True, download_name=name,
                         mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    finally:
        try:
            os.unlink(pdf_path)
        except OSError:
            pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5001))
    host = os.environ.get("HOST", "0.0.0.0")
    try:
        from waitress import serve
        serve(app, host=host, port=port, threads=4)
    except ImportError:
        app.run(host=host, port=port)
