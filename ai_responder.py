import openai
from config import OPENAI_API_KEY

client = openai.OpenAI(api_key=OPENAI_API_KEY)

def is_screen_question(screen_text):
    prompt = f"""
You are helping an AI monitor a technical interview.

The following appeared on the screen:
\"\"\"{screen_text}\"\"\"

Does it look like a question or prompt requiring a response? (Yes/No)
"""
    response = client.chat.completions.create(
        model="gpt-4",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=5
    )
    reply = response.choices[0].message.content.lower()
    return "yes" in reply


def is_question(text):
    prompt = f"""
You are monitoring a live job interview.

Your task: Decide if the text is a **question directed to the candidate** that expects an answer.

The text may be incomplete, have errors, or be partially transcribed, but you should still guess intelligently.

Examples of questions (even with errors):
- "Tell me abou your experienc in last project?"
- "What is strgth of yours?"
- "You used Python in your project?"
- "Can you explain your approach?"

Examples of non-questions:
- "Okay, good."
- "Hmm."
- "Let me check the file."

Text: "{text}"

Answer only "Yes" or "No".
"""
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",  # faster and cheaper but still accurate
            messages=[{"role": "user", "content": prompt}],
            max_tokens=5,
            temperature=0,
        )
        reply = response.choices[0].message.content.strip().lower()
        return "yes" in reply
    except Exception as e:
        print(f"⚠️ GPT Error (is_question): {e}")
        return False


def get_ai_response(audio_text, latest_question, screen_text, callback=None):
    """
    Generates an AI response using the recent conversation context and the latest question.
    """
    print("\n 🤖 Generating AI response...")

    try:
        messages = [
            # --- SYSTEM MESSAGE (Instructions to AI) ---
            {
                "role": "system",
                "content": (
                    "You are a highly experienced **senior full stack developer** currently "
                    "in a technical job interview.\n\n"
                    "Guidelines:\n"
                    "1. Be confident and articulate.\n"
                    "2. Use conversation context for understanding, but answer only the latest question.\n"
                    "3. Provide real-world experience and examples only when required.\n"
                    "4. Keep response concise and under 150 words.\n"
                    "5. Assume interviewer already knows the basics.\n"
                    "6. Treat 'LLM' as referring to Large Language Models unless clearly stated otherwise."
                )
            },
            # --- USER MESSAGE (Context + Question) ---
            {
                "role": "user",
                "content": (
                    f"Recent conversation context (for reference):\n"
                    f"\"{audio_text}\"\n\n"
                    f"Latest question to answer:\n"
                    f"\"{latest_question}\"\n\n"
                    f"Screen text (if relevant):\n"
                    f"\"{screen_text}\"\n\n"
                    "Important: Answer ONLY the latest question, using the context only if needed."
                )
            }
        ]

        response = client.chat.completions.create(
            model="gpt-4",
            messages=messages,
            max_tokens=150,
            temperature=0.3,
            stream=True,  # Streaming responses
        )

        partial_text = ""
        for chunk in response:
            delta = chunk.choices[0].delta.content
            if delta:
                partial_text += delta
                if callback:
                    callback(delta)  # Send streamed chunks to callback

        return partial_text.strip()

    except Exception as e:
        print(f"⚠️ GPT Error (get_ai_response): {e}")
        return "I'm sorry, I couldn't generate a response."


def get_screen_only_response(screen_text):
    print("📺 Processing screen-only content...")
    print("screen_text:-----------", screen_text.strip())
    try:
        response = client.chat.completions.create(
            model="gpt-4",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a senior AI full stack developer and problem solver.\n\n"
                        "You will be shown one or more questions on the screen. Each question may be a multiple-choice question (MCQ) or a coding task.\n\n"
                        "Instructions:\n"
                        "- For each coding problem:\n"
                        "  - Write a complete JavaScript solution.\n"
                        "  - Include explanation, approach, time and space complexity.\n"
                        "\n"
                        "- For each MCQ:\n"
                        "  - Return ONLY the correct option letter(s), like 'A' or 'B and C'.\n"
                        "  - DO NOT explain or include any extra text.\n"
                        "\n"
                        "Important:\n"
                        "- If there are multiple questions, answer each one in order.\n"
                        "- Prefix each answer with the question number, e.g., '1. B', '2. JavaScript code...'.\n"
                        "- Keep formatting clean and predictable.\n"
                    )
                },
                {
                    "role": "user",
                    "content": (
                        f"{screen_text.strip()}\n\n"
                        "Please answer all questions based on the above instructions."
                    )
                }
            ],
            max_tokens=2000,
            temperature=0
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"⚠️ GPT Error (screen only): {e}")
        return "Sorry, couldn't process screen input."




def get_ai_response_for_lookup(keyword, callback=None):
    try:
        response = client.chat.completions.create(
            model="gpt-4",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an intelligent AI assistant helping a candidate in a live interview.\n\n"
                        "Your job is to provide fast, helpful, and polished explanations of anything the candidate says aloud.\n"
                        "This could be technical (e.g., 'What is JavaScript?'), behavioral (e.g., 'I’d like to negotiate'), or even a request for how to rephrase something.\n\n"
                        "Always keep the tone professional, clear, and confident — suitable to read directly in an interview.\n"
                        "Answer in under 80 words, unless deeper detail is clearly needed."
                    )
                },
                {
                    "role": "user",
                    "content": f"I just said: \"{keyword}\". Help me respond or elaborate on that appropriately."
                }
            ],
                max_tokens=100,
                temperature=0.4,
                stream=True,
            )

        answer = ""
        for chunk in response:
            delta = chunk.choices[0].delta.content
            if delta:
                answer += delta
                if callback:
                    callback(delta)

        return answer.strip()

    except Exception as e:
        print(f"❌ GPT Error (quick lookup): {e}")
        if callback:
            callback("❌ Could not fetch explanation.")
        return ""





def extract_clean_problem(screen_text):
    response = client.chat.completions.create(
        model="gpt-4o",  # or gpt-4-turbo
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an expert OCR content cleaner.\n"
                    "Your job is to extract and reconstruct the exact original problem description from screen or OCR-like content.\n"
                    "- Remove broken lines, weird formatting, smart quotes, and duplicated lines.\n"
                    "- Preserve code, math, and examples as-is.\n"
                    "- Output only the cleaned problem — no explanation.\n"
                    "- Make sure the constraints, examples, and function signature are intact and readable."
                )
            },
            {
                "role": "user",
                "content": f"Here is the raw screen text:\n\n{screen_text.strip()}\n\nPlease clean and reconstruct it accurately."
            }
        ],
        temperature=0,
        max_tokens=1000
    )
    return response.choices[0].message.content.strip()
