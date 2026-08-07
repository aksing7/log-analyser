"""Central configuration for LogAnalyzer.

AWS credentials are never hard-coded. They are supplied either via
environment variables / .env, or entered by the user at runtime in the
Streamlit sidebar (kept only in st.session_state / process env for the
duration of the session).
"""
import os

from dotenv import load_dotenv

load_dotenv()

MAX_FILE_SIZE_MB = 100
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
ALLOWED_EXTENSIONS = (".log", ".docx", ".txt")

# Bedrock defaults - overridable from the sidebar or environment.
DEFAULT_AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
DEFAULT_BEDROCK_TEXT_MODEL_ID = os.getenv(
    "BEDROCK_TEXT_MODEL_ID", "us.anthropic.claude-haiku-4-5-20251001-v1:0"
)
DEFAULT_BEDROCK_EMBEDDING_MODEL_ID = os.getenv(
    "BEDROCK_EMBEDDING_MODEL_ID", "amazon.titan-embed-text-v1"
)

CHUNK_SIZE_LINES = 40
CHUNK_OVERLAP_LINES = 5
TOP_ISSUES_DEFAULT_N = 3

# Emoji severity tiers applied to recurring-issue occurrence counts.
# Evaluated top-down; first matching threshold wins.
SEVERITY_TIERS = [
    (5, "\U0001F534", "Critical"),   # 🔴  count > 5
    (3, "\U0001F7E0", "High"),       # 🟠  count > 3
    (2, "\U0001F7E1", "Moderate"),   # 🟡  count > 2
]
DEFAULT_SEVERITY_EMOJI = "ℹ️"  # ℹ️  count <= 2
DEFAULT_SEVERITY_LABEL = "Low"


def is_aws_configured() -> bool:
    return bool(
        os.getenv("AWS_ACCESS_KEY_ID") and os.getenv("AWS_SECRET_ACCESS_KEY")
    )
