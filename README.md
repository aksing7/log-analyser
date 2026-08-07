# LogAnalyzer

An IT Ops chatbot that ingests `.log`, `.docx`, or `.txt` files and
answers questions about them - built for the "Neuro AI IT Ops"
LogAnalyzer use case.

## Problem statement

ABC Company's business users frequently hit downtime on a critical web
app. IT Ops needs quick answers on root cause and which internal
application is misbehaving, from raw log files, without manual grepping.

## Features

- Upload a `.log`, `.docx`, or `.txt` file (rejects any other format and
  files over 100MB, with the exact acceptance-criteria error messages).
  `.docx` files are read paragraph-by-paragraph (and table rows), so a
  log pasted into Word works the same as a raw `.log` file.
- Automatic **top recurring issues** breakdown with emoji severity:
  🔴 occurs more than 5 times, 🟠 more than 3, 🟡 more than 2.
- Chat interface to ask free-form questions about the uploaded log,
  answered via a Retrieval-Augmented Generation (RAG) pipeline over
  AWS Bedrock (Claude + Titan embeddings) once AWS credentials are
  supplied.
- Works without any AWS keys for upload validation and the top-issues
  scenario; Bedrock is required only for open-ended natural-language Q&A.

## Project layout

```
LogAnalyzer/
├── app.py                     # Streamlit entry point
├── log_analyzer/
│   ├── config.py               # Settings, size/severity thresholds
│   ├── validators.py           # Upload format/size validation
│   ├── file_loader.py           # Extracts text from .log/.docx/.txt uploads
│   ├── log_parser.py           # Log parsing + template normalization
│   ├── issue_analysis.py       # Recurring-issue counting + emoji tiers
│   ├── embeddings.py           # Bedrock Titan / local TF-IDF embeddings
│   ├── vector_store.py         # FAISS similarity search
│   ├── bedrock_llm.py          # AWS Bedrock session + Claude invocation
│   └── qa_chain.py             # Routes prompts -> analysis or RAG
├── tests/                      # pytest unit tests
├── docs/architecture.md        # Architecture diagram + notes
└── sample_logs/                # Sample files covering every test scenario (see below)
```

## Setup

```bash
pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

Then open the URL Streamlit prints (typically http://localhost:8501).

## Using AWS Bedrock

Free-form Q&A (anything other than "list top N issues") calls AWS
Bedrock. Credentials are read only from a `.env` file in the project
root (never entered in the UI):

1. Fill in `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` (and
   `AWS_SESSION_TOKEN` if using temporary credentials) in `.env` - see
   `.env.example` for the full list of variables.
2. Restart the app (`streamlit run app.py`).
3. The sidebar's "AWS Bedrock" section shows whether it connected
   successfully, along with the region and model IDs in use.

Without AWS credentials, the app still validates uploads, parses the log,
and fully answers "list top 3 issues which are reoccurring" - it only
falls back to showing raw matching log excerpts (instead of a generated
answer) for other questions.

## Try it

1. Run the app.
2. Upload `sample_logs/sample_app.log` from the sidebar.
3. Ask: `List top 3 issues which are reoccurring.`
4. (Optional) Add AWS keys to `.env`, restart, then ask an open question
   like `What caused the most downtime and when?`

Sample real-world log datasets: [loghub on GitHub](https://github.com/logpai/loghub).

## Sample files for testing every scenario

`sample_logs/` contains a file for each acceptance-criteria scenario:

| File | Scenario | Expected result |
|---|---|---|
| `sample_app.log` | Positive flow - general upload + chat | Uploads successfully; log summary and top-3 issues appear |
| `severity_tiers_demo.log` | Positive flow - "list top N issues" emoji tiers | Ask `List top 4 issues which are reoccurring` to see all four tiers in one file: 🔴 Critical (8x), 🟠 High (4x), 🟡 Moderate (3x), ℹ️ Low (2x) |
| `sample_log.docx` | Positive flow - Word upload | Same analysis as a `.log` upload, extracted from Word paragraphs |
| `invalid_format.csv` | Error Handling-1 - wrong file format | Rejected immediately (`.csv` isn't in `.log`/`.docx`/`.txt`) with "Upload only valid file format" |
| `generate_oversized_log.py` | Error Handling-2 - file over 100MB | Not committed as a binary file (too large for the repo). Run `python sample_logs/generate_oversized_log.py oversized_test.log 101` to generate a >100MB `.log` file, then upload it to see "File exceeds the maximum allowed size of 100MB." |

To regenerate the oversized-file test case at any time:

```bash
python sample_logs/generate_oversized_log.py oversized_test.log 101
```

(Writes a 101MB `.log` file to the given path - delete it after testing, it's not meant to be kept in the repo.)

## Tests

```bash
pytest
```

Covers upload validation, multi-format text extraction, log
parsing/templating, and the emoji severity tiers - all deterministic, no
AWS credentials needed.

## Deliverables mapping

| Deliverable | Location |
|---|---|
| Application code base | This repository |
| Fully functional application | `app.py` (`streamlit run app.py`) |
| Architecture diagram | `docs/architecture.md` |
| Unit test documentation | `tests/` (pytest) |
