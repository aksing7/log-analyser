"""LogAnalyzer - Streamlit app.

Upload a .log file, get an automatic top-issues breakdown, and chat with
the bot about the uploaded data. AWS Bedrock powers free-form Q&A when
credentials are present in the environment (.env file); without them the
app still validates uploads and answers the deterministic "top issues"
scenario.
"""
import streamlit as st

from log_analyzer.bedrock_llm import BedrockChatClient, build_aws_session_from_env, verify_bedrock_access
from log_analyzer.config import (
    DEFAULT_AWS_REGION,
    DEFAULT_BEDROCK_EMBEDDING_MODEL_ID,
    DEFAULT_BEDROCK_TEXT_MODEL_ID,
    CHUNK_OVERLAP_LINES,
    CHUNK_SIZE_LINES,
    MAX_FILE_SIZE_MB,
    is_aws_configured,
)
from log_analyzer.embeddings import get_embedding_provider
from log_analyzer.file_loader import extract_text
from log_analyzer.issue_analysis import format_top_issues_response, top_issues
from log_analyzer.log_parser import chunk_entries, parse_log
from log_analyzer.qa_chain import answer_query
from log_analyzer.validators import validate_log_file
from log_analyzer.vector_store import VectorStore

st.set_page_config(page_title="LogAnalyzer", page_icon="\U0001F50D", layout="wide")


def _init_state():
    defaults = {
        "aws_configured": False,
        "bedrock_client": None,
        "aws_session": None,
        "aws_error": "",
        "parsed_log": None,
        "vector_store": None,
        "log_filename": None,
        "chat_history": [],
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    if not st.session_state.aws_configured and not st.session_state.aws_error:
        if is_aws_configured():
            session = build_aws_session_from_env(DEFAULT_AWS_REGION)
            ok, error = verify_bedrock_access(session)
            if ok:
                st.session_state.aws_session = session
                st.session_state.bedrock_client = BedrockChatClient(session, DEFAULT_BEDROCK_TEXT_MODEL_ID)
                st.session_state.aws_configured = True
            else:
                st.session_state.aws_error = error
        else:
            st.session_state.aws_error = "not_configured"


def _render_aws_status_sidebar():
    st.sidebar.title("AWS Bedrock")
    if st.session_state.aws_configured:
        st.sidebar.success("Connected ✅")
        st.sidebar.markdown(
            f"- **Region:** `{DEFAULT_AWS_REGION}`\n"
            f"- **Text model:** `{DEFAULT_BEDROCK_TEXT_MODEL_ID}`\n"
            f"- **Embedding model:** `{DEFAULT_BEDROCK_EMBEDDING_MODEL_ID}`"
        )
    elif st.session_state.aws_error == "not_configured":
        st.sidebar.info(
            "Not configured. The 'top issues' scenario works fully "
            "without it. To enable free-form natural-language Q&A, add "
            "`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` (and "
            "`AWS_REGION` if needed) to the `.env` file in the project "
            "root (see `.env.example`), then restart the app."
        )
    else:
        st.sidebar.warning(f"Credentials found but Bedrock access could not be verified: {st.session_state.aws_error}")


def _render_upload_sidebar():
    st.sidebar.title("Upload Files")
    uploaded = st.sidebar.file_uploader(
        f"Upload a .log, .docx, or .txt file (max {MAX_FILE_SIZE_MB}MB)",
        type=["log", "docx", "txt"],
        accept_multiple_files=False,
    )

    if uploaded is None:
        return

    validation = validate_log_file(uploaded.name, uploaded.size)
    if not validation.is_valid:
        st.sidebar.error(validation.error_message)
        return

    if st.session_state.log_filename != uploaded.name:
        content = extract_text(uploaded.name, uploaded.getvalue())
        parsed = parse_log(content)
        chunks = chunk_entries(parsed, CHUNK_SIZE_LINES, CHUNK_OVERLAP_LINES)

        embedding_model_id = DEFAULT_BEDROCK_EMBEDDING_MODEL_ID
        embedding_provider = get_embedding_provider(
            aws_session=st.session_state.aws_session, model_id=embedding_model_id
        )
        store = VectorStore(embedding_provider=embedding_provider)
        if chunks:
            store.build(chunks)

        st.session_state.parsed_log = parsed
        st.session_state.vector_store = store
        st.session_state.log_filename = uploaded.name
        st.session_state.chat_history = []

    st.sidebar.success(f"'{uploaded.name}' uploaded successfully.")


def _render_summary():
    parsed = st.session_state.parsed_log
    if parsed is None:
        return

    st.subheader("1. Log summary")
    col1, col2, col3 = st.columns(3)
    col1.metric("Total lines", parsed.total_lines)
    col2.metric("Parsed entries", len(parsed.entries))
    level_counts = parsed.level_counts
    col3.metric("Errors + Warnings", level_counts.get("ERROR", 0) + level_counts.get("WARNING", 0))

    if level_counts:
        st.bar_chart(level_counts)

    st.markdown("**Top recurring issues**")
    issues = top_issues(parsed, top_n=3)
    st.markdown(format_top_issues_response(issues))


def _render_chat():
    parsed = st.session_state.parsed_log
    if parsed is None:
        st.info("Upload a .log, .docx, or .txt file from the sidebar to start chatting about it.")
        return

    st.subheader("2. Ask the bot about your log")
    for role, message in st.session_state.chat_history:
        with st.chat_message(role):
            st.markdown(message)

    prompt = st.chat_input("e.g. List top 3 issues which are reoccurring")
    if prompt:
        st.session_state.chat_history.append(("user", prompt))
        with st.chat_message("user"):
            st.markdown(prompt)

        response = answer_query(
            prompt,
            parsed,
            st.session_state.vector_store,
            bedrock_client=st.session_state.bedrock_client,
        )
        st.session_state.chat_history.append(("assistant", response))
        with st.chat_message("assistant"):
            st.markdown(response)


def main():
    _init_state()
    st.title("\U0001F50D LogAnalyzer")
    st.caption(
        "Upload a log file, get an instant top-issues breakdown, and ask "
        "follow-up questions about your IT Ops logs."
    )
    _render_upload_sidebar()
    st.sidebar.divider()
    _render_aws_status_sidebar()
    _render_summary()
    _render_chat()


if __name__ == "__main__":
    main()
