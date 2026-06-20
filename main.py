import logging
from fastapi import FastAPI
from pydantic import BaseModel
from datetime import datetime, timezone
import json
import os
import json
import shutil
import librosa
import numpy as np
import asyncio

from llm_service2 import analyze_delivery_with_mistral2
from llm_service2 import analyze_photo_evidence_with_mistral
from llm_service import generate_final_explanation

# ---------- Logging Setup ----------
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)
from fastapi import FastAPI, UploadFile, File, Form
VOICE_DB = "driver_voice_db.json"
TEMP_FOLDER = "temp"

os.makedirs(TEMP_FOLDER, exist_ok=True)
app = FastAPI()
DB_FILE = "json-db.json"



from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # or ["http://localhost:3000"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- Request Model ----------
class DeliveryNoteInput(BaseModel):
    delivery_note_no: str
    picklist_id: str
    consignment_id: str
    sku: str
    quantity_received: int
    timestamp: str
    condition: str
    user_message: str

class PhotoValidationInput(BaseModel):
    delivery_note_no: str
    picklist_id: str
    consignment_id: str
    sku: str
    quantity_received: int
    timestamp: str
    condition: str
    user_message: str

    # Photo metadata
    photo_name: str
    exif_timestamp: str
    gps_coordinates: str | None = None
    device: str
    detections: list


# ---------- Helpers ----------
def load_db():
    logger.info("Loading database")
    with open(DB_FILE, "r") as f:
        return json.load(f)


def save_db(data):
    logger.info("Saving database")
    with open(DB_FILE, "w") as f:
        json.dump(data, f, indent=2)


# ---------- POST API ----------
@app.post("/validate-delivery")
def validate_delivery(note: DeliveryNoteInput):
    logger.info(f"Received delivery note {note.delivery_note_no}")

    db = load_db()

    # 1️⃣ Find shipment
    shipment = next((s for s in db["shipments"] if s["picklist_id"] == note.picklist_id), None)
    if not shipment:
        logger.warning("Shipment record not found")
        return {"error": "Shipment record not found"}

    logger.info("Shipment found")

    # 2️⃣ Find SKU
    shipment_item = next((item for item in shipment["items"] if item["sku"] == note.sku), None)
    if not shipment_item:
        logger.warning("SKU not found in shipment")
        return {"error": "SKU not found in shipment record"}

    logger.info("Matching SKU found. Building comparison data")

    # 3️⃣ Build comparison JSON
    comparison_data = {
        "shipment_data": {
            "picklist_id": shipment["picklist_id"],
            "seal_no": shipment["seal_no"],
            "sku": shipment_item["sku"],
            "qty_shipped": shipment_item["qty_shipped"],
            "expected_condition": shipment_item["condition"],
            "shipment_delivery_timestamp": shipment_item["delivery_timestamp"]
        },
        "delivery_data": {
            "delivery_note_no": note.delivery_note_no,
            "consignment_id": note.consignment_id,
            "delivery_timestamp": note.timestamp,
            "sku": note.sku,
            "quantity_received": note.quantity_received,
            "observed_condition": note.condition,
            "user_message": note.user_message
        }
    }

    logger.info("Calling LLM for structured validation")
    llm_result = analyze_delivery_with_mistral2(comparison_data)

    logger.info(f"LLM shortage result: {llm_result.get('shortage')}")
    logger.info(f"LLM condition check: {llm_result.get('condition_check')}")
    logger.info(f"LLM consistency score: {llm_result.get('consistency_score')}")
    logger.info(f"LLM validation summary: {llm_result.get('validation_summary')}")

    # 4️⃣ Store structured LLM result in shipment record
    shipment_item["last_validation"] = {
        "shortage": llm_result.get("shortage"),
        "condition_check": llm_result.get("condition_check"),
        "consistency_score": llm_result.get("consistency_score"),
        "validation_summary": llm_result.get("validation_summary"),
        "validated_at": datetime.now(timezone.utc).isoformat()
    }

    save_db(db)

    logger.info("Validation stored successfully")

    return {
        "comparison_data": comparison_data,
        "llm_result": llm_result
    }


# ---------- GET Shipment API ----------
@app.get("/shipments/{picklist_id}")
def get_shipment(picklist_id: str):
    logger.info(f"Fetching shipment record for picklist_id={picklist_id}")

    db = load_db()
    shipment = next((s for s in db["shipments"] if s["picklist_id"] == picklist_id), None)

    if not shipment:
        logger.warning("Shipment record not found")
        return {"error": "Shipment record not found"}

    logger.info("Shipment record found and returned")
    return shipment



@app.post("/validate-photo-evidence")
def validate_photo_evidence(data: PhotoValidationInput):
    logger.info(f"Received photo validation for delivery note {data.delivery_note_no}")

    db = load_db()

    # 1️⃣ Find shipment
    shipment = next((s for s in db["shipments"] if s["picklist_id"] == data.picklist_id), None)
    if not shipment:
        logger.warning("Shipment record not found")
        return {"error": "Shipment record not found"}

    logger.info("Shipment found")

    # 2️⃣ Find SKU
    shipment_item = next((item for item in shipment["items"] if item["sku"] == data.sku), None)
    if not shipment_item:
        logger.warning("SKU not found in shipment")
        return {"error": "SKU not found in shipment record"}

    logger.info("Matching SKU found. Preparing photo comparison data")

    # 3️⃣ Build comparison JSON for LLM
    photo_comparison_data = {
        "shipment_data": {
            "sku": shipment_item["sku"],
            "shipment_delivery_timestamp": shipment_item["delivery_timestamp"]
        },
        "delivery_data": {
            "delivery_note_no": data.delivery_note_no,
            "delivery_timestamp": data.timestamp
        },
        "photo_data": {
            "photo_name": data.photo_name,
            "photo_taken_timestamp": data.exif_timestamp,
            "device": data.device,
            "gps_coordinates": data.gps_coordinates,
            "detections": data.detections
        }
    }

    logger.info("Calling LLM for photo timeline validation")
    llm_result = analyze_photo_evidence_with_mistral(photo_comparison_data)

    logger.info(f"LLM photo time check: {llm_result.get('photo_time_check')}")
    logger.info(f"LLM evidence summary: {llm_result.get('evidence_summary')}")

    # 4️⃣ Store result under SKU
    shipment_item["photo_validation"] = {
        "photo_time_check": llm_result.get("photo_time_check"),
        "evidence_summary": llm_result.get("evidence_summary"),
        "validated_at": datetime.now(timezone.utc).isoformat()
    }

    save_db(db)

    logger.info("Photo validation stored successfully")

    return {
        "photo_comparison_data": photo_comparison_data,
        "llm_result": llm_result
    }

