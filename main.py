from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import fitz
import os
import re
import tempfile

app = FastAPI(title="FrameSync AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {
        "message": "FrameSync AI Backend is running!",
        "status": "success"
    }

@app.post("/upload")
async def upload_files(
    pdf: UploadFile = File(...),
    audio: UploadFile = File(...)
):
    if not pdf.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Please upload a PDF file")

    if not audio.filename:
        raise HTTPException(400, "Please upload an audio file")

    pdf_data = await pdf.read()
    audio_data = await audio.read()

    if not pdf_data or not audio_data:
        raise HTTPException(400, "Uploaded file is empty")

    if len(pdf_data) > 30 * 1024 * 1024:
        raise HTTPException(413, "PDF is too large")

    if len(audio_data) > 100 * 1024 * 1024:
        raise HTTPException(413, "Audio is too large")

    try:
        document = fitz.open(
            stream=pdf_data,
            filetype="pdf"
        )

        extracted_text = "\n".join(
            page.get_text() for page in document
        )

        document.close()

        if not extracted_text.strip():
            raise HTTPException(
                422,
                "No readable text found in PDF"
            )

        lines = [
            line.strip()
            for line in extracted_text.splitlines()
            if line.strip()
        ]

        prompts = [
            line for line in lines
            if re.search(
                r"image prompt|image from|prompt:",
                line,
                re.IGNORECASE
            )
        ]

        return {
            "message": "Files uploaded successfully!",
            "pdf_name": pdf.filename,
            "audio_name": audio.filename,
            "pdf_text": extracted_text,
            "total_pages": len(document) if not document.is_closed else 0,
            "total_lines": len(lines),
            "detected_prompts": prompts,
            "audio_size_bytes": len(audio_data),
            "processing_status": "uploaded"
        }

    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            500,
            "File processing failed: " + str(error)
        )
        
