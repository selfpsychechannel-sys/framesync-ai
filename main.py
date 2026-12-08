
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from faster_whisper import WhisperModel
import fitz
import os
import re
import tempfile
import asyncio

app = FastAPI(title="FrameSync AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

model = None


def get_model():
    global model

    if model is None:
        model = WhisperModel(
            "tiny",
            device="cpu",
            compute_type="int8"
        )

    return model


def transcribe_audio(audio_path):
    whisper = get_model()

    segments, info = whisper.transcribe(
        audio_path,
        word_timestamps=True,
        vad_filter=True
    )

    transcript = []
    words = []

    for segment in segments:
        transcript.append({
            "text": segment.text.strip(),
            "start": round(segment.start, 3),
            "end": round(segment.end, 3)
        })

        if segment.words:
            for word in segment.words:
                words.append({
                    "word": word.word.strip(),
                    "start": round(word.start, 3),
                    "end": round(word.end, 3)
                })

    return {
        "language": info.language,
        "duration": round(info.duration, 2),
        "transcript": transcript,
        "words": words
    }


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
    if not pdf.filename or not pdf.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Please upload a PDF file")

    if not audio.filename:
        raise HTTPException(400, "Please upload an audio file")

    audio_ext = os.path.splitext(audio.filename)[1].lower()

    allowed_audio = [
        ".mp3", ".wav", ".m4a",
        ".ogg", ".flac", ".aac"
    ]

    if audio_ext not in allowed_audio:
        raise HTTPException(400, "Unsupported audio format")

    pdf_data = await pdf.read()
    audio_data = await audio.read()

    if not pdf_data or not audio_data:
        raise HTTPException(400, "Uploaded file is empty")

    if len(pdf_data) > 30 * 1024 * 1024:
        raise HTTPException(413, "PDF is too large")

    if len(audio_data) > 100 * 1024 * 1024:
        raise HTTPException(413, "Audio is too large")

    audio_path = None

    try:
        document = fitz.open(
            stream=pdf_data,
            filetype="pdf"
        )

        total_pages = len(document)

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

        with tempfile.NamedTemporaryFile(
            suffix=audio_ext,
            delete=False
        ) as temp:
            temp.write(audio_data)
            audio_path = temp.name

        audio_result = await asyncio.to_thread(
            transcribe_audio,
            audio_path
        )

        return {
            "message": "Files processed successfully!",
            "pdf_name": pdf.filename,
            "audio_name": audio.filename,
            "total_pages": total_pages,
            "pdf_text": extracted_text,
            "total_lines": len(lines),
            "detected_prompts": prompts,
            "total_prompts": len(prompts),
            "audio_result": audio_result,
            "processing_status": "completed"
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            500,
            "Processing failed: " + str(error)
        )

    finally:
        if audio_path and os.path.exists(audio_path):
            os.remove(audio_path)
            
