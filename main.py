from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
import fitz
import os

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {"message": "FrameSync AI Backend is running!"}

@app.post("/upload")
async def upload_files(
    pdf: UploadFile = File(...),
    audio: UploadFile = File(...)
):
    pdf_path = "uploaded.pdf"
    audio_path = "uploaded_audio"

    with open(pdf_path, "wb") as f:
        f.write(await pdf.read())

    with open(audio_path, "wb") as f:
        f.write(await audio.read())

    document = fitz.open(pdf_path)
    extracted_text = ""

    for page in document:
        extracted_text += page.get_text()

    return {
        "message": "Files uploaded successfully!",
        "pdf_text": extracted_text
    }
