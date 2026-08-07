"""Ties parsing, retrieval and the LLM together to answer user prompts."""
import re
from typing import Optional

from log_analyzer.issue_analysis import format_top_issues_response, top_issues
from log_analyzer.log_parser import ParsedLog
from log_analyzer.vector_store import VectorStore

_TOP_ISSUES_INTENT = re.compile(
    r"\btop\b.*\bissue|\breoccur|\brecurring\b|\bmost\s+(common|frequent)\b", re.IGNORECASE
)
_NUMBER_PATTERN = re.compile(r"\btop\s+(\d+)", re.IGNORECASE)

SYSTEM_PROMPT = (
    "You are LogAnalyzer, an IT Operations assistant. Answer the user's "
    "question ONLY using the provided log excerpts. Be concise, cite "
    "specific error/warning messages and counts where relevant, and say "
    "so if the excerpts do not contain the answer."
)


def answer_query(
    query: str,
    parsed_log: ParsedLog,
    vector_store: Optional[VectorStore],
    bedrock_client=None,
) -> str:
    if _TOP_ISSUES_INTENT.search(query):
        n_match = _NUMBER_PATTERN.search(query)
        top_n = int(n_match.group(1)) if n_match else 3
        issues = top_issues(parsed_log, top_n=top_n)
        return format_top_issues_response(issues)

    context_chunks = vector_store.similarity_search(query, k=4) if vector_store else []

    if bedrock_client is not None and context_chunks:
        context = "\n---\n".join(context_chunks)
        user_prompt = f"Log excerpts:\n{context}\n\nQuestion: {query}"
        try:
            return bedrock_client.invoke(SYSTEM_PROMPT, user_prompt)
        except Exception as exc:  # noqa: BLE001 - surface a friendly fallback instead of crashing
            return (
                "Could not reach AWS Bedrock (falling back to excerpt search). "
                f"Error: {exc}\n\n" + _fallback_answer(context_chunks)
            )

    if context_chunks:
        return _fallback_answer(context_chunks)

    return (
        "I couldn't find anything relevant in the uploaded log. Try asking "
        "about specific errors, warnings, or 'list top 3 issues'."
    )


def _fallback_answer(context_chunks) -> str:
    header = (
        "AWS Bedrock is not configured, so here are the most relevant raw "
        "log excerpts for your question instead of a generated answer:\n"
    )
    body = "\n\n".join(f"```\n{chunk}\n```" for chunk in context_chunks)
    return header + body
