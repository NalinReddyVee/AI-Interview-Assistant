import time
from listen_and_transcribe_from_vb_audio import start_continuous_listening
from quick_mic_lookup import quick_voice_lookup
from screen_reader import read_screen_text
from screen_reader_multi import capture_screen_text
from ai_responder import is_screen_question, is_question, get_ai_response, get_screen_only_response, extract_clean_problem
from speak_output import speak
import threading
from config import POLLING_INTERVAL
import keyboard 
import sys

# Global flags
audio_enabled = True
screen_enabled = False  # Start with screen reading disabled
conversation_context = []
MAX_CONTEXT_LINES = 4
last_screen = ""
stop_audio_listener = None  # Placeholder for audio stop function

def handle_transcribed_text(text):
    global conversation_context
    if not audio_enabled:
        return
    try:
        # text = recognizer.recognize_google(audio)
        # print(f"\n🗣️ Heard: {text}")

        if not text.strip():
            return

        # 🧠 Add to rolling context buffer
        conversation_context.append(text.strip())
        conversation_context = conversation_context[-MAX_CONTEXT_LINES:]  # Keep last N
        latest_question = conversation_context[-1]  # Last question asked
        full_context = "\n".join(conversation_context)

        # ❓ Use full context to decide if it's a question
        if is_question(full_context):
            print("\n ❓ Detected as question.")
            # screen_text = capture_screen_text()  # Use the multi-monitor capture function
            # print(f"🖥️ Screen Text Uncleaned: {screen_text}")
            # cleaned_text = extract_clean_problem(screen_text) # preprocessing step using GPT itself, to remove noise
            # screen_text = ""  # optionally keep this blank for now
            # print(f"🖥️ Screen Text: {cleaned_text}")
            print(f"🤖 AI Response:")
            answer = get_ai_response(full_context, latest_question, "", stream_callback)
            # speak(answer)
        else:
            print("💬 Not a question. Ignoring.")

    except Exception as e:
        print(f"⚠️ Error: {e}")

def stream_callback(delta):
    """Append new tokens only."""
    sys.stdout.write(delta)
    sys.stdout.flush()


def poll_screen_for_questions(): # Two-Step Prompting Pipeline
    global last_screen
    while True:
        if not screen_enabled:
            time.sleep(1)
            continue
        # screen_text = read_screen_text() # Use this for Primary Monitor
        screen_text = capture_screen_text()  # Use the multi-monitor capture function
        isScreenHasQ = is_screen_question(screen_text)
        print(f"🖥️ Is Screen Question: {isScreenHasQ}")
        if screen_text and isScreenHasQ and screen_text != last_screen:
            cleaned_text = extract_clean_problem(screen_text) # preprocessing step using GPT itself, to remove noise
            if is_screen_question(cleaned_text):
                answer = get_screen_only_response(cleaned_text)
                # speak(answer)  # or print it
                print(f"🖥️ Screen Question Detected: {cleaned_text}")
                print(f"🤖 AI Response: {answer}")
            last_screen = cleaned_text
        time.sleep(POLLING_INTERVAL)  # Check every 5 minutes


def monitor_hotkeys():
    global audio_enabled, screen_enabled, stop_audio_listener

    def toggle_audio():
        global audio_enabled, stop_audio_listener
        audio_enabled = not audio_enabled
        if audio_enabled:
            print("🎙️ Audio Listening: ON")
            stop_audio_listener = start_continuous_listening(handle_transcribed_text)
        else:
            print("🔇 Audio Listening: OFF")
            if stop_audio_listener:
                stop_audio_listener()

    def toggle_screen():
        global screen_enabled
        screen_enabled = not screen_enabled
        state = "ON" if screen_enabled else "OFF"
        print(f"🖥️ Screen Reader: {state}")

    keyboard.add_hotkey("ctrl+alt+a", toggle_audio)
    keyboard.add_hotkey("ctrl+alt+s", toggle_screen)
    keyboard.add_hotkey("ctrl+alt+.", quick_voice_lookup)

    print("🎛️ Hotkeys:")
    print("  🔁 Toggle Audio Listening  → Ctrl + Alt + A")
    print("  🔁 Toggle Screen Reading   → Ctrl + Alt + S")
    print("  🔍 Quick Voice Lookup      → Ctrl + .")

    keyboard.wait()  # Keep thread alive

if __name__ == "__main__":
    # Start audio listener
    stop = start_continuous_listening(handle_transcribed_text)

    # Start screen polling in background thread
    screen_thread = threading.Thread(target=poll_screen_for_questions, daemon=True)
    screen_thread.start()

    hotkey_thread = threading.Thread(target=monitor_hotkeys, daemon=True)
    hotkey_thread.start()


    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        if stop_audio_listener:
            stop_audio_listener()
        print("👋 Stopped.")
