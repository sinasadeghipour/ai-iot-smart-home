import json
import os
import shutil
import uuid
from datetime import datetime

import requests
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import CommandLog
from app.services.device_controller import device_states, get_all_statuses, trigger_device
from app.services.llm_engine import process_text_command
from app.services.vision_engine import analyze_gesture
from app.services.voice_engine import transcribe_audio_file

# ESP32-CAM host address (configurable via environment variable)
ESP32_IP = os.getenv("ESP32_IP", "127.0.0.1:9000")

router = APIRouter()


class TextRequest(BaseModel):
    text: str


# Media storage directories
UPLOAD_DIR = "uploads"
VISION_DIR = os.path.join(UPLOAD_DIR, "vision")
GALLERY_DIR = os.path.join(UPLOAD_DIR, "gallery")
TEMP_DIR = os.path.join(UPLOAD_DIR, "temp")

os.makedirs(VISION_DIR, exist_ok=True)
os.makedirs(GALLERY_DIR, exist_ok=True)
os.makedirs(TEMP_DIR, exist_ok=True)


def build_esp32_url(params: dict | None = None) -> str:
    """Build the ESP32-CAM capture URL with quality, flash, brightness, and contrast parameters."""
    base_url = f"http://{ESP32_IP}/get_picture"
    quality = 10
    flash = "off"
    brightness = 0
    contrast = 0

    if params:
        q_text = params.get("quality", "medium")
        if q_text == "high":
            quality = 5
        elif q_text == "low":
            quality = 40

        if params.get("brightness", 0) > 1:
            flash = "on"

        brightness = params.get("brightness", 0)
        contrast = params.get("contrast", 0)

    return f"{base_url}?quality={quality}&flash={flash}&brightness={brightness}&contrast={contrast}"


async def execute_vision_logic(intent: str | None, gesture: str | None, db: Session) -> dict:
    """Execute device actions mapped from a detected hand gesture and log the command."""
    execution_log = []
    executed_device = "none"
    executed_action = "none"
    final_status = "Ignored"

    if intent == "master_on_lamps":
        for dev in ["lamp_1", "lamp_2", "lamp_3"]:
            res = await trigger_device(dev, "on")
            execution_log.append(res)
        executed_device = "all_lamps"
        executed_action = "on"
        final_status = "Executed"

    elif intent == "master_off":
        for dev in ["lamp_1", "lamp_2", "lamp_3", "flash"]:
            res = await trigger_device(dev, "off")
            execution_log.append(res)
        executed_device = "all_devices"
        executed_action = "off"
        final_status = "Executed"

    elif intent and intent.startswith("toggle_"):
        target = intent.replace("toggle_", "")
        if target in device_states or target == "flash":
            current_state = device_states.get(target, False)
            action = "off" if current_state else "on"
            res = await trigger_device(target, action)
            execution_log.append(res)
            executed_device = target
            executed_action = action
            final_status = "Executed"

    # Persist vision command log to database
    new_log = CommandLog(
        user_text=f"[GESTURE: {gesture}]",
        ai_device=executed_device,
        ai_action=executed_action,
        status=final_status,
    )
    db.add(new_log)
    db.commit()

    return {
        "status": final_status,
        "intent": intent,
        "gesture": gesture,
        "device": executed_device,
        "action": executed_action,
        "actions_log": execution_log,
    }


@router.post("/command/vision/esp32")
async def analyze_esp32_cam(db: Session = Depends(get_db)):
    """Capture an image from the ESP32-CAM, detect hand gestures, and trigger the corresponding action."""
    try:
        params = {"quality": "high", "flash": "off"}
        esp_url = build_esp32_url(params)
        response = requests.get(esp_url, timeout=10)

        if response.status_code != 200:
            return {"status": "Error", "message": "ESP32 connection failed"}

        filename = f"vision_esp_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        file_path = os.path.join(VISION_DIR, filename)
        with open(file_path, "wb") as f:
            f.write(response.content)

        ai_json_str = await analyze_gesture(file_path)
        ai_data = json.loads(ai_json_str)
        result = await execute_vision_logic(ai_data.get("intent"), ai_data.get("gesture"), db)
        return {**result, "saved_image": f"/files/vision/{filename}"}
    except Exception as e:
        return {"status": "Error", "message": str(e)}


@router.post("/command/text")
async def send_text_command(req: TextRequest, db: Session = Depends(get_db)):
    """Parse a natural-language text command with the LLM and execute device or camera actions."""
    user_text = req.text
    if not user_text:
        raise HTTPException(status_code=400, detail="Text is required")

    ai_command = await process_text_command(user_text)

    device = ai_command.get("device")
    action = ai_command.get("action")
    params = ai_command.get("params", {})

    execution_status = "Ignored"
    execution_message = "AI could not understand the command"

    # Case 1: Camera capture command
    if device == "camera" and action == "capture":
        try:
            esp_url = build_esp32_url(params)
            response = requests.get(esp_url, timeout=10)
            if response.status_code == 200:
                filename = f"user_capture_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
                file_path = os.path.join(GALLERY_DIR, filename)
                with open(file_path, "wb") as f:
                    f.write(response.content)
                execution_status = "Executed"
                execution_message = "Photo captured"
            else:
                execution_status = "Error"
        except Exception as e:
            execution_status = "Error"
            execution_message = str(e)

    # Case 2: IoT device control command
    elif device not in ["unknown", "error", "none", None]:
        if device == "all_lamps":
            targets = ["lamp_1", "lamp_2", "lamp_3"]
        elif device == "all_devices":
            targets = ["lamp_1", "lamp_2", "lamp_3", "flash"]
        else:
            targets = [device]

        success_count = 0

        for target_dev in targets:
            final_action = action
            if action == "toggle":
                current_state = device_states.get(target_dev, False)
                final_action = "off" if current_state else "on"

            result = await trigger_device(target_dev, final_action)
            if result["status"] in ("Executed", "Skipped"):
                success_count += 1

                # Log individual device states for group commands so startup state recovery stays accurate
                if len(targets) > 1:
                    individual_log = CommandLog(
                        user_text=f"{user_text} (Auto-Split)",
                        ai_device=target_dev,
                        ai_action=final_action,
                        status="Executed",
                    )
                    db.add(individual_log)

        if success_count > 0:
            execution_status = "Executed"
            execution_message = f"Command executed on {len(targets)} device(s)"

    # Persist top-level command entry for history display
    new_log = CommandLog(
        user_text=user_text,
        ai_device=device,
        ai_action=action,
        status=execution_status,
    )
    db.add(new_log)
    db.commit()
    db.refresh(new_log)

    return {
        "status": execution_status,
        "device": device,
        "action": action,
        "message": execution_message,
    }


