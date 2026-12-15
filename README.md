# AI-Powered IoT Smart Home System

A multimodal smart-home automation platform integrating **FastAPI**, **SQLite (SQLAlchemy)**, **ESP32-CAM** hardware, a **Telegram Bot**, and a **bilingual (Persian/English) web dashboard**. Users can control home appliances and capture camera snapshots through **natural-language text**, **voice commands**, or **hand gestures**.

> **Note:** Live AI inference and hardware control require active API keys (Groq, Hugging Face, Telegram) and an ESP32-CAM on the local network. The dashboard also includes a **manual image upload** mode and virtual lamp states so the vision and backend pipelines can be tested without physical hardware.

---

## System Architecture

```text
[ Web Dashboard (HTML/JS) ] ──┐
                              ├──▶ [ FastAPI Backend (/api) ] ──▶ [ SQLite (CommandLog) ]
[ Telegram Bot (pyTelegram) ] ┘         │      │      │
                                        │      │      └──▶ [ ESP32-CAM HTTP Server (C++) ]
                                        │      │             ├── /get_picture
                                        │      │             └── /flash
                                        │      │
                                        │      └──▶ [ Groq API ]
                                        │             ├── Llama 3.3 70B (NLP Intent Extraction)
                                        │             └── Whisper Large v3 (Speech-to-Text)
                                        │
                                        └──▶ [ Hugging Face InferenceClient ]
                                                      └── Qwen2.5-VL-7B-Instruct (Gesture Vision)
```

---

## Key Features

- **Natural-Language Control (LLM):** Parses bilingual Persian and English requests via **Groq (`llama-3.3-70b-versatile`)** into structured JSON intents (`device`, `action`, and camera `params` such as quality, brightness, and contrast).
- **Voice Command Pipeline:** Records audio from the web panel, transcribes speech using **Groq Whisper (`whisper-large-v3`)**, and routes the transcription directly through the NLP command executor.
- **Vision & Hand-Gesture Recognition:** Captures frames from an **ESP32-CAM** (or uploaded images) and classifies hand gestures with **Qwen2.5-VL-7B-Instruct** via Hugging Face Inference API.
- **State Persistence & Smart Guard:** Logs every command in **SQLite** via SQLAlchemy, restores the last known `ON/OFF` state of all devices automatically on server startup (`lifespan`), and skips redundant commands when a device is already in the requested state.
- **Bilingual Web Dashboard (`index.html`):** Supports Persian (RTL) and English (LTR), Light/Dark theme toggle, real-time status polling, voice recording, 3-panel camera view (Analysis, Preview, Gallery), manual image upload, and JSON log export.
- **Interactive Telegram Bot (`bot.py`):** Provides inline keyboards in Persian and English for single/group device control, status checks, fetching the latest camera snapshot, and triggering vision AI by sending photos directly in chat.
- **ESP32-CAM Firmware (`esp32_cam.ino`):** Lightweight C++ HTTP server handling dynamic sensor settings (`quality`, `brightness`, `contrast`, `flash`) and GPIO 4 flash LED control.

---

## Hand Gesture Mapping

| Hand Gesture | Mapped Intent | Action |
| :--- | :--- | :--- |
| **Fist (Closed Hand)** | `master_on_lamps` | Turn ON all lamps (`lamp_1`, `lamp_2`, `lamp_3`) |
| **Open Palm (Stop)** | `master_off` | Turn OFF all lamps and flasher |
| **Index Finger (1)** | `toggle_lamp_1` | Toggle Kitchen lamp |
| **V Sign (2)** | `toggle_lamp_2` | Toggle Living Room lamp |
| **Three Fingers (3)** | `toggle_lamp_3` | Toggle Bedroom lamp |
| **Four Fingers (4)** | `toggle_flash` | Toggle ESP32 onboard flash LED |

---

## API Endpoints Overview

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the web control dashboard (`index.html`) |
| `POST` | `/api/command/text` | Parses and executes a natural-language text command |
| `POST` | `/api/command/voice` | Transcribes an audio file and executes the resulting command |
| `POST` | `/api/command/image` | Runs gesture recognition on an uploaded image |
| `POST` | `/api/command/vision/esp32` | Captures a frame from ESP32-CAM and runs gesture recognition |
| `GET` | `/api/devices/status` | Returns live `ON/OFF` status of all devices |
| `GET` | `/api/camera/capture_only` | Fetches a preview snapshot from ESP32-CAM without AI analysis |
| `GET` | `/api/camera/latest` | Returns the most recent image saved in the gallery |
| `GET` | `/api/history` | Retrieves the 10 most recent command logs |
| `GET` | `/api/export/logs` | Exports full command history as a downloadable JSON file |
| `DELETE` | `/api/history/clear` | Clears database logs and temporary preview images |

---

## Project Structure

```text
├── app/
│   ├── api/
│   │   └── endpoints.py          # FastAPI routes for text, voice, vision, camera, and logs
│   ├── db/
│   │   ├── database.py           # SQLite engine & SQLAlchemy session setup
│   │   └── models.py             # CommandLog ORM model
│   └── services/
│       ├── device_controller.py  # In-memory device states & ESP32 HTTP dispatch
│       ├── llm_engine.py         # Groq Llama 3.3 bilingual intent parser
│       ├── vision_engine.py      # Qwen2.5-VL hand-gesture analyzer
│       └── voice_engine.py       # Groq Whisper speech-to-text service
├── main.py                       # FastAPI entry point & startup state recovery
├── bot.py                        # Bilingual Telegram bot interface
├── index.html                    # Responsive web control panel
├── esp32_cam.ino                 # ESP32-CAM Arduino HTTP server firmware
├── requirements.txt              # Python dependencies
└── .env.example                  # Environment variables template
```

---

## Setup & Installation

### 1. Clone & Install Dependencies

```bash
git clone [https://github.com/sinasadeghipour/ai-iot-smart-home.git](https://github.com/sinasadeghipour/ai-iot-smart-home.git)
cd ai-iot-smart-home
python -m venv venv
# Windows: venv\Scripts\activate | Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env` and fill in your API keys and local ESP32 IP:

```bash
cp .env.example .env
```

```env
GROQ_API_KEY="your_groq_api_key_here"
HUGGINGFACE_API_KEY="your_huggingface_api_key_here"
TELEGRAM_BOT_TOKEN="your_telegram_bot_token_here"
ESP32_IP="192.168.1.100"
```

### 3. Flash ESP32-CAM Firmware *(Optional)*

1. Open `esp32_cam.ino` in the **Arduino IDE**.
2. Set your `ssid` and `password`, select **AI Thinker ESP32-CAM**, and upload.
3. Copy the IP printed in Serial Monitor into `ESP32_IP` inside `.env`.

### 4. Run Backend & Telegram Bot

Start the FastAPI server:

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Open `http://127.0.0.1:8000` in your browser for the dashboard (or `/docs` for Swagger UI).  
In a second terminal, start the Telegram bot:

```bash
python bot.py
```
