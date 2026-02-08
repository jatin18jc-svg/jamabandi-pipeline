
import os
import sys
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import FileResponse

# ---------- FIX PYTHON PATH (CRITICAL) ----------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENGINE_DIR = os.path.abspath(os.path.join(BASE_DIR, "../jamabandi-engine"))
SRC_DIR = os.path.join(ENGINE_DIR, "src")

sys.path.insert(0, ENGINE_DIR)
sys.path.insert(0, SRC_DIR)
# ----------------------------------------------

import sys, os
ENGINE_ROOT = os.path.abspath("../jamabandi-engine")
sys.path.insert(0, ENGINE_ROOT)

from src.run_pipeline import run_pipeline

app = FastAPI()

UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.post("/process")
def process_jamabandi(file: UploadFile = File(...)):
    file_path = os.path.join(UPLOAD_DIR, file.filename)

    with open(file_path, "wb") as f:
        f.write(file.file.read())

    output_path = run_pipeline(file_path)

    return FileResponse(
        path=output_path,
        filename="LRIS_final.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

