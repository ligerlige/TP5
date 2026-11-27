import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
MCP_URL = os.getenv("MCP_URL", "http://127.0.0.1:24000/mcp")


def openai_model(strong=False):
    from langchain_openai import ChatOpenAI

    variable, default = (
        ("OPENAI_STRONG_MODEL", "gpt-4.1") if strong
        else ("OPENAI_FAST_MODEL", "gpt-4.1-mini")
    )
    return ChatOpenAI(model=os.getenv(variable, default), timeout=25, max_retries=0)
