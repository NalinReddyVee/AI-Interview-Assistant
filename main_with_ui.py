import sys
import time
import threading
import keyboard
import logging

from PyQt5.QtWidgets import QApplication
from ui import FloatingUI
from listen_and_transcribe_from_vb_audio import start_continuous_listening
from screen_reader_multi import capture_screen_text
from ai_responder import (
    is_screen_question,
    is_question,
    get_ai_response,
    get_screen_only_response,
    extract_clean_problem,
)
from config import POLLING_INTERVAL

# Global state
audio_enabled = True
screen_enabled = False
conversation_context = []
MAX_CONTEXT_LINES = 5
last_screen = ""
stop_audio_listener = None
ui_instance = None


def handle_transcribed_text(text):
    global conversation_context
    if not audio_enabled or not text.strip():
        return

    conversation_context.append(text.strip())
    conversation_context[:] = conversation_context[-MAX_CONTEXT_LINES:]
    latest_question = conversation_context[-1]
    full_context = "\n".join(conversation_context)

    if is_question(full_context):
        log_and_ui("❓ <b>Detected as question.</b>")

        if ui_instance:
            ui_instance.append_signal.emit("::start_response::")  # custom signal trigger

        def stream_callback(partial_text):
            if ui_instance:
                ui_instance.append_signal.emit(partial_text)

        threading.Thread(
            target=lambda: get_ai_response(full_context, latest_question, "", stream_callback),
            daemon=True
        ).start()
    else:
        log_and_ui("💬 Not a question. Ignoring.")


def poll_screen_for_questions():
    global last_screen
    while True:
        if not screen_enabled:
            time.sleep(1)
            continue

        log_and_ui("🖥️ Polling screen for questions...")
        screen_text = capture_screen_text()
        if screen_text and screen_text != last_screen:
            cleaned_text = extract_clean_problem(screen_text)
            if is_screen_question(cleaned_text):
                answer = get_screen_only_response(cleaned_text)
                log_and_ui(f"<b>🖥️ Screen Question Detected:</b><br>{cleaned_text}")
                log_and_ui(f"<b>🤖 AI Response:</b><br>{answer}")
            last_screen = cleaned_text
        time.sleep(POLLING_INTERVAL)


def log_and_ui(message):
    logging.info(message)
    if ui_instance:
        ui_instance.append_signal.emit(message)


def monitor_hotkeys():
    global audio_enabled, screen_enabled, stop_audio_listener

    def toggle_audio():
        global audio_enabled, stop_audio_listener
        audio_enabled = not audio_enabled
        if audio_enabled:
            log_and_ui("🎙️ Audio Listening: ON")
            stop_audio_listener = start_continuous_listening(handle_transcribed_text)
        else:
            log_and_ui("🔇 Audio Listening: OFF")
            if stop_audio_listener:
                stop_audio_listener()

    def toggle_screen():
        global screen_enabled
        screen_enabled = not screen_enabled
        log_and_ui(f"🖥️ Screen Reader: {'ON' if screen_enabled else 'OFF'}")

    keyboard.add_hotkey("ctrl+alt+a", toggle_audio)
    keyboard.add_hotkey("ctrl+alt+s", toggle_screen)
    keyboard.wait()


if __name__ == "__main__":
    logging.basicConfig(
        filename="ai_output.log",
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        encoding="utf-8",
    )

    # Start background processes
    threading.Thread(target=poll_screen_for_questions, daemon=True).start()
    threading.Thread(target=monitor_hotkeys, daemon=True).start()
    stop_audio_listener = start_continuous_listening(handle_transcribed_text)

    # Start UI (main thread)
    app = QApplication(sys.argv)
    ui_instance = FloatingUI(
        toggle_audio_callback=lambda: keyboard.send("ctrl+alt+a"),
        toggle_screen_callback=lambda: keyboard.send("ctrl+alt+s"),
    )
    ui_instance.show()
    sys.exit(app.exec_())
