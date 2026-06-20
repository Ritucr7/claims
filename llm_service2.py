import json
from langchain_ollama import ChatOllama

llm = ChatOllama(
    model="mistral:latest",
    temperature=0.0,  # Very important for structured output
    base_url="http://localhost:11434"
)


def analyze_delivery_with_mistral2(comparison_data: dict) -> dict:
    """
    Structured validation:
    - Quantity delta calculation
    - Condition comparison
    - Consistency scoring
    """

    prompt = f"""
You are a logistics validation engine.

You MUST:
1. Compare shipped quantity and received quantity.
2. Calculate delta = received_qty - expected_qty.
3. Assign status:
   - MATCH if delta == 0
   - SHORTAGE if delta < 0
   - OVERAGE if delta > 0

4. Compare shipment condition with delivery condition.
   - MATCH if same
   - MISMATCH if different

5. Generate a consistency score (0–100):
   - Start from 100.
   - If quantity mismatch: subtract 25.
   - If condition mismatch: subtract 30.
   - If both mismatch: subtract both.
   - Minimum score = 0.

Return ONLY valid JSON in this format:

{{
  "shortage": {{
    "expected_qty": int,
    "received_qty": int,
    "delta": int,
    "status": "MATCH | SHORTAGE | OVERAGE"
  }},
  "condition_check": {{
    "shipment_condition": string,
    "delivery_condition": string,
    "status": "MATCH | MISMATCH"
  }},
  "consistency_score": int,
  "validation_summary": string
}}

Shipment Data:
Expected Qty: {comparison_data["shipment_data"]["qty_shipped"]}
Shipment Condition: {comparison_data["shipment_data"]["expected_condition"]}

Delivery Data:
Received Qty: {comparison_data["delivery_data"]["quantity_received"]}
Observed Condition: {comparison_data["delivery_data"]["observed_condition"]}
"""

    try:
        response = llm.invoke(prompt)
        raw_text = response.content.strip()
    except Exception as e:
        return {
            "shortage": None,
            "condition_check": None,
            "consistency_score": 0,
            "validation_summary": f"Model error: {str(e)}"
        }

    try:
        parsed = json.loads(raw_text)
    except json.JSONDecodeError:
        return {
            "shortage": None,
            "condition_check": None,
            "consistency_score": 0,
            "validation_summary": raw_text
        }

    return parsed



def analyze_photo_evidence_with_mistral(photo_comparison_data: dict) -> dict:
    """
    Timeline validation between shipment delivery time and photo capture time.
    """

    prompt = f"""
You are a logistics investigation AI validating photo evidence timing.

Your task:
1. Compare shipment delivery timestamp and photo taken timestamp.
2. Calculate time difference in minutes:
   time_delta = photo_time - shipment_delivery_time
3. Assign status:
   - CONSISTENT if photo_time is AFTER shipment_delivery_time
   - INCONSISTENT if photo_time is BEFORE shipment_delivery_time

Return ONLY valid JSON in this format:

{{
  "photo_time_check": {{
    "shipment_delivery_time": string,
    "photo_time": string,
    "time_delta_minutes": int,
    "status": "CONSISTENT | INCONSISTENT"
  }},
  "evidence_summary": string
}}

Shipment Delivery Time:
{photo_comparison_data["shipment_data"]["shipment_delivery_timestamp"]}

Photo Taken Time:
{photo_comparison_data["photo_data"]["photo_taken_timestamp"]}

Additional Context:
Delivery Note Time: {photo_comparison_data["delivery_data"]["delivery_timestamp"]}
Device Used: {photo_comparison_data["photo_data"]["device"]}
GPS Coordinates: {photo_comparison_data["photo_data"].get("gps_coordinates", "Unknown")}
Damage Detections: {photo_comparison_data["photo_data"]["detections"]}
"""

    try:
        response = llm.invoke(prompt)
        raw_text = response.content.strip()
    except Exception as e:
        return {
            "photo_time_check": None,
            "evidence_summary": f"Model error: {str(e)}"
        }

    try:
        parsed = json.loads(raw_text)
    except json.JSONDecodeError:
        return {
            "photo_time_check": None,
            "evidence_summary": raw_text
        }

    return parsed