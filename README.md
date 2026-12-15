# AI-Powered IoT Smart Home System

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![ESP32-CAM](https://img.shields.io/badge/ESP32--CAM-E7352C?style=flat-square&logo=espressif&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-Llama_3.3_%26_Whisper-F55036?style=flat-square)
![HuggingFace](https://img.shields.io/badge/Qwen2.5--VL-Vision_AI-FFD21E?style=flat-square&logo=huggingface&logoColor=black)
![Telegram](https://img.shields.io/badge/Telegram_Bot-26A5E4?style=flat-square&logo=telegram&logoColor=white)

A multimodal **AI + IoT Smart Home** platform built for the **Fundamentals of IoT** course at the **University of Isfahan** (supervised by Dr. Bahlouli). The system bridges an **ESP32-CAM** edge node, a **FastAPI + SQLAlchemy** orchestration backend, cloud **LLM / Speech / Vision** models, a **real-time bilingual web dashboard**, and an interactive **Telegram Bot**—enabling control of home appliances and camera optics via **natural-language text**, **voice commands**, or **hand gestures**.

> **Runtime Note:** Live AI inference and physical flash/camera control require active API keys (Groq, Hugging Face, Telegram) and an ESP32-CAM on the local network. The web panel also includes a **Manual Image Upload** mode and virtual lamp states so the full backend and vision pipelines can be tested without hardware.

---

## Live Demo & Screenshots

### Web Dashboard & Hand-Gesture Vision Control

| Dark-Mode Web Dashboard (EN / FA) | Hand-Gesture Vision (`Open Palm` → `master_off`) |
| :---: | :---: |
| ![Web Dashboard](assets/dashboard.png) | ![Gesture Recognition Demo](assets/gesture-demo.png) |

### Real-Time Sync: Web Dashboard ↔ Bilingual Telegram Bot

| Persian Bot Menu (`/start`) | English Language Switch |
| :---: | :---: |
| ![Telegram Persian Menu](assets/telegram-sync/1.png) | ![Telegram English Menu](assets/telegram-sync/3.png) |

| Live Appliance Control Sync (Lamps ON) | Gallery Photo Sync |
| :---: | :---: |
| ![Live Control Sync](assets/telegram-sync/2.png) | ![Gallery Photo Sync](assets/telegram-sync/4.png) |

## System Architecture

The **ESP32-CAM** acts as a lightweight HTTP/REST **Edge Node**, while the **FastAPI** server orchestrates AI inference, state persistence, media storage, and bidirectional client synchronization.

```text
┌──────────────────────────────┐        ┌───────────────────────────────────────────────┐
│  Web Dashboard (Vanilla JS)  │        │          Cloud AI Services                    │
│  • Event-driven fetch/async  │        │  • Groq Llama 3.3 70B  (NLP Intent & Params)  │
│  • 3s real-time polling      ├───┐    │  • Groq Whisper v3     (Speech-to-Text)       │
│  • MediaRecorder (webm)      │   │    │  • Qwen2.5-VL-7B       (Hand Gesture Vision)  │
└──────────────────────────────┘   │    └───────────────────────▲───────────────────────┘
                                   ▼                            │
                         ┌──────────────────┐                   │
                         │  FastAPI Backend │───────────────────┘
                         │     (/api)       │
                         └───────┬──┬───────┘
┌──────────────────────────────┐ │  │   ┌───────────────────────────────────────────────┐
│  Telegram Bot (pyTelegram)   │ │  ├──▶│  SQLite + SQLAlchemy (CommandLog Persistence) │
│  • Bilingual inline menus    ├─┘  │   │  • Auto state recovery on startup (lifespan)  │
│  • Photo-to-Vision trigger   │    │   └───────────────────────────────────────────────┘
└──────────────────────────────┘    │   ┌───────────────────────────────────────────────┐
                                    └──▶│  ESP32-CAM Edge Node (C++ HTTP Server)        │
                                        │  • GET /get_picture?quality&flash&brightness  │
                                        │  • GET /flash?state=0|1 (GPIO 4 LED)          │
                                        └───────────────────────────────────────────────┘
```

---

## Key Features & Engineering Highlights

### 1. Multimodal AI Pipeline
- **Bilingual NLP Intent & Optical Parameter Extraction (`llm_engine.py`):** Uses **Groq (`llama-3.3-70b-versatile`)** at `temperature=0` with a structured system prompt to translate natural Persian and English commands into deterministic JSON—supporting room-to-device mapping, group commands, and compound camera requests (e.g., *"Take a high-quality bright photo"* → `{"device": "camera", "action": "capture", "params": {"quality": "high", "brightness": 2, "contrast": 0}}`).
- **Voice Command Processing (`voice_engine.py`):** Captures browser microphone input via the **MediaRecorder API** (`audio/webm` Blob sent via `FormData`), transcribes speech through **Groq Whisper (`whisper-large-v3`)**, and routes the transcription seamlessly into the NLP text pipeline.
- **Hand-Gesture Vision Control (`vision_engine.py`):** Encodes captured or uploaded frames as Base64 Data URLs and invokes **Qwen2.5-VL-7B-Instruct** via the official Hugging Face `InferenceClient` to map hand gestures directly to smart-home intents.

### 2. Hardware Edge Integration & 3-Stage Media Pipeline
- **ESP32-CAM HTTP Server (`esp32_cam.ino`):** Exposes `/get_picture` (dynamically configuring `set_quality`, `set_brightness`, `set_contrast`, and optional flash sync) and `/flash` (direct GPIO 4 LED toggle), flushing stale frame buffers before returning fresh JPEG streams.
- **Structured Media Routing:** Binary JPEG responses are stored with unique timestamps across three purpose-built directories:
  - `uploads/gallery/` — High-resolution photos captured on explicit user request.
  - `uploads/vision/` — Frames analyzed by Qwen2.5-VL for gesture control.
  - `uploads/temp/` — Fast, zero-AI-cost preview snapshots used to align camera angles before running inference.

### 3. State Persistence, Smart Guard & Real-Time Sync
- **Crash & Power-Loss Recovery (`main.py`):** Every command is logged in **SQLite** via SQLAlchemy (`CommandLog`). Group actions are auto-split into individual device entries so FastAPI's `lifespan` hook restores the exact last known `ON/OFF` state of `lamp_1`, `lamp_2`, `lamp_3`, and `flash` on restart.
- **Redundant-Command Guard (`device_controller.py`):** Checks in-memory `device_states` before dispatching HTTP requests to avoid redundant hardware calls when a device is already in the target state.
- **Cross-Client Real-Time Frontend (`index.html`):** Built in pure **HTML5 / CSS3 / Vanilla JS** with non-blocking `async/await` `fetch` calls, a **3-second background polling loop** (`/api/devices/status`) that keeps the web UI instantly synchronized with Telegram Bot or Vision changes, Light/Dark themes, RTL/LTR bilingual switching (FA/EN), JSON log export, and history reset.
- **Bilingual Telegram Bot (`bot.py`):** Inline keyboard menus in Persian and English for toggling individual/group devices, checking global status, fetching the latest gallery capture, and triggering gesture recognition by sending any photo directly in chat.

---

## Supported Commands & Gesture Mapping

### Natural-Language Device Mapping (Examples)

| User Command (English / Persian) | Parsed Device | Parsed Action |
| :--- | :--- | :--- |
| *"Turn on the kitchen light"* / *"لامپ آشپزخونه رو روشن کن"* | `lamp_1` | `on` |
| *"Turn off the living room"* / *"چراغ سالن رو خاموش کن"* | `lamp_2` | `off` |
| *"Toggle bedroom light"* / *"وضعیت اتاق خواب رو عوض کن"* | `lamp_3` | `toggle` |
| *"Turn on all lamps"* / *"همه لامپ‌ها رو روشن کن"* | `all_lamps` | `on` |
| *"Turn off everything"* / *"کل خونه رو خاموش کن"* | `all_devices` | `off` |
| *"Take a high quality photo"* / *"یه عکس با کیفیت بالا بگیر"* | `camera` | `capture` (`quality: high`) |

### Hand Gesture Mapping (`Qwen2.5-VL`)

| Hand Gesture | Mapped Intent | Action |
| :--- | :--- | :--- |
| **Fist (Closed Hand)** | `master_on_lamps` | Turn ON all lamps (`lamp_1`, `lamp_2`, `lamp_3`) |
| **Open Palm (Stop)** | `master_off` | Turn OFF all lamps and flasher |
| **Index Finger (1)** | `toggle_lamp_1` | Toggle Kitchen lamp |
| **V Sign (2)** | `toggle_lamp_2` | Toggle Living Room lamp |
| **Three Fingers (3)** | `toggle_lamp_3` | Toggle Bedroom lamp |
| **Four Fingers (4)** | `toggle_flash` | Toggle ESP32 onboard flash LED |

---

## API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the bilingual web control dashboard (`index.html`) |
| `POST` | `/api/command/text` | Parses and executes a natural-language text command |
| `POST` | `/api/command/voice` | Transcribes uploaded audio (`webm`/`wav`) and executes the command |
| `POST` | `/api/command/image` | Runs gesture recognition on an uploaded image (Web or Telegram) |
| `POST` | `/api/command/vision/esp32` | Captures a frame from ESP32-CAM and triggers gesture recognition |
| `GET` | `/api/devices/status` | Returns real-time `ON/OFF` status of all devices (polled every 3s) |
| `GET` | `/api/camera/capture_only` | Takes a quick preview snapshot from ESP32-CAM without AI cost |
| `GET` | `/api/camera/latest` | Returns the URL of the latest photo saved in `uploads/gallery/` |
| `POST` | `/api/camera/upload` | Accepts direct image uploads from ESP32-CAM |
| `GET` | `/api/history` | Retrieves the 10 most recent command logs |
| `GET` | `/api/export/logs` | Exports full command history as a downloadable `logs.json` file |
| `DELETE` | `/api/history/clear` | Clears database logs and removes temporary preview images |

---

## Project Structure

```text
├── app/
│   ├── api/
│   │   └── endpoints.py          # FastAPI routes for text, voice, vision, camera, and logs
│   ├── db/
│   │   ├── database.py           # SQLite engine & SQLAlchemy session dependency
│   │   └── models.py             # CommandLog ORM schema
│   └── services/
│       ├── device_controller.py  # Hardware abstraction layer, state guard & ESP32 HTTP client
│       ├── llm_engine.py         # Groq Llama 3.3 bilingual NLP command parser
│       ├── vision_engine.py      # Qwen2.5-VL-7B hand-gesture recognition service
│       └── voice_engine.py       # Groq Whisper Large v3 speech-to-text service
├── assets/                       # Demo screenshots (dashboard, gesture vision & telegram-sync/)
├── main.py                       # FastAPI entry point, static mounts & startup state recovery
├── bot.py                        # Bilingual Telegram bot interface
├── index.html                    # Responsive bilingual web dashboard (HTML5/CSS3/Vanilla JS)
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

Copy `.env.example` to `.env` and set your keys and ESP32-CAM local IP:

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
2. Set your Wi-Fi `ssid` and `password`, select **AI Thinker ESP32-CAM**, and flash the board.
3. Read the assigned local IP from the Serial Monitor and place it in `ESP32_IP` inside `.env`.

### 4. Run Backend Server & Telegram Bot

Start the FastAPI backend:

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Open `http://127.0.0.1:8000` in your browser for the dashboard (or `http://127.0.0.1:8000/docs` for interactive Swagger API docs).  
In a second terminal, launch the Telegram bot:

```bash
python bot.py
```

---

## Academic Context

Developed as the final project for **Fundamentals of IoT** at the **University of Isfahan** (supervised by **Dr. Bahlouli**).
