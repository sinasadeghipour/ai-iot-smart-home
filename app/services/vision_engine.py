import os
import base64
import json
from dotenv import load_dotenv
from huggingface_hub import InferenceClient  # Using the official Hugging Face client library

load_dotenv()
HF_TOKEN = os.getenv("HUGGINGFACE_API_KEY")
MODEL_ID = "Qwen/Qwen2.5-VL-7B-Instruct"

async def analyze_gesture(image_source):
    """
    Analyze hand gestures in an image using the official Hugging Face InferenceClient.
    """
    if not HF_TOKEN:
        print("❌ Error: HUGGINGFACE_API_KEY is missing")
        return json.dumps({"gesture": "Config Error", "intent": "none", "error": "No Token"})

    try:
        # --- 1. Prepare Image (Base64) ---
        file_content = None
        
        # Check whether the input is a file path or an uploaded file object
        if isinstance(image_source, str): 
            if not os.path.exists(image_source):
                return json.dumps({"gesture": "Error", "intent": "none", "error": "File not found"})
            with open(image_source, "rb") as f:
                file_content = f.read()
        else:
            await image_source.seek(0)
            file_content = await image_source.read()

        # Convert image bytes to Data URL format
        base64_image = base64.b64encode(file_content).decode('utf-8')
        image_url = f"data:image/jpeg;base64,{base64_image}"

        # --- 2. System Prompt ---
        system_prompt = """
        You are a Smart Home AI. Map the hand gesture to a command.
        Return ONLY JSON. No text.
        
        Rules:
- Fist (Closed hand) -> "master_on_lamps"
- Open Palm (Stop) -> "master_off"
- Index Finger (One) -> "toggle_lamp_1"
- V Sign (Two) -> "toggle_lamp_2"
- Three Fingers -> "toggle_lamp_3"
- Four Fingers -> "toggle_flash"
        
        Format: {"gesture": "name", "intent": "command_id"}
        Example: {"gesture": "Fist", "intent": "master_on_lamps"}
        If unclear: {"gesture": "none", "intent": "unknown"}
        """

        # --- 3. Send Request to Vision Model ---
        # Automatically connects to the official Hugging Face inference endpoint
        client = InferenceClient(api_key=HF_TOKEN)
        
        response = client.chat.completions.create(
            model=MODEL_ID,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": system_prompt},
                        {"type": "image_url", "image_url": {"url": image_url}}
                    ]
                }
            ],
            max_tokens=150,
            temperature=0.1
        )

        # --- 4. Parse Model Response ---
        content = response.choices[0].message.content
        
        # Strip markdown code fences if present
        content = content.replace("```json", "").replace("```", "").strip()
        
        # Validate JSON response
        try:
            json.loads(content)
            return content
        except:
            # Attempt to extract JSON object from raw text
            start = content.find('{')
            end = content.rfind('}') + 1
            if start != -1 and end != -1:
                return content[start:end]
            else:
                return json.dumps({"gesture": "Parse Error", "intent": "unknown", "raw": content})

    except Exception as e:
        print(f"❌ AI Error: {e}")
        # Return error details if the model request fails
        return json.dumps({"gesture": "Error", "intent": "none", "error": str(e)})