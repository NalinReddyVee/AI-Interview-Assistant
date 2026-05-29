import speech_recognition as sr
import threading
from ai_responder import get_ai_response_for_lookup


def quick_voice_lookup():
    """
    Quick lookup using user's microphone.
    Press Left Ctrl -> listen for ~3 seconds -> transcribe -> get answer
    """
    def run_lookup():
        recognizer = sr.Recognizer()
        recognizer.energy_threshold = 400  # More sensitive for close microphone
        
        try:
            with sr.Microphone() as source:
                print("\n🎤 Listening (3 sec)...")
                # Listen for up to 3 seconds
                audio = recognizer.listen(source, timeout=3.5, phrase_time_limit=3)
                
                # Transcribe
                print("⏳ Transcribing...")
                try:
                    keyword = recognizer.recognize_google(audio).strip()
                except sr.UnknownValueError:
                    print("❌ Didn't catch that. Try again.")
                    return
                
                if not keyword:
                    return

                print(f"🎯 {keyword}")
                print("📚 ")

                def callback(streamed_text):
                    print(streamed_text, end="", flush=True)

                get_ai_response_for_lookup(keyword, callback)
                print("\n")

        except sr.WaitTimeoutError:
            pass  # Silently skip if no audio
        except Exception as e:
            pass  # Silently skip on error
    
    # Run in background thread to not block main
    thread = threading.Thread(target=run_lookup, daemon=True)
    thread.start()
