import speech_recognition as sr
from ai_responder import get_ai_response_for_lookup


def quick_voice_lookup():
    # for i, mic_name in enumerate(sr.Microphone.list_microphone_names()):
    #     print(f"{i}: {mic_name}")
    recognizer = sr.Recognizer()
    with sr.Microphone(device_index=3) as source:
        print("\n🎤 Speak your lookup phrase now (you have ~5s)...")
        try:
            audio = recognizer.listen(source, timeout=6, phrase_time_limit=5)
            keyword = recognizer.recognize_google(audio).strip()
            if not keyword:
                print("\n⚠️ Didn't catch anything.")
                return

            print(f"\n🗣️ You said: {keyword}")
            print("\n🔍 Fetching quick explanation...")

            def callback(streamed_text):
                print(streamed_text, end="", flush=True)

            get_ai_response_for_lookup(keyword, callback)

        except sr.WaitTimeoutError:
            print("⚠️ No speech detected. Try again.")
        except sr.UnknownValueError:
            print("⚠️ Could not understand audio.")
        except Exception as e:
            print(f"⚠️ Error: {e}")
