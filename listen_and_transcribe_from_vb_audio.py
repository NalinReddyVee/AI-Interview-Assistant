import speech_recognition as sr
import threading
import queue
import time
import warnings

# Suppress FP16 warning from Whisper on CPU
warnings.filterwarnings('ignore', message='.*FP16 is not supported on CPU.*')

r = sr.Recognizer()
r.energy_threshold = 500        # Higher = filter background noise better
r.pause_threshold = 1.0         # Wait for 1 second of silence before stopping (was 0.5, was too aggressive)
r.phrase_time_limit = None      # No limit on phrase duration - let user speak as long as needed
r.dynamic_energy_threshold = True
r.non_speaking_duration = 0.5   # Require longer silence to consider speech ended

# Try to load Whisper for faster local transcription
WHISPER_AVAILABLE = False
try:
    import whisper
    import_model = whisper.load_model("base")  # 140MB model
    WHISPER_AVAILABLE = True
except ImportError:
    pass  # Use Google API as fallback
except Exception:
    pass  # Use Google API as fallback

audio_queue = queue.Queue()

def find_vb_audio_device():
    for index, name in enumerate(sr.Microphone.list_microphone_names()):
        if "VB-Audio" in name or "Cable Input" in name:
            return index
    return None

def listen_loop(mic):
    try:
        while True:
            with mic as source:
                try:
                    audio = r.listen(source, timeout=None)
                    audio_queue.put(audio)
                except Exception:
                    pass
    except Exception:
        pass

def process_audio_queue(callback):
    while True:
        audio = audio_queue.get()
        if audio is None:
            continue
        try:
            # Try Whisper first (faster, offline)
            if WHISPER_AVAILABLE:
                try:
                    import tempfile
                    import os
                    # Save audio to temp file using get_wav_data()
                    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                        temp_file = f.name
                        # AudioData.get_wav_data() returns WAV bytes
                        f.write(audio.get_wav_data())
                    
                    # Transcribe with Whisper
                    result = import_model.transcribe(temp_file, language="en")
                    text = result["text"].strip()
                    
                    # Cleanup
                    try:
                        os.remove(temp_file)
                    except:
                        pass
                except Exception:
                    # Fallback to Google if Whisper fails
                    text = r.recognize_google(audio)
            else:
                # Use Google API
                text = r.recognize_google(audio)
            
            if text:
                callback(text)
        except sr.UnknownValueError:
            pass  # Silently ignore unintelligible audio
        except Exception:
            pass  # Silently continue on error

def start_continuous_listening(callback):
    device_index = find_vb_audio_device()

    if device_index is None:
        print("❌ VB-Audio Cable not found.")
        return

    mic = sr.Microphone(
        device_index=device_index
    )

    # IMPORTANT FIX:
    # Calibrate BEFORE starting listener thread
    try:
        print("Calibrating microphone...")

        with mic as source:
            r.adjust_for_ambient_noise(
                source,
                duration=1.0
            )

        print("✓ Calibration complete")

    except Exception as e:
        print(f"Calibration failed: {e}")

    # Start listener
    threading.Thread(
        target=listen_loop,
        args=(mic,),
        daemon=True
    ).start()

    # Start processor
    threading.Thread(
        target=process_audio_queue,
        args=(callback,),
        daemon=True
    ).start()

    print("✓ Continuous listening started")