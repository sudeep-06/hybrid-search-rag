<div align="center">

# 🔎 Document Q&A with Hybrid Search

### Hybrid retrieval, reranking and source-grounded answers — with any AI provider

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Providers](https://img.shields.io/badge/Providers-OpenAI%20%7C%20Claude%20%7C%20Gemini%20%7C%20OpenRouter%20%7C%20Ollama-5856D6)](https://github.com/sudeep-06/hybrid-search-rag)
[![License](https://img.shields.io/badge/License-Apache--2.0-lightgrey)](LICENSE)

</div>

## Overview

A Streamlit app that answers questions about your PDF documents. It combines **BM25 keyword search** with **semantic vector search**, fuses both rankings with **Reciprocal Rank Fusion**, and reranks the best passages before your chosen AI model writes an answer with **sources and page numbers**.

No provider is hard-wired. You can use **one key** (for example OpenRouter) or mix and match **OpenAI, Anthropic Claude, Google Gemini, OpenRouter, Groq, Mistral, DeepSeek, xAI, Together, Ollama, a custom OpenAI-compatible URL**, and more — separately for the answer model, the embeddings and the reranker.

## Features

- **Apple-style landing page** with a dedicated **How it works** button that opens the full retrieval flow.
- **Separate pages** for Home, Documents, Chat and Settings — no single crowded screen.
- **Bring any provider** for chat, embeddings and reranking. Keys can come from the UI, environment variables or Streamlit secrets.
- **Hybrid retrieval**: BM25 + dense vectors + Reciprocal Rank Fusion.
- **Reranking**: built-in lexical/vector reranker, or OpenRouter / Cohere / Jina / Voyage APIs with automatic fallback.
- **Offline built-in embedder** so you can index documents without any embedding API key.
- **Grounded answers with sources**: every answer shows the document, page and snippet it used. General-knowledge fallback answers are clearly labelled.
- **Document management**: upload multiple PDFs, see stats, delete one or all, and re-index in one click when you change embedding models.
- **SQLite by default** (zero setup) or **PostgreSQL** via a database URL.
- **Chat history** kept per browser session and workspace.

## Retrieval and answer flow

```text
PDF upload
    │
    ▼
Parse pages ──► Chunk with overlap ──► Embed passages + BM25 index
                                             │
User question                                │
    │                                        │
    ├──► BM25 keyword search ◄───────────────┤
    │                                        │
    └──► Vector similarity search ◄──────────┘
                    │
                    ▼
        Reciprocal Rank Fusion
                    │
                    ▼
        Rerank top candidates
                    │
                    ▼
     Relevant context ──► Answer model (your provider)
                                    │
                                    ▼
                       Answer with numbered sources
                 (or labelled general-knowledge fallback)
```

## Interface

| Page | What it does |
|---|---|
| **Home** | Landing page with hero, provider strip, feature cards, five-step pipeline and a **How it works** flow dialog. |
| **Documents** | Upload PDFs, process them into chunks + embeddings, view stats, delete documents, re-index after an embedding change. |
| **Chat** | Ask questions, stream answers, inspect the sources (document, page, snippet, score), clear the chat. |
| **Settings** | Pick providers and models for the answer model, embeddings and reranker; add API keys; set the database URL and workspace. |

## Supported providers

### Answer model (LLM)

| Provider | Notes |
|---|---|
| OpenRouter | One key for many models (chat, embeddings and rerank). |
| OpenAI | Chat completions via the official API. |
| Anthropic (Claude) | Native Anthropic Messages API with streaming. |
| Google Gemini | OpenAI-compatible endpoint. |
| Groq, Mistral AI, DeepSeek, xAI, Together | OpenAI-compatible endpoints. |
| Ollama | Local or cloud Ollama (`http://localhost:11434/v1` by default). |
| Custom OpenAI-compatible | Any base URL that speaks the OpenAI chat completions API. |

### Embeddings

- **Built-in offline** (hashing embedder, no API key — good for demos and offline use)
- **OpenAI**, **Google Gemini**, **OpenRouter**, **Mistral AI**, **Ollama**, **Custom OpenAI-compatible**

### Reranking

- **Built-in** (lexical coverage + BM25 + vector score, no API key)
- **Off**
- **OpenRouter**, **Cohere**, **Jina AI**, **Voyage AI**, **Custom OpenAI-compatible** (`/rerank` endpoint)

Model names in Settings are editable. Each provider also has a **Load models** button that fetches the current model list from your account; you can type any custom model ID.

## Prerequisites

- Python 3.11 or newer (3.12 recommended; this is what Streamlit Cloud uses by default).
- API key(s) for the provider(s) you choose. Only the providers you select need keys.
- Optional: a PostgreSQL database (for example Neon or Supabase) if you want the knowledge base to survive restarts. SQLite works out of the box.

No spaCy model, RAGLite install or database server is required.

## Setup

```bash
git clone https://github.com/sudeep-06/hybrid-search-rag.git
cd hybrid-search-rag

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run locally

```bash
streamlit run main.py
```

Open the local URL printed in the terminal (usually `http://localhost:8501`).

1. Open **Settings** and add a key for an answer model (OpenRouter is the quickest way to reach many models). Embeddings default to the built-in offline embedder; reranking defaults to built-in.
2. Open **Documents** and upload one or more PDFs, then press **Add to knowledge base**.
3. Open **Chat** and ask a question. Answers show their sources; open **Sources** under an answer to see document, page and snippet.

## Configuration with secrets or environment variables

Keys entered in Settings live only in the current browser session. For Streamlit Cloud or local automation, put keys in `.streamlit/secrets.toml` (copy `.streamlit/secrets.toml.example`) or in environment variables. The app loads them automatically.

```toml
# .streamlit/secrets.toml  (never commit this file)
OPENROUTER_API_KEY = "sk-or-..."
# OPENAI_API_KEY = "sk-..."
# ANTHROPIC_API_KEY = "sk-ant-..."
# GEMINI_API_KEY = "..."
# GROQ_API_KEY = "..."
# MISTRAL_API_KEY = "..."
# DEEPSEEK_API_KEY = "..."
# XAI_API_KEY = "..."
# TOGETHER_API_KEY = "..."
# COHERE_API_KEY = "..."
# JINA_API_KEY = "..."
# VOYAGE_API_KEY = "..."
# DATABASE_URL = "postgresql://user:password@host/db?sslmode=require"
# RAG_WORKSPACE = "default"
```

| Variable | Used for |
|---|---|
| `OPENROUTER_API_KEY` | OpenRouter chat, embeddings and reranking |
| `OPENAI_API_KEY` | OpenAI chat and embeddings |
| `ANTHROPIC_API_KEY` | Anthropic Claude chat |
| `GEMINI_API_KEY` or `GOOGLE_API_KEY` | Google Gemini chat and embeddings |
| `GROQ_API_KEY`, `MISTRAL_API_KEY`, `DEEPSEEK_API_KEY`, `XAI_API_KEY`, `TOGETHER_API_KEY` | OpenAI-compatible chat (and Mistral embeddings) |
| `COHERE_API_KEY`, `JINA_API_KEY`, `VOYAGE_API_KEY` | Rerankers |
| `OLLAMA_API_KEY` | Optional, for Ollama cloud |
| `CUSTOM_API_KEY` | Optional key for a custom OpenAI-compatible provider |
| `DATABASE_URL` | SQLite or PostgreSQL storage URL (default `sqlite:///data/raglite.sqlite`) |
| `RAG_WORKSPACE` | Default workspace name |

## Deploy to Streamlit Community Cloud

1. Push this repository to GitHub.
2. Go to <https://share.streamlit.io> and sign in with GitHub.
3. Click **Create app** → **Deploy a public app from a GitHub repo** (or **Yup, I have an app**).
4. Fill in:
   - **Repository**: `sudeep-06/hybrid-search-rag`
   - **Branch**: `main`
   - **Main file path**: `main.py`
5. Open **Advanced settings** (optional):
   - Choose **Python 3.12** (any Python 3.11+ works).
   - Paste your provider keys and optional `DATABASE_URL` into **Secrets**.
6. Click **Deploy!**. Streamlit installs `requirements.txt` and starts `main.py`.
7. Open the app URL, go to **Settings**, pick your providers, then upload PDFs in **Documents** and ask questions in **Chat**.

Notes for Streamlit Cloud:

- The app entry file is **`main.py`** at the repository root.
- `requirements.txt` is at the repository root and has no system-package requirements.
- The cloud filesystem is ephemeral: the default SQLite file is lost when the app restarts or redeploys. For persistent documents, add a PostgreSQL `DATABASE_URL` in Secrets.
- A public app shares one workspace by default. Every visitor can see documents in the same workspace. Use a separate deployment per user, or set a workspace per user in Settings. The app has no built-in user accounts.
- `.streamlit/config.toml` sets the Apple-style light theme and a 100 MB upload limit.

## Project structure

```text
main.py                    Streamlit entry point (choose this file on Streamlit Cloud)
app/
  settings.py              Provider presets, settings, env/secret loading
  providers.py             Chat, embedding, reranking and model-list clients
  embeddings.py            Offline hashing embedder
  ingest.py                PDF parsing and overlapping chunking
  store.py                 SQLAlchemy storage (SQLite / PostgreSQL)
  retrieval.py             BM25 + vector search + RRF fusion
  rag.py                   Prompts, context formatting, streamed answers
  text.py                  Tokenization helpers
  ui/
    theme.py               CSS and landing/dialog HTML
    common.py              Session state, navigation, settings builder
    landing.py             Home page and How it works dialog
    documents_page.py      Upload, stats, re-index, delete
    chat_page.py           Streaming chat with sources
    settings_page.py       Provider, model, key and storage settings
.streamlit/
  config.toml              Theme and server settings
  secrets.toml.example     Secrets template
tests/                     Unit tests and Streamlit AppTest UI smoke tests
```

## Run tests

```bash
pip install -r requirements-dev.txt
pytest tests -q
```

The suite covers provider settings, chunking, offline embeddings, BM25/RRF retrieval, SQLite storage, reranking fallbacks, OpenAI-compatible and Anthropic streaming, model discovery, prompt construction, and Streamlit UI smoke tests (landing, How it works dialog, navigation, provider switching, and a full grounded chat answer with sources).

## Limitations

- Results depend on PDF text quality, chunking, embedding quality and reranker behaviour. Scanned PDFs without selectable text need OCR before upload.
- General-knowledge fallback answers are not grounded in your documents; the app labels them clearly.
- The built-in embedder is a lightweight hashing model meant for offline use and small demos. Hosted embedding models give stronger semantic results.
- The app has no user authentication. On a shared deployment, documents in the same workspace are visible to all visitors.
- Changing the embedding provider or model requires re-indexing documents (one click on the Documents page).

## License

See [LICENSE](LICENSE). Apache-2.0.