@router.get("/devices/status")
async def devices_status():
    """Return the current ON/OFF state of all managed devices."""
    return await get_all_statuses()


@router.post("/command/voice")
async def send_voice_command(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Transcribe an uploaded voice recording and route it through the text command pipeline."""
    temp_filename = f"temp_{file.filename}"
    with open(temp_filename, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        transcribed_text = transcribe_audio_file(temp_filename)
        if not transcribed_text:
            return {"status": "Ignored", "message": "Audio unclear"}

        text_req = TextRequest(text=transcribed_text)
        result = await send_text_command(text_req, db)
        result["transcription"] = transcribed_text
        return result
    except Exception as e:
        return {"status": "error", "detail": str(e)}
    finally:
        if os.path.exists(temp_filename):
            os.remove(temp_filename)


@router.get("/history")
async def get_history(db: Session = Depends(get_db)):
    """Return the 10 most recent command logs."""
    return db.query(CommandLog).order_by(CommandLog.id.desc()).limit(10).all()


@router.post("/command/image")
async def send_image_command(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Analyze an uploaded image for hand gestures and execute the mapped IoT action."""
    filename = f"vision_upload_{uuid.uuid4().hex[:6]}.jpg"
    file_path = os.path.join(VISION_DIR, filename)

    with open(file_path, "wb") as buffer:
        buffer.write(await file.read())
        await file.seek(0)

    ai_json_str = await analyze_gesture(file_path)
    ai_data = json.loads(ai_json_str)

    result = await execute_vision_logic(ai_data.get("intent"), ai_data.get("gesture"), db)
    return {**result, "saved_image": f"/files/vision/{filename}"}


@router.get("/camera/latest")
async def get_latest_gallery_photo():
    """Return the URL of the most recently captured gallery photo."""
    try:
        if not os.path.exists(GALLERY_DIR):
            return {"url": None}
        files = os.listdir(GALLERY_DIR)
        if not files:
            return {"url": None}
        full_paths = [os.path.join(GALLERY_DIR, f) for f in files]
        latest_file = os.path.basename(max(full_paths, key=os.path.getctime))
        return {"url": f"/files/gallery/{latest_file}"}
    except Exception as e:
        return {"url": None, "error": str(e)}


@router.post("/camera/upload")
async def upload_from_esp32(file: UploadFile = File(...)):
    """Save an image uploaded directly by the ESP32-CAM to the gallery."""
    filename = f"cam_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    file_path = os.path.join(GALLERY_DIR, filename)

    with open(file_path, "wb") as buffer:
        buffer.write(await file.read())

    return {"status": "saved", "path": f"/files/gallery/{filename}"}


@router.get("/export/logs")
async def export_logs_json(db: Session = Depends(get_db)):
    """Export all command logs from the database as a downloadable JSON file."""
    logs = db.query(CommandLog).all()
    export_data = [
        {
            "log_id": log.id,
            "timestamp": log.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "cmd": log.user_text,
            "dev": log.ai_device,
            "status": log.status,
        }
        for log in logs
    ]
    file_path = os.path.join(UPLOAD_DIR, "system_full_logs.json")
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(export_data, f, ensure_ascii=False, indent=4)

    return FileResponse(path=file_path, filename="logs.json", media_type="application/json")


@router.delete("/history/clear")
async def clear_history(db: Session = Depends(get_db)):
    """Clear all command logs from the database and remove temporary preview images."""
    db.query(CommandLog).delete()
    db.commit()

    try:
        for filename in os.listdir(TEMP_DIR):
            os.remove(os.path.join(TEMP_DIR, filename))
    except Exception:
        pass

    return {"status": "success", "message": "Logs and temporary files cleared"}


@router.get("/camera/capture_only")
async def capture_only_esp32():
    """Fetch a low-latency preview frame from the ESP32-CAM without running AI analysis."""
    try:
        esp_url = f"http://{ESP32_IP}/get_picture?quality=20&flash=off"
        response = requests.get(esp_url, timeout=3)
        if response.status_code == 200:
            filename = f"preview_{datetime.now().strftime('%H%M%S')}.jpg"
            file_path = os.path.join(TEMP_DIR, filename)
            with open(file_path, "wb") as f:
                f.write(response.content)
            return {"url": f"/files/temp/{filename}", "status": "ok"}
        return {"status": "error"}
    except Exception:
        return {"status": "error"}