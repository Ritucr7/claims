python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
npx json-server --watch json-db.json --port 3000

curl -X POST http://127.0.0.1:8000/validate-delivery \
-H "Content-Type: application/json" \
-d '{
  "delivery_note_no": "DN-6001",
  "picklist_id": "PL-1001",
  "consignment_id": "CN-101",
  "sku": "EWX-200",
  "quantity_received": 95,
  "timestamp": "2026-02-10T12:05:00Z",
  "condition": "Damaged",
  "user_message": "Box crushed on arrival"
}'

curl -X POST http://127.0.0.1:8000/validate-photo-evidence \
-H "Content-Type: application/json" \
-d '{
  "delivery_note_no": "DN-6002",
  "picklist_id": "PL-1001",
  "consignment_id": "CN-102",
  "sku": "EWX-200",
  "quantity_received": 95,
  "timestamp": "2026-02-10T12:05:00Z",
  "condition": "Damaged",
  "user_message": "Outer carton visibly crushed",

  "photo_name": "damage_photo.png",
  "exif_timestamp": "2026-02-10T11:40:00Z",
  "gps_coordinates": "12.9716,77.5946",
  "device": "Android Pixel 7",
  "detections": [
    {
      "type": "crushed corner",
      "bbox": "x=0.12,y=0.18,w=0.27,h=0.34",
      "confidence": 0.91
    },
    {
      "type": "box tear",
      "bbox": "x=0.55,y=0.60,w=0.22,h=0.30",
      "confidence": 0.86
    }
  ]
}'