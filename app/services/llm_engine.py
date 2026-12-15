import json
import os

from dotenv import load_dotenv
from groq import AsyncGroq

load_dotenv()

client = AsyncGroq(
    api_key=os.environ.get("GROQ_API_KEY"),
)

# System prompt for bilingual (Persian/English) natural-language intent extraction
SYSTEM_PROMPT = """
You are an intelligent home assistant backend. Your job is to extract structured commands from user requests (Persian or English).

Output Format: JSON only. No explanation.
Keys:
- "device": "lamp_1", "lamp_2", "lamp_3", "flash", "camera", "all_lamps", "all_devices", or "unknown".
- "action": "on", "off", "toggle", "capture", or "none".
- "params": A dictionary of settings (only for camera).
  - "quality": "low", "medium", "high" (default: "medium")
  - "brightness": integer between -2 and 2 (default: 0)
  - "contrast": integer between -2 and 2 (default: 0)

Mapping Rules (Memory):
1. Kitchen (آشپزخانه، مطبخ) -> device: "lamp_1"
2. Living Room/Hall (پذیرایی، سالن، هال، نشیمن) -> device: "lamp_2"
3. Bedroom (اتاق خواب، اتاق) -> device: "lamp_3"
4. Camera (عکس، تصویر، سلفی) -> device: "camera"
5. All Lamps (همه لامپ ها، روشنایی ها، چراغ ها) -> device: "all_lamps"
6. All Devices (همه چیز، کل خونه، تمام دستگاه ها) -> device: "all_devices"

Rules:
- If user mentions a room name, map it to the correct lamp device.
- If user says "toggle", "switch", "change" (تغییر بده، معکوس کن، تاگل) -> action: "toggle".
- If user mentions "photo", "picture", "camera", "selfie" -> device: "camera", action: "capture".
  - Extract "Quality" if mentioned (e.g., "high quality", "کیفیت بالا" -> "high").
  - Extract "Brightness" if mentioned (e.g., "bright", "روشنایی زیاد" -> 2).
  - If NOT mentioned, use defaults: {"quality": "medium", "brightness": 0, "contrast": 0}.

Examples:
User: "لامپ آشپزخونه رو روشن کن"
JSON: {"device": "lamp_1", "action": "on", "params": {}}

User: "چراغ سالن رو خاموش کن"
JSON: {"device": "lamp_2", "action": "off", "params": {}}

User: "همه لامپ ها رو روشن کن"
JSON: {"device": "all_lamps", "action": "on", "params": {}}

User: "کل خونه رو خاموش کن"
JSON: {"device": "all_devices", "action": "off", "params": {}}

User: "وضعیت اتاق خواب رو عوض کن"
JSON: {"device": "lamp_3", "action": "toggle", "params": {}}

User: "یه عکس با کیفیت بالا بگیر"
JSON: {"device": "camera", "action": "capture", "params": {"quality": "high", "brightness": 0, "contrast": 0}}
"""


async def process_text_command(user_text: str) -> dict:
    """Send a user text command to the LLM and parse the structured JSON response."""
    try:
        chat_completion = await client.chat.completions.create(
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_text},
            ],
            model="llama-3.3-70b-versatile",
            temperature=0,  # Deterministic output for reliable JSON parsing
        )

        response_content = chat_completion.choices[0].message.content.strip()

        # Strip optional markdown code fences returned by the model
        if response_content.startswith("```"):
            response_content = (
                response_content.replace("```json", "").replace("```", "").strip()
            )

        return json.loads(response_content)

    except Exception as e:
        print(f"AI Error: {e}")
        return {"device": "error", "action": "none", "details": str(e)}