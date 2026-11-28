# DocuMind AI

**Your Intelligent PDF Question Answering Assistant**

DocuMind AI is a full-stack Retrieval-Augmented Generation (RAG) web application that transforms PDFs into an interactive study and question-answering workspace. It preserves the LangChain + PyPDFLoader + FastEmbed + Qdrant + NVIDIA LLM (`nvidia/nemotron-3.5-lightning-30b-a3b`) RAG pipeline while adding a FastAPI backend, MongoDB Atlas persistence, a structured question-number extraction engine, and a React + Vite + Tailwind CSS dashboard.

---

## Architecture Overview

```text
React + Vite + TypeScript + Tailwind CSS (frontend/)
        │  Axios HTTP (/api/*)
        ▼
FastAPI + Pydantic Backend (backend/app/)
  ├── PDF Extraction Service (PyPDFLoader + page metadata + SHA-256 cache)
  ├── Question-Number Service (structured regex/line parser for Q1., Q.5), Question No. 5, 5., 5), etc.)
  ├── RAG Service (RecursiveCharacterTextSplitter 600/80 + FastEmbedEmbeddings + Qdrant + ChatNVIDIA)
  ├── Storage Layer (LocalDocumentStorage abstraction, S3-ready)
  └── MongoDB Atlas Service (PyMongo metadata & Q&A history collections)
```

- **Frontend** never communicates directly with the NVIDIA API or MongoDB.
- **Document isolation**: Every indexed chunk is tagged with `document_id`, and Qdrant queries filter strictly by `metadata.document_id`.
- **Preserved CLI entry point**: Root `main.py` continues to support terminal RAG queries against `document_loader/STATS.pdf` using the shared backend services.

---

## Project Structure

```text
RAG AI/
├── backend/
│   ├── app/
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── dependencies.py
│   │   ├── main.py
│   │   ├── routes/
│   │   │   ├── documents.py
│   │   │   ├── health.py
│   │   │   ├── history.py
│   │   │   └── qa.py
│   │   ├── schemas/
│   │   ├── services/
│   │   │   ├── document_service.py
│   │   │   ├── history_service.py
│   │   │   ├── pdf_service.py
│   │   │   ├── question_number_service.py
│   │   │   └── rag_service.py
│   │   └── utils/
│   │       ├── errors.py
│   │       ├── logging_config.py
│   │       └── storage.py
│   ├── tests/
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── styles/
│   │   └── types/
│   ├── .env.example
│   ├── package.json
│   └── vite.config.ts
├── document_loader/
│   └── .gitkeep
├── main.py
├── .gitignore
└── README.md
```

---

## Prerequisites

- **Python** 3.11+ (tested with Python 3.14)
- **Node.js** 18+ and **npm**
- **NVIDIA API Key** (from NVIDIA NIM / API Catalog)
- **MongoDB Atlas** cluster connection string (`MONGODB_URI`)

---

## Setup Instructions

### 1. Python Virtual Environment & Backend Dependencies

From the project root (`RAG AI/`):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```

*(On macOS/Linux: `source .venv/bin/activate`)*

### 2. Configure Backend Environment Variables

Copy `backend/.env.example` to `backend/.env` and set your real credentials:

```env
NVIDIA_API_KEY=your_real_nvidia_api_key
NVIDIA_MODEL=nvidia/nemotron-3.5-lightning-30b-a3b
MONGODB_URI=mongodb+srv://<username>:<password>@<cluster-url>/?retryWrites=true&w=majority
MONGODB_DB_NAME=documind_ai
ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

**Important Notes:**
- **MongoDB Atlas**: Ensure your Atlas cluster has Network Access enabled for your IP address and a database user with read/write permissions on `documind_ai`.
- **NVIDIA API**: Never place `NVIDIA_API_KEY` inside `frontend/.env` or commit `.env` files to version control.

### 3. Frontend Dependencies & Configuration

```powershell
cd frontend
npm install
```

Optionally copy `frontend/.env.example` to `frontend/.env` if your backend runs on a non-default URL:

```env
VITE_API_BASE_URL=http://localhost:8000
```

---

## Running the Application

Start the **Backend** and **Frontend** in two separate terminals:

### Terminal 1 — Backend (FastAPI + Uvicorn)

From the project root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --app-dir backend
```

Backend API will run at `http://localhost:8000` (interactive docs at `http://localhost:8000/docs`).

### Terminal 2 — Frontend (React + Vite)

From `frontend/`:

```powershell
npm run dev
```

Frontend will run at `http://localhost:5173`.

### Optional — CLI Mode (`main.py`)

If `document_loader/STATS.pdf` is present and `NVIDIA_API_KEY` is configured:

```powershell
.\.venv\Scripts\python.exe main.py
```

---

## Usage Guide

1. **Upload a PDF**: Drag and drop a PDF file (or click **Browse Files**) in the **Document Workspace** card. The backend validates file type, size, and PDF headers, extracts page-aware text with `PyPDFLoader`, stores metadata in MongoDB, and indexes 600-character chunks (80-character overlap) into Qdrant using `FastEmbedEmbeddings`.
2. **Ask by Question Number (Mode 1)**: Enter a positive integer (e.g. `5`) under **Enter Question Number** and click **Find and Answer Question**. DocuMind AI extracts the full question text (handling `Q5.`, `Q.5)`, `Question No. 5`, `5.`, `5)`, and multi-line questions), retrieves supporting passages, generates a grounded answer, and saves the interaction in MongoDB. If multiple questions match the same number, select the intended candidate to confirm.
3. **Ask Anything (Mode 2)**: Type any free-text question in the **Ask Anything** box and press `Enter` (`Shift+Enter` for a newline).
4. **View History**: Click any item in **Recent History** or visit the **History** page to inspect saved answers and source citations.

---

## Running Automated Tests

Automated backend tests mock external NVIDIA LLM and MongoDB calls so they run offline without real API keys:

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests -v
```

Frontend typecheck and production build:

```powershell
cd frontend
npm run build
```

---

## Troubleshooting

- **Backend Disconnected in UI**: Confirm FastAPI is running on port `8000` and `ALLOWED_ORIGINS` includes `http://localhost:5173`.
- **MongoDB Connection Error (503)**: Check `MONGODB_URI` in `backend/.env` and verify your IP is whitelisted in MongoDB Atlas Network Access.
- **NVIDIA API Error / Rate Limit (429/502)**: Verify `NVIDIA_API_KEY` in `backend/.env` and ensure your NVIDIA NIM credits/rate limit are active.
- **No Extractable Text Error (400)**: Scanned image-only PDFs without embedded text cannot be read by `PyPDFLoader`. Use a text-based PDF or run OCR first.
- **Question Number Not Found (404)**: Verify the question uses a recognizable numbering format (`Q5.`, `Question 5`, `5.`, `5)`) and is not purely embedded inside a table or paragraph.

---

## Security Considerations

- All secrets (`NVIDIA_API_KEY`, `MONGODB_URI`) live strictly on the backend and are masked in logs.
- Uploaded filenames are sanitized and stored under UUID-prefixed storage keys to prevent path traversal and collisions.
- Model responses are rendered safely via `react-markdown` without raw HTML injection.
- CORS is restricted to configured origins (`ALLOWED_ORIGINS`).