# ---------- Voice Comparison Function ----------
def extract_features(audio_path):
    audio, sr = librosa.load(audio_path, sr=16000)
    mfcc = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=40)
    return np.mean(mfcc.T, axis=0)


def compare_voices(file1, file2):
    feat1 = extract_features(file1)
    feat2 = extract_features(file2)

    similarity = np.dot(feat1, feat2) / (
        np.linalg.norm(feat1) * np.linalg.norm(feat2)
    )
    return float(similarity)


# ---------- API ----------
@app.post("/validate-voice")
async def validate_voice(
    driver_id: str = Form(...),
    delivery_note_no: str = Form(...),
    voice: UploadFile = File(...)
):
    # 🔹 Load driver voice DB
    with open(VOICE_DB, "r") as f:
        db = json.load(f)

    driver = next(
        (d for d in db["drivers"] if d["driver_id"] == driver_id), None
    )

    if not driver:
        return {"error": "Driver not found"}

    reference_voice_path = driver["reference_voice"]

    # 🔹 Save incoming voice temporarily
    incoming_path = os.path.join(TEMP_FOLDER, voice.filename)

    with open(incoming_path, "wb") as buffer:
        shutil.copyfileobj(voice.file, buffer)

    # 🔹 Compare voices
    similarity_score = compare_voices(reference_voice_path, incoming_path)

    # 🔹 Cleanup temp file (optional)
    os.remove(incoming_path)

    return {
        "driver_id": driver_id,
        "delivery_note_no": delivery_note_no,
        "similarity_score": similarity_score,
        "voice_status": "MATCH" if similarity_score > 0.85 else "MISMATCH"
    }

#validate-all starts from here (RH)

@app.post("/validate-all")
async def validate_all(

    # -------- Delivery inputs --------
    delivery_note_no: str = Form(...),
    picklist_id: str = Form(...),
    consignment_id: str = Form(...),
    sku: str = Form(...),
    quantity_received: int = Form(...),
    timestamp: str = Form(...),
    condition: str = Form(...),
    user_message: str = Form(...),

    # -------- Photo inputs --------
    photo_name: str = Form(...),
    exif_timestamp: str = Form(...),
    gps_coordinates: str = Form(...),
    device: str = Form(...),
    detections: str = Form(...),  # JSON string

    # -------- Voice inputs --------
    driver_id: str = Form(...),
    voice: UploadFile = File(...)
):

    logger.info("===== VALIDATE-ALL STARTED =====")

    # =========================================================
    # 1️⃣ DELIVERY VALIDATION
    # =========================================================
    logger.info("Running delivery validation")

    delivery_input = DeliveryNoteInput(
        delivery_note_no=delivery_note_no,
        picklist_id=picklist_id,
        consignment_id=consignment_id,
        sku=sku,
        quantity_received=quantity_received,
        timestamp=timestamp,
        condition=condition,
        user_message=user_message
    )

    delivery_result = validate_delivery(delivery_input)

    # =========================================================
    # 2️⃣ PHOTO VALIDATION
    # =========================================================
    logger.info("Running photo validation")

    photo_input = PhotoValidationInput(
        delivery_note_no=delivery_note_no,
        picklist_id=picklist_id,
        consignment_id=consignment_id,
        sku=sku,
        quantity_received=quantity_received,
        timestamp=timestamp,
        condition=condition,
        user_message=user_message,
        photo_name=photo_name,
        exif_timestamp=exif_timestamp,
        gps_coordinates=gps_coordinates,
        device=device,
        detections=json.loads(detections)
    )

    photo_result = validate_photo_evidence(photo_input)

    # =========================================================
    # 3️⃣ VOICE VALIDATION
    # =========================================================
    logger.info("Running voice validation")

    voice_result = await validate_voice(
        driver_id=driver_id,
        delivery_note_no=delivery_note_no,
        voice=voice
    )

    # =========================================================
    # 4️⃣ AGGREGATE RESULTS
    # =========================================================
    logger.info("Aggregating results for final LLM decision")

    all_results = {
        "delivery_validation": delivery_result,
        "photo_validation": photo_result,
        "voice_validation": voice_result
    }

    # =========================================================
    # 5️⃣ FINAL LLM EXPLANATION
    # =========================================================
    logger.info("Calling final LLM aggregator")

    final_decision = generate_final_explanation(all_results)

    # =========================================================
    # 6️⃣ RETURN EVERYTHING
    # =========================================================
    logger.info("===== VALIDATE-ALL COMPLETED =====")

    return {
        "delivery_validation": delivery_result,
        "photo_validation": photo_result,
        "voice_validation": voice_result,
        "final_decision": final_decision
    }