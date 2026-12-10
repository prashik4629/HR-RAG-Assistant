
# HR RAG Assistant

An intelligent, secure, and cost-efficient Retrieval-Augmented
Generation (RAG) assistant designed to answer company HR policy
questions using document-grounded information.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![LangChain](https://img.shields.io/badge/LangChain-1.5.3-green)
![LangGraph](https://img.shields.io/badge/LangGraph-1.3.0-orange)
![Qdrant](https://img.shields.io/badge/Vector_DB-Qdrant-red)
![Groq](https://img.shields.io/badge/LLM-Groq-purple)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-red)

## Overview

Employees often struggle to find accurate information across
multiple HR policy documents.

HR RAG Assistant addresses this problem by retrieving relevant
policy information and generating context-aware answers with
source citations.

The system combines hybrid retrieval, cross-encoder reranking,
agentic workflows, conversation memory, semantic caching,
security guardrails, automatic LLM fallback, authentication,
and operational monitoring.

The project was developed using local infrastructure and
free-tier API access, with zero paid infrastructure expenditure.

## Key Features

- Agentic Retrieval-Augmented Generation
- Dense semantic search and sparse BM25 retrieval
- Reciprocal Rank Fusion through Qdrant hybrid retrieval
- Cross-encoder reranking
- Metadata-based filtering
- Multi-format document processing
- Conversation memory and session isolation
- Semantic response caching
- Automatic LLM fallback
- Prompt injection detection
- Sensitive information detection
- Input and output validation
- Citation validation
- Evidence-grounded response generation
- PBKDF2 password hashing
- Login attempt restrictions
- Authentication and logout
- Local operational monitoring
- Optional LangSmith tracing
- Interactive Streamlit interface
- Retrieval and answer evaluation framework

## System Architecture

```mermaid
flowchart TD
    A[User] --> B[Streamlit Interface]
    B --> C{Authentication}
    C -->|Invalid| D[Access Denied]
    C -->|Valid| E[Input Guardrails]
    E --> F{Input Valid}
    F -->|No| G[Safe Rejection]
    F -->|Yes| H{Eligible Cache Hit}
    H -->|Yes| V[Output and Citation Validation]
    H -->|No| I[LangGraph Agent]
    I --> J[HR Policy Search Tool]
    J --> K[Dense Semantic Search]
    J --> L[Sparse BM25 Search]
    K --> M[Hybrid Fusion]
    L --> M
    M --> N[Cross Encoder Reranking]
    N --> O[Retrieved Policy Evidence]
    O --> P[Groq Primary LLM]
    P -->|Success| V
    P -->|Supported API Failure| Q[Fallback LLM]
    Q --> V
    V --> R{Validation Passed}
    R -->|Yes| S[Grounded Answer with Citations]
    R -->|No| T[Safe Fallback Response]
    S --> U[Conversation Memory]
    E -.-> W[Operational Monitoring]
    P -.-> W
    Q -.-> W
    V -.-> W

```

## Document Ingestion Pipeline

```mermaid
flowchart LR
    A[Local Documents] --> B[Document Parser]
    B --> C[Metadata Extraction]
    C --> D[Text Chunking]
    D --> E[Dense Embeddings]
    D --> F[Sparse Embeddings]
    E --> G[Local Qdrant]
    F --> G

```

### Supported Document Formats

- TXT
- PDF
- DOCX
- PPTX

The evaluation corpus contains 10 HR policy documents and
8 non-HR documents used for retrieval testing.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3.12 |
| Orchestration | LangChain |
| Agent Workflow | LangGraph |
| Primary LLM | GPT-OSS 120B via Groq |
| Fallback LLM | GPT-OSS 20B via Groq |
| Dense Embeddings | BAAI/bge-small-en-v1.5 |
| Sparse Embeddings | Qdrant BM25 |
| Reranking | Xenova/ms-marco-MiniLM-L-6-v2 |
| Vector Database | Local Qdrant |
| Embedding Inference | FastEmbed |
| Conversation Memory | LangGraph InMemorySaver |
| Frontend | Streamlit |
| Authentication | PBKDF2-HMAC-SHA256 |
| Monitoring | Python Logging and JSONL |
| Optional Tracing | LangSmith |
| Package Management | uv |

## Retrieval Configuration

| Parameter | Value |
|---|---:|
| Chunk Size | 500 characters |
| Chunk Overlap | 60 characters |
| Dense Embedding Dimensions | 384 |
| Retrieval Candidates | 12 |
| Final Reranked Results | 5 |
| Semantic Cache Threshold | 0.90 |
| Cache TTL | 3600 seconds |
| Maximum Cache Entries | 500 |

## Evaluation Results

The baseline evaluation was performed using 35 HR policy
questions across 10 policy categories.

| Metric | Baseline Result |
|---|---:|
| Retrieval Hit@1 | 97.14% |
| Retrieval Hit@3 | 100% |
| Retrieval Hit@5 | 100% |
| MRR@5 | 0.9857 |
| Manual Factual Accuracy | 97.14% (34/35) |
| Automated Answer Pass Rate | 91.43% (32/35) |
| Citation Filename Match Rate | 100% |
| Average Retrieval and Reranking Latency | 209.63 ms |
| Average End-to-End Response Latency | 1.47 seconds |

Retrieval hit rates measure whether the expected source
document was retrieved within the specified number of results.

The factual accuracy score is based on manual answer review,
while the automated score uses keyword and citation matching.

These results represent the original clean-corpus benchmark.
They are not guarantees of production performance.

### Reliability Improvements

Following the baseline evaluation, additional improvements
were implemented:

- Stronger evidence-grounding instructions
- Explicit handling of missing policy information
- Unsupported citation marker rejection
- Standardized filename-based citations
- Unexpected agent exception handling

A targeted regression test successfully addressed the previously
identified unsupported claims concerning anonymous ethics reporting
and ethics mailbox monitoring.

The original benchmark is retained for transparency.

## Security and Authentication

The application implements:

- PBKDF2-HMAC-SHA256 password hashing
- 600,000 hashing iterations
- Random 32-byte password salts
- Constant-time credential comparison
- Passwords with a minimum length of 12 characters
- Five failed login attempts per session
- Temporary 60-second session lockout
- Session-specific conversation identifiers
- Logout and active conversation reset
- Authentication before RAG pipeline initialization
- Sensitive information pattern detection
- Prompt injection filtering
- Source filename validation

Credentials are stored locally in an ignored `.env` file.
Plaintext passwords are not stored by the setup script.

This authentication system is intended for local demonstrations,
not enterprise identity management.

## LLM Fallback and Reliability

The system uses GPT-OSS 120B as the primary language model.

When supported API failures occur, including rate limits,
connection errors, timeouts, and internal server errors,
the application attempts to use GPT-OSS 20B.

If the service remains unavailable, the user receives a
controlled fallback response.

Both models use Groq, so this fallback does not protect against
every provider-wide outage.

## Monitoring

Operational events are stored locally in:

```text
logs/metrics.jsonl

```

Recorded events include:

- Request started
- Request completed
- Request failed
- Request blocked
- Semantic cache hit
- Semantic cache miss
- Semantic cache bypass
- LLM fallback attempted
- LLM fallback succeeded
- LLM fallback failed
- Request duration

The metrics logger does not intentionally record raw user
questions, generated answers, or credentials.

## Project Structure

```text
HR-RAG-Assistant/
|
|-- hr_assistant/
|   |-- agent.py
|   |-- auth.py
|   |-- auth_ui.py
|   |-- cache.py
|   |-- config.py
|   |-- document_loader.py
|   |-- embeddings.py
|   |-- fallback.py
|   |-- guardrails.py
|   |-- ingestion.py
|   |-- llm.py
|   |-- logging_config.py
|   |-- monitoring.py
|   |-- pipeline.py
|   |-- processor.py
|   |-- prompts.py
|   |-- reranker.py
|   |-- setup_auth.py
|   |-- splitter.py
|   |-- studio_graph.py
|   |-- tools.py
|   |-- tracing.py
|   |-- vector_store.py
|
|-- data/
|   |-- HR policy documents
|   |-- noise/
|
|-- evaluation/
|   |-- dataset.json
|   |-- evaluate_retrieval.py
|   |-- evaluate_answers.py
|   |-- retrieval_results.json
|   |-- answer_results.json
|   |-- generate_report.py
|   |-- final_report.json
|
|-- docs/
|-- commands/
|-- app.py
|-- ingest.py
|-- main.py
|-- langgraph.json
|-- requirements.txt
|-- .env.example
|-- .gitignore
|-- README.md

```

## Installation

### Prerequisites

- Python 3.12
- uv package manager
- Groq API key
- Internet connection for initial model downloads and LLM requests

### 1. Create a Virtual Environment

Run the following commands from the project directory.

```powershell
uv venv --python 3.12
.venv\Scripts\Activate.ps1

```

### 2. Install Dependencies

```powershell
uv pip install -r requirements.txt

```

### 3. Configure Environment Variables

Create a local environment file:

```powershell
Copy-Item .env.example .env

```

Open `.env` and provide your Groq API key.

```dotenv
GROQ_API_KEY=your_groq_api_key

```

Do not commit this file to GitHub.

### 4. Generate Authentication Credentials

```powershell
python -m hr_assistant.setup_auth

```

Choose a username and a strong password containing at least
12 characters.

### 5. Ingest Documents

```powershell
python ingest.py

```

This creates the local Qdrant collections.

The first execution may download the embedding and reranking
models.

### 6. Start the Application

```powershell
python -m streamlit run app.py --server.address 127.0.0.1

```

Open:

http://127.0.0.1:8501

Log in using the credentials created during setup.

## Additional Commands

| Command | Purpose |
|---|---|
| `python main.py` | Run CLI demonstration |
| `python ingest.py --force` | Rebuild vector collections |
| `python ingest.py --hr-only` | Ingest HR documents only |
| `python ingest.py --noisy-only` | Ingest mixed evaluation corpus |
| `python -m hr_assistant.setup_auth` | Configure login credentials |
| `uv pip check` | Verify dependency compatibility |

Stop other processes using the local Qdrant database before
rebuilding collections or running standalone evaluation scripts.

## Example Questions

- How many annual leaves do employees receive?
- What is the work-from-home policy?
- What is the notice period for confirmed employees?
- How does the reimbursement process work?
- What are the maternity and paternity leave provisions?
- How can employees report ethical concerns?
- What happens during the probation period?
- What is the employee exit procedure?

The assistant can also interpret follow-up questions using
conversation history.

## Limitations

- LLM-generated answers may still contain errors.
- Citation validation does not prove factual entailment.
- Authentication supports a single configured account.
- Login lockout is limited to individual browser sessions.
- Conversation memory is stored in memory rather than a
  persistent database.
- Logout does not permanently erase all server-side memory.
- Semantic caching is restricted to eligible questions.
- Local Qdrant is intended for single-process access.
- Groq usage is subject to API availability and rate limits.
- Retrieved policy text is sent to the external LLM provider.
- CLI and Studio interfaces are development tools and are
  not protected by the Streamlit login gate.
- Public cloud deployment has not been implemented.
- Some documents in `docs/` describe the original architecture
  rather than the current local implementation.

Do not process confidential employee information without
appropriate organizational authorization and privacy controls.

## Future Enhancements

- Multi-user authentication and role-based access control
- Persistent conversation storage
- Server-wide rate limiting
- Independent evidence verification
- Expanded retrieval and hallucination benchmarks
- Automated testing and CI/CD
- Docker-based deployment
- Monitoring dashboards
- Production-grade cloud deployment

## Author

**Prashik Meshram**

B.Tech — Electronics and Computer Science

Shri Ramdeobaba College of Engineering and Management, Nagpur

Interests: Artificial Intelligence, Generative AI,
Agentic AI, Machine Learning and RAG Systems.

## Acknowledgements

Built using the LangChain, LangGraph, Groq, Qdrant,
FastEmbed and Streamlit ecosystems.
