<div align="center">

# 🔎 Document Q&A with Hybrid Search

### Combine semantic retrieval, keyword search and reranking for document-grounded answers

[![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![RAGLite](https://img.shields.io/badge/Retrieval-RAGLite-5B6DCD)](https://github.com/AnswerDotAI/RAGLite)
[![Claude](https://img.shields.io/badge/LLM-Claude-D97757)](https://www.anthropic.com/)
[![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)

</div>

## Overview

This application provides a Streamlit interface for asking questions about uploaded PDF documents. Its retrieval workflow combines semantic and keyword search, then reranks candidate passages before answer generation. Claude is used for response generation, with a general-knowledge fallback for questions that are not document-specific.

The project also integrates OpenAI embeddings, Cohere reranking and PostgreSQL-backed storage.

## Features

- Upload and process PDF documents.
- Chunk and embed document content.
- Combine semantic retrieval with keyword matching.
- Rerank retrieved passages to improve context selection.
- Generate document-grounded answers with Claude.
- Fall back to Claude's general knowledge for non-document questions.

## Retrieval and answer flow

```text
PDF upload
    │
    ▼
Parsing and chunking
    │
    ▼
Embedding + lexical indexing
    │
    ▼
User question
    │
    ▼
Hybrid candidate retrieval
    │
    ▼
Cohere reranking
    │
    ▼
Relevant context ───────► Claude answer generation
                                  │
                                  ▼
                              Chat response
```

## Technology

| Component | Technology |
|---|---|
| Interface | Streamlit |
| Document retrieval | RAGLite |
| Generation | Anthropic Claude |
| Embeddings | OpenAI `text-embedding-3-large` (as documented) |
| Reranking | Cohere reranker |
| Database | PostgreSQL |

## Prerequisites

- Python and the dependencies in `requirements.txt`.
- PostgreSQL database (the original setup describes Neon).
- API credentials for OpenAI, Anthropic and Cohere.
- The spaCy sentence segmentation model used by the project.

## Setup

```bash
git clone https://github.com/sudeep-06/hybrid-search-rag.git
cd hybrid-search-rag

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Install the language model documented by the original project:

```bash
pip install https://github.com/explosion/spacy-models/releases/download/xx_sent_ud_sm-3.7.0/xx_sent_ud_sm-3.7.0-py3-none-any.whl
```

Configure the PostgreSQL connection and provider API keys using environment variables or a local configuration file. Do not commit secrets.

## Run

```bash
streamlit run main.py
```

Open the local Streamlit URL printed in the terminal.

## Evaluation notes

To assess retrieval quality, compare hybrid retrieval with semantic-only and keyword-only baselines. Track recall@k and precision@k before reranking, then measure ranking quality (for example, MRR or nDCG) after reranking. Evaluate answer faithfulness separately from retrieval relevance.

## Limitations

Results depend on document parsing, chunking, embedding quality, lexical configuration, reranker behavior and model responses. General-knowledge fallback answers are not grounded in the uploaded documents; users should distinguish those responses from document-supported answers.

## License

See [LICENSE](LICENSE).
