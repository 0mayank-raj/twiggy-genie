from pathlib import Path
from dotenv import load_dotenv
import os

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq


# Load environment variables from backend/.env
BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / "backend" / ".env"

load_dotenv(ENV_PATH)


# Check API keys
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GOOGLE_API_KEY:
    raise ValueError("GOOGLE_API_KEY missing in backend/.env")

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY missing in backend/.env")


# Primary LLM: Gemini
gemini_llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    max_retries=1
)


# Fallback LLM: Groq
groq_llm = ChatGroq(
    model="openai/gpt-oss-120b",
    temperature=0,
    max_retries=1
)


# Gemini first, Groq if Gemini fails
llm = gemini_llm.with_fallbacks([groq_llm])


def get_llm():
    return llm