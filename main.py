import time
import sys
import textwrap
from listen_and_transcribe_from_vb_audio import start_continuous_listening
from quick_mic_lookup import quick_voice_lookup
from screen_reader import read_screen_text
# from screen_reader_multi import capture_screen_text
from ai_responder import is_screen_question, is_question, get_ai_response, get_screen_only_response, extract_clean_problem
from speak_output import speak
import threading
from config import POLLING_INTERVAL
import keyboard
from queue import Queue
from concurrent.futures import ThreadPoolExecutor
import ctypes

# Windows API constants for screen capture exclusion
WDA_EXCLUDEFROMCAPTURE = 17  # Exclude from screen capture/sharing (Windows 10+)

def setup_screen_capture_exclusion():
    """Exclude console window from screen capture/sharing"""
    try:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        
        # Properly define function signatures with correct return types
        user32.SetWindowDisplayAffinity.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        user32.SetWindowDisplayAffinity.restype = ctypes.c_int  # Returns int, not bool
        kernel32.GetConsoleWindow.argtypes = []
        kernel32.GetConsoleWindow.restype = ctypes.c_void_p
        
        # Get console window handle
        hwnd = kernel32.GetConsoleWindow()
        
        if hwnd:
            # Apply screen capture exclusion (Windows 10+)
            result = user32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE)
            if result:  # Non-zero = success
                print("🛡️ Window Excluded from Screen Sharing")
            else:
                # Silently continue - feature is optional
                # print("ℹ️ Screen sharing exclusion unavailable (requires Windows 10 build 17763+)")
                pass
        else:
            pass  # Silently continue if no console window
    except Exception as e:
        # Silently continue on any error - this is a nice-to-have feature
        pass

# Global flags
audio_enabled = True
screen_enabled = False
conversation_context = []
MAX_CONTEXT_LINES = 4
last_screen = ""
stop_audio_listener = None
executor = ThreadPoolExecutor(max_workers=3)  # Parallel processing for AI calls

def handle_transcribed_text(text):
    global conversation_context, response_start_time, first_token_printed
    response_start_time = time.perf_counter()
    first_token_printed = False
    
    if not audio_enabled:
        return
    try:
        if not text.strip():
            return

        # Add to rolling context buffer
        conversation_context.append(text.strip())
        conversation_context = conversation_context[-MAX_CONTEXT_LINES:]
        latest_question = conversation_context[-1]
        full_context = "\n".join(conversation_context)

        # Check if it's a question
        if is_question(full_context):
            print(f"\n❓ {latest_question}\n🤖 ")
            
            # Submit to thread pool - NON-BLOCKING
            def generate_response():
                get_ai_response(full_context, latest_question, "", stream_callback)
                # print(answer + "\n")
                flush_stream_buffer()  # Flush any remaining buffered text
                print()  # New line after response
                return
            
            executor.submit(generate_response)

    except Exception as e:
        print(f"Error: {e}")

# Global for streaming
response_start_time = None
first_token_printed = False
buffered_response = ""  # Buffer for word wrap

def stream_callback(delta, api_latency_ms=None):
    """Stream response tokens with proper word wrapping."""
    global response_start_time, first_token_printed, buffered_response
    
    buffered_response += delta
    
    # Try to wrap and print complete lines
    # Find the last space to maintain word integrity
    last_space = buffered_response.rfind(' ')
    if last_space > 0 and len(buffered_response) - last_space > 10:
        # Print up to the last complete word
        to_print = buffered_response[:last_space]
        buffered_response = buffered_response[last_space+1:]
        
        # Use textwrap to wrap at word boundaries (terminal width ~80 chars)
        wrapped = textwrap.fill(to_print, width=78, break_long_words=False)
        sys.stdout.write(wrapped + " ")
        sys.stdout.flush()


def flush_stream_buffer():
    """Flush remaining buffered text at the end of response."""
    global buffered_response
    if buffered_response.strip():
        wrapped = textwrap.fill(buffered_response.strip(), width=78, break_long_words=False)
        sys.stdout.write(wrapped)
        sys.stdout.flush()
        buffered_response = ""


def poll_screen_for_questions():
    global last_screen
    while True:
        if not screen_enabled:
            time.sleep(0.5)
            continue
        
        try:
            screen_text = read_screen_text()
            isScreenHasQ = is_screen_question(screen_text)
            
            if screen_text and isScreenHasQ and screen_text != last_screen:
                print(f"\n🖥️ Screen Question Detected")
                last_screen = screen_text
                
                # Submit screen response to thread pool for non-blocking execution
                def generate_screen_response():
                    answer = get_screen_only_response(screen_text)
                    print(f"🤖 {answer}\n")
                
                executor.submit(generate_screen_response)
        except Exception as e:
            pass  # Silently continue
        
        time.sleep(0.5)

def monitor_hotkeys():
    global audio_enabled, screen_enabled, stop_audio_listener
    last_lookup_time = [0]  # Debounce - prevent rapid re-triggers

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

    def safe_quick_lookup():
        # Debounce: ignore if called within 2 seconds
        current_time = time.time()
        if current_time - last_lookup_time[0] < 2:
            return
        last_lookup_time[0] = current_time
        quick_voice_lookup()

    # keyboard.add_hotkey("ctrl+alt+a", toggle_audio)
    keyboard.add_hotkey("capslock", toggle_screen)
    keyboard.add_hotkey("tab", safe_quick_lookup)

    print("🎛️ Hotkeys:")
    # print("  🔁 Toggle Audio Listening  → Ctrl + Alt + A")
    print("  🔁 Toggle Screen Capture   → Caps Lock")
    print("  🎤 Quick Voice Lookup      → Tab (press)\n")

    keyboard.wait()  # Keep thread alive

if __name__ == "__main__":
    print("\n" + "="*60)
    print("  🚀 Full-Stack Engineer Interview Assistant - Starting")
    print("="*60)
    
    # Exclude console window from screen capture/sharing
    setup_screen_capture_exclusion()
    
    # Start audio listener
    stop = start_continuous_listening(handle_transcribed_text)

    # Start screen polling in background thread
    screen_thread = threading.Thread(target=poll_screen_for_questions, daemon=True)
    screen_thread.start()

    hotkey_thread = threading.Thread(target=monitor_hotkeys, daemon=True)
    hotkey_thread.start()
    
    print("  ✅ System Ready\n")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        if stop_audio_listener:
            stop_audio_listener()
        print("\n👋 System Stopped.")
