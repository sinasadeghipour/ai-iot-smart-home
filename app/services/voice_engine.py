import os
from groq import Groq

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def transcribe_audio_file(file_path: str):
    """
    Transcribe an audio file to text using Whisper on Groq.
    """
    try:
        print(f"🎙️ Sending audio to Groq Whisper: {file_path}")
        
        # Open the audio file
        with open(file_path, "rb") as file:
            # Send audio to Groq Whisper API
            transcription = client.audio.transcriptions.create(
                file=(file_path, file.read()), # Audio file
                model="whisper-large-v3",      # Whisper Large v3 model
                response_format="json",        # JSON response format
                language="fa",                 # Focus on Persian (optional, improves accuracy)
                temperature=0.0                # Deterministic output for high accuracy
            )
        
        text = transcription.text
        print(f"✅ Transcribed Text: {text}")
        return text

    except Exception as e:
        print(f"❌ Voice Error (Groq): {e}")
        return None