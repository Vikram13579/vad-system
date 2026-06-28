import os
import numpy as np
import noisereduce as nr
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import webrtcvad
from faster_whisper import WhisperModel

app = FastAPI(title="Voice Streaming & Transcription Engine")

# Allow all origins (Resolves potential frontend CORS issues)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 1. Initialize Engines ---
VAD_MODE = int(os.getenv("VAD_MODE", 3))
vad = webrtcvad.Vad(VAD_MODE)

print("Loading Whisper AI Model (This takes a moment on startup)...")
# 'tiny.en' or 'base.en' are best for low-latency real-time CPU execution
# Use 'int8' compute type to save RAM and drastically speed up inference
whisper_model = WhisperModel("tiny.en", device="cpu", compute_type="int8")
print("Whisper Model Loaded Successfully.")

SAMPLE_RATE = 16000
FRAME_DURATION_MS = 30
EXPECTED_FRAME_BYTES = int(SAMPLE_RATE * FRAME_DURATION_MS / 1000) * 2

# Hangover configuration: 500ms of silence required to flush the buffer
HANGOVER_FRAMES = int(500 / FRAME_DURATION_MS)

@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.websocket("/ws/vad")
async def vad_stream(websocket: WebSocket):
    await websocket.accept()
    print("Java Client connected to processing pipeline.")
    
    # State variables for the "Buffer and Flush" pattern
    audio_buffer = bytearray()
    silence_counter = 0
    is_recording = False

    try:
        while True:
            data = await websocket.receive_bytes()
            
            if len(data) != EXPECTED_FRAME_BYTES:
                continue
            
            # Step 1: Detect Speech in current micro-frame
            is_speech = vad.is_speech(data, SAMPLE_RATE)
            
            if is_speech:
                # Start or continue recording
                is_recording = True
                silence_counter = 0
                audio_buffer.extend(data)
                
            elif is_recording:
                # VAD detected silence, but we are currently recording.
                # Keep appending audio to capture natural pauses.
                audio_buffer.extend(data)
                silence_counter += 1
                
                # Step 2: Flush if silence duration exceeds our hangover threshold
                if silence_counter > HANGOVER_FRAMES:
                    print(f"Captured complete sentence. Processing {len(audio_buffer)} bytes...")
                    
                    # Convert raw 16-bit PCM bytes to a Numpy Float32 array for ML processing
                    raw_audio_np = np.frombuffer(audio_buffer, dtype=np.int16).astype(np.float32) / 32768.0
                    
                    # Ensure the clip isn't too short (ignore random coughs/clicks < 0.5 seconds)
                    if len(raw_audio_np) > (SAMPLE_RATE * 0.5):
                        
                        # Step 3: Denoise the audio chunk
                        # Spectral gating removes background hums, whistles, and static
                        clean_audio_np = nr.reduce_noise(y=raw_audio_np, sr=SAMPLE_RATE, prop_decrease=0.8)
                        
                        # Step 4: Transcribe the cleaned audio using Whisper
                        segments, info = whisper_model.transcribe(clean_audio_np, beam_size=5)
                        
                        # Compile the final text string
                        transcription = " ".join([segment.text for segment in segments]).strip()
                        
                        if transcription:
                            print(f"PRINTING SPEECH: {transcription}")
                            # Send final text payload back to Java
                            await websocket.send_json({"type": "transcription", "text": transcription})
                    
                    # Reset the state for the next sentence
                    audio_buffer.clear()
                    is_recording = False
                    silence_counter = 0
            
    except WebSocketDisconnect:
        print("Client disconnected normally.")
    except Exception as e:
        print(f"Error in streaming pipeline: {e}")