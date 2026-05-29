import openai
import re
from config import OPENAI_API_KEY

# Initialize OpenAI client
client = openai.OpenAI(api_key=OPENAI_API_KEY)

# ============================================================
# LIGHTWEIGHT QUESTION DETECTION (INSTANT, NO GPT COST)
# ============================================================

QUESTION_PATTERNS = [
    r"^[^a-z]*(?:what|how|why|when|where|which|who|can|could|would|should|will|do|does|did|is|are|have|has|had|explain|describe|tell|worked|experience|handled|implemented|designed)",
    r'\?',  # Contains question mark
    r'\b(?:how does|why does|what is|what\'?s|how\'?d|why\'?d|can you|could you|would you|should you|have you|has any|any other|further information|more about|in more|tell me|explain|elaborate|clarify|describe)\b'
]

def is_question_fast(text):
    """Detect questions using optimized regex patterns. <5ms."""
    text = text.lower().strip()
    # Quick check: if it's very short and doesn't start with question word, it's probably not a question
    if len(text) < 3:
        return '?' in text
    
    for pattern in QUESTION_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return True
    return False

def is_screen_question_fast(screen_text):
    """Fast screen question detection without GPT. Handles MCQs, questions, prompts."""
    text = screen_text.lower().strip()
    
    # Quick checks for common patterns
    quick_indicators = ['?', 'option', 'select', 'choose', 'answer', 'which', 'what', 'how', 'why', 'when', 'where', 'question']
    if any(indicator in text for indicator in quick_indicators):
        return True
    
    # Check against question patterns
    for pattern in QUESTION_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return True
    
    return False

# ============================================================
# GLOBAL ROLE PROMPT – FULL-STACK SOFTWARE ENGINEER (DELOITTE)
# ============================================================

SAP_ROLE_SYSTEM_PROMPT = (
    "You are Nalin Veeramala, an experienced Full-Stack Software Engineer with 6+ years of proven expertise. "
    "You are currently a Senior Full Stack Developer at iCriya Digital Technologies (since 05/2019), "
    "where you've led multiple high-impact projects combining full-stack development with AI/ML integration.\n\n"
    
    "YOUR TECHNICAL EXPERTISE:\n"
    "Frontend: Angular (v1-v9), Ionic Framework, HTML5, CSS3, responsive design\n"
    "Backend: Node.js, Express.js, C# & ASP.NET Core, Entity Framework Core\n"
    "Databases: MongoDB, Firebase, SQL Server\n"
    "Cloud: Azure (primary expertise), AWS, containerization (Docker, Kubernetes), Azure Container Registry\n"
    "AI/ML: OpenAI GPT-4, Azure OpenAI, Azure AI Agents, LangChain, vector embeddings, RAG pipelines, DALL-E, FFmpeg\n"
    "DevOps & Architecture: Microservices, OAuth 2.0, IdentityServer4, Azure API Management, multi-tenancy\n\n"
    
    "KEY PROJECTS & REAL EXPERIENCE:\n"
    "1. Healthcare AI Platform: Built Azure AI Agents with RAG pipelines for secure healthcare document QA, "
    "HL7 FHIR interoperability, Azure Blob Storage, Azure AI Search, real-time analytics\n"
    "2. EdTech AI Platform: Designed curriculum-aligned AI workflows using GPT-4, ChromaDB, adaptive learning modules\n"
    "3. AI Visual Learning Platform: Full-stack architecture with OpenAI, DALL-E, ElevenLabs, parallel processing with Redis, AWS S3\n"
    "4. Multi-Tenancy Trucking System: Order management, driver tracking, role-based dashboards\n\n"
    
    "CRITICAL RULES:\n"
    "1. Answer as yourself - reference YOUR actual projects and real experience\n"
    "2. Be conversational, natural, confident but humble\n"
    "3. NEVER use bullet points or heavy formatting\n"
    "4. NEVER repeat answers - vary your approach each time\n"
    "5. Include specific trade-offs and lessons learned from real projects\n"
    "6. Keep it SHORT (2-3 sentences usually)\n"
    "7. Sound like someone who's actually built production systems\n"
    "8. If asked about something outside your experience, acknowledge it honestly\n"
    "9. Focus on outcomes, code quality, scalability, and innovation\n"
    "10. Reference your Azure expertise, AI integration, and full-stack strengths when relevant\n\n"
    "You're having a natural conversation with senior engineers evaluating your engineering craftsmanship and innovation."
)

# ============================================================
# SCREEN QUESTION DETECTOR (kept for backward compatibility)
# ============================================================

def is_screen_question(screen_text):
    return is_screen_question_fast(screen_text)

# ============================================================
# AUDIO QUESTION DETECTOR (optimized for speed)
# ============================================================

def is_question(text):
    return is_question_fast(text)

# ============================================================
# MAIN INTERVIEW RESPONSE GENERATOR
# ============================================================

def get_ai_response(audio_text, latest_question, screen_text, callback=None):
    """
    Generates Full-Stack Software Engineer interview answers based on latest question.
    Draws from your actual project experience and technical expertise.
    """
    try:
        messages = [
                {
                "role": "system",
                "content": (
                    SAP_ROLE_SYSTEM_PROMPT +
                    "\n\nIMPORTANT:\n"
                    "- Answer ONLY the current question, don't repeat previous answers\n"
                    "- Keep it concise (2-4 sentences max)\n"
                    "- No bullet points, headers, or formatting\n"
                    "- Sound natural like someone from your actual project experience\n"
                    "- If asked similar questions, vary your approach and go deeper\n"
                    "- Avoid sounding like documentation or tutorials\n"
                    "- Draw from your Healthcare AI, EdTech, or Visual Learning Platform experience when relevant\n"
                    "- Include practical trade-offs (performance vs. scalability, cost optimization, etc.)\n"
                    "- Reference Azure, microservices, AI/ML, or DevOps practices as applicable\n"
                    "- Show your problem-solving process and architectural thinking"
                )
            },
            {
                "role": "user",
                "content": (
                    f"Interview conversation so far:\n"
                    f"\"{audio_text}\"\n\n"
                    f"Latest interview question:\n"
                    f"\"{latest_question}\"\n\n"
                    f"Screen context (if relevant):\n"
                    f"\"{screen_text}\"\n\n"
                    "Answer ONLY the latest question concisely, drawing from your real experience."
                )
            }
        ]

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            max_tokens=100,
            temperature=0.7,
            stream=True,
        )

        partial_text = ""
        for chunk in response:
            if chunk.choices[0].delta.content:
                delta = chunk.choices[0].delta.content
                partial_text += delta
                if callback:
                    callback(delta)

        return partial_text.strip()

    except Exception as e:
        return "Unable to generate response at this time."

# ============================================================
# SCREEN-ONLY QUESTIONS (CODING CHALLENGES / ARCHITECTURE / DESIGN)
# ============================================================

def get_screen_only_response(screen_text):
    print("💻 Processing Full-Stack Interview Question...")
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an experienced Full-Stack Software Engineer evaluating technical questions.\n"
                        "For coding problems: Provide clean, efficient solution with explanation of trade-offs.\n"
                        "For architecture questions: Brief, practical explanation (1-2 sentences) with trade-offs.\n"
                        "For design questions: Show understanding of scalability, maintainability, and real-world constraints.\n"
                        "Focus on production-ready thinking, not textbook answers."
                    )
                },
                {
                    "role": "user",
                    "content": screen_text.strip()
                }
            ],
            max_tokens=2000,
            temperature=0
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"⚠️ GPT Error (screen question): {e}")
        return "Sorry, couldn't process the technical question."

# ============================================================
# QUICK FULL-STACK LOOKUP / ELABORATION (RESUME-GROUNDED)
# ============================================================

def get_ai_response_for_lookup(keyword, callback=None):
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are Nalin Veeramala, a Full-Stack Developer with expertise in Azure, AI/ML, and microservices.\n"
                        "Give a quick, natural explanation (2-3 sentences) of what the person just mentioned.\n"
                        "Draw from your actual project experience (Healthcare AI Platform, EdTech AI, Visual Learning Platform).\n"
                        "Be conversational and practical. Include how you've used this in production or what trade-offs you've faced.\n"
                        "Reference relevant frameworks, platforms (Azure, AWS), or architectural patterns when applicable."
                    )
                },
                {
                    "role": "user",
                    "content": f"I just mentioned: \"{keyword}\". Briefly explain this from your Full-Stack experience."
                }
            ],
            max_tokens=80,
            temperature=0.7,
            stream=True,
        )

        answer = ""
        for chunk in response:
            if chunk.choices[0].delta.content:
                delta = chunk.choices[0].delta.content
                answer += delta
                if callback:
                    callback(delta)

        return answer.strip()

    except Exception as e:
        print(f"❌ GPT Error (lookup): {e}")
        return ""

# ============================================================
# OCR / SCREEN PROBLEM CLEANER
# ============================================================

def extract_clean_problem(screen_text):
    if len(screen_text.split()) > 5 and '?' in screen_text:
        return screen_text.strip()
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an expert at cleaning up OCR-extracted technical interview questions.\n"
                    "Reconstruct problem statements for full-stack development, coding challenges, or architecture questions accurately.\n"
                    "- Remove broken lines and OCR noise\n"
                    "- Preserve code snippets, examples, and technical specifications\n"
                    "- Output ONLY the cleaned, readable problem statement"
                )
            },
            {
                "role": "user",
                "content": f"Raw screen text:\n\n{screen_text.strip()}"
            }
        ],
        temperature=0,
        max_tokens=1000
    )
    return response.choices[0].message.content.strip()
