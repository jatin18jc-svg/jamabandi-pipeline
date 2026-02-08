from fastapi import FastAPI, UploadFile, File
import shutil
import os
from src.run_pipeline import run_pipeline

app = FastAPI()

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.post("/process")
async def process_jamabandi(file: UploadFile = File(...)):
    image_path = os.path.join(UPLOAD_DIR, file.filename)

    with open(image_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    output_path = run_pipeline(image_path)

    return {
        "status": "success",
        "output_file": output_path
    }
