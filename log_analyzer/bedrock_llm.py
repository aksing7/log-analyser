"""AWS Bedrock session/LLM helpers.

Credentials are read exclusively from the environment (populated from a
.env file via python-dotenv, see log_analyzer.config). Nothing is entered
through the UI and nothing is persisted beyond the process environment.
If Bedrock invocation fails for any reason (bad keys, no model access,
throttling), callers fall back to the deterministic rule-based responses
so the app keeps working.
"""
import json

import boto3
from botocore.exceptions import BotoCoreError, ClientError


def build_aws_session_from_env(region: str) -> boto3.Session:
    """Relies on boto3's standard credential chain, which includes the
    AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY / AWS_SESSION_TOKEN
    environment variables loaded from .env."""
    return boto3.Session(region_name=region)


def verify_bedrock_access(session: boto3.Session) -> tuple:
    """Cheap credential/permission check run once at app startup."""
    try:
        client = session.client("bedrock")
        client.list_foundation_models()
        return True, ""
    except (ClientError, BotoCoreError) as exc:
        return False, str(exc)


class BedrockChatClient:
    def __init__(self, session: boto3.Session, model_id: str):
        self._client = session.client("bedrock-runtime")
        self._model_id = model_id

    def invoke(self, system_prompt: str, user_prompt: str, max_tokens: int = 1024) -> str:
        body = json.dumps(
            {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": max_tokens,
                "system": system_prompt,
                "messages": [{"role": "user", "content": [{"type": "text", "text": user_prompt}]}],
            }
        )
        response = self._client.invoke_model(
            modelId=self._model_id,
            body=body,
            accept="application/json",
            contentType="application/json",
        )
        payload = json.loads(response["body"].read())
        return "".join(block.get("text", "") for block in payload.get("content", []))
