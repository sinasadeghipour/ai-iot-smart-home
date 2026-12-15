import os
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import endpoints
from app.db import models
from app.db.database import SessionLocal, engine
from app.db.models import CommandLog
from app.services.device_controller import set_initial_state

# Create database tables if they do not already exist
models.Base.metadata.create_all(bind=engine)


def restore_states_from_db() -> None:
    """Restore the last known ON/OFF state of each IoT device from database logs."""
    db = SessionLocal()
    try:
        devices_to_check = ["lamp_1", "lamp_2", "lamp_3", "flash"]
        print("\n📂 Reading database logs to restore device states...")

        for device in devices_to_check:
            # Retrieve the most recent successfully executed command for this device
            last_log = (
                db.query(CommandLog)
                .filter(
                    CommandLog.ai_device == device,
                    CommandLog.status == "Executed",
                )
                .order_by(CommandLog.id.desc())
                .first()
            )

            if last_log:
                if last_log.ai_action == "on":
                    set_initial_state(device, True)
                    print(f"✅ Restored {device}: ON")
                elif last_log.ai_action == "off":
                    set_initial_state(device, False)
                    print(f"✅ Restored {device}: OFF")
            else:
                print(f"⚪ No history for {device}, keeping default (OFF)")
    except Exception as e:
        print(f"⚠️ Error restoring states: {e}")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle application startup and shutdown lifecycle events."""
    # Restore persisted device states before accepting incoming requests
    restore_states_from_db()
    yield


app = FastAPI(
    title="IoT Smart Home Backend",
    version="1.1.0",
    description="FastAPI backend for an AI-powered IoT smart home with state persistence.",
    lifespan=lifespan,
)

# Allow cross-origin requests from the web dashboard and connected clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API endpoints
app.include_router(endpoints.router, prefix="/api")

# Ensure the uploads directory exists and serve static media files
os.makedirs("uploads", exist_ok=True)
app.mount("/files", StaticFiles(directory="uploads"), name="files")


@app.get("/")
async def read_root():
    """Serve the web control dashboard."""
    file_path = "index.html"
    if os.path.exists(file_path):
        return FileResponse(file_path)
    return {"error": f"File '{file_path}' not found. Please place it next to main.py."}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)