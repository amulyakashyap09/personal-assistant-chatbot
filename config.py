import os
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()

MODEL = os.getenv("MODEL", "claude-sonnet-5-5")
TIMEZONE = os.getenv("TIMEZONE", "Asia/Kolkata")
BRIEF_HOUR = int(os.getenv("BRIEF_HOUR", "9"))
BRIEF_MINUTE = int(os.getenv("BRIEF_MINUTE", "0"))
DB_PATH = os.getenv("DB_PATH", "assistant.db")              # facts, cache, notifications
CHECKPOINT_DB = os.getenv("CHECKPOINT_DB", "checkpoints.db")  # LangGraph short-term memory
CHROMA_PATH = os.getenv("CHROMA_PATH", "chroma")            # vector store (semantic memory)
# Where to email the morning brief: "me" = your own Gmail address, "" = do not email.
BRIEF_EMAIL_TO = os.getenv("BRIEF_EMAIL_TO", "me")

# true = outbound/destructive actions (send email, change events, trash) run without asking.
AUTO_APPROVE = os.getenv("AUTO_APPROVE", "true").lower() in ("1", "true", "yes")

ANTHROPIC_WORKSPACE_ID = os.getenv("ANTHROPIC_WORKSPACE_ID", "")


@lru_cache(maxsize=None)
def llm(max_tokens: int = 16000):
    """Claude via LangChain; adds the workspace header needed by user-scoped (sk-ant-usr-) keys."""
    from langchain_anthropic import ChatAnthropic
    headers = {"anthropic-workspace-id": ANTHROPIC_WORKSPACE_ID} if ANTHROPIC_WORKSPACE_ID else None
    return ChatAnthropic(model=MODEL, max_tokens=max_tokens, default_headers=headers, max_retries=2)
