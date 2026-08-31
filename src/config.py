import os

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

NEBIUS_API_KEY = os.environ.get("NEBIUS_API_KEY")
NEBIUS_BASE_URL = os.environ.get("NEBIUS_BASE_URL", "https://api.tokenfactory.nebius.com/v1/")
NEBIUS_MODEL = os.environ.get("NEBIUS_MODEL", "meta-llama/Llama-3.3-70B-Instruct")


def get_llm(temperature: float = 0.0) -> ChatOpenAI:
    if not NEBIUS_API_KEY:
        raise RuntimeError(
            "NEBIUS_API_KEY is not set. Copy .env.example to .env and fill in your "
            "Nebius Token Factory key (https://tokenfactory.nebius.com/)."
        )
    return ChatOpenAI(
        model=NEBIUS_MODEL,
        base_url=NEBIUS_BASE_URL,
        api_key=NEBIUS_API_KEY,
        temperature=temperature,
    )
