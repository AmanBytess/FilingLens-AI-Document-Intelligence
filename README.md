# FilingLens – AI-Powered Financial Document Intelligence

FilingLens is a runnable portfolio project for uploading company annual reports, extracting PDF text and tables, indexing the content, asking questions, and viewing answers with page-level evidence.

## What works out of the box

- FastAPI backend and browser-based dashboard.
- MySQL database (Docker Compose).
- PDF upload, text extraction, basic table extraction, and page-level storage.
- Keyword-based document retrieval with page citations.
- Financial metric extraction for common labels such as revenue, profit, total assets, and borrowings.
- Deterministic percentage-change calculation between two extracted values.
- Optional OpenAI-powered answer generation. Without an API key, the app still works using a local extractive answer mode.
- Docker Compose deployment.

> Important: This is a learning/portfolio MVP, not an audited financial-analysis product. PDF layouts vary. OCR is optional and requires Tesseract to be installed separately. Always verify extracted values against the original filing.

## Requirements

### Easiest option: Docker Desktop
- Docker Desktop with Docker Compose.
- Windows 10/11, macOS, or Linux.
- A modern browser.

Docker Desktop is free for personal use, education, and qualifying small businesses under Docker's current terms. Check Docker's licensing page if using it commercially in an organization.

### Run without Docker
- Python 3.11+
- MySQL 8+
- Optional: Tesseract OCR for scanned PDFs.

## Start with Docker

1. Extract this ZIP.
2. Open a terminal in the `FilingLens` folder.
3. Copy `.env.example` to `.env`.
4. Run:

```bash
docker compose up --build
```

5. Open http://localhost:8000

The database is initialized automatically when the app starts.

To stop:

```bash
docker compose down
```

To stop and delete the database volume:

```bash
docker compose down -v
```

## Run locally without Docker

1. Create a MySQL database and user.
2. Copy `.env.example` to `.env`.
3. Set `DATABASE_URL` to your MySQL connection string, for example:

```env
DATABASE_URL=mysql+pymysql://filinglens:filinglens123@localhost:3306/filinglens
```

4. Create a virtual environment and install dependencies:

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Optional AI answers

To enable LLM-assisted responses, add an OpenAI API key to `.env`:

```env
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4o-mini
```

Restart the app. Without a key, FilingLens uses local retrieval and extractive answers. An API key is not included and API usage may incur charges.

## Optional OCR for scanned PDFs

Install Tesseract OCR and ensure `tesseract` is on your PATH. Then set:

```env
ENABLE_OCR=true
```

If Tesseract is missing or OCR fails, the app falls back to the text available in the PDF. Scanned-only PDFs may produce little or no extracted text without OCR.

## How to use

1. Open the dashboard.
2. Upload a PDF annual report.
3. Wait for processing to finish.
4. Select the document and ask a question.
5. Inspect the cited page snippets under the answer.
6. Use the Financial Metrics panel to view extracted values.

Try questions such as:
- What is the revenue?
- What was the profit after tax?
- What are the total borrowings?
- What does the report say about total assets?

The exact results depend on the uploaded report's wording and layout.

## Project structure

```text
FilingLens/
├── app/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── services/
│   │   ├── document_processor.py
│   │   ├── retrieval.py
│   │   └── answer_engine.py
│   └── static/
│       └── index.html
├── uploads/
├── .env.example
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## Limitations and next improvements

- Financial labels and values are extracted using transparent heuristics, not a trained financial statement parser.
- Keyword retrieval is used by default. Add embeddings/vector search for semantic retrieval.
- OCR quality depends on scan resolution, language, and table layout.
- The demo does not provide authentication or multi-tenant isolation.
- For production, add background jobs, file-size limits, malware scanning, access controls, migrations, monitoring, and stronger validation.

## Suggested demo talking points

- Why the LLM is optional: the product remains usable without a paid API.
- Why citations matter: every answer should be traceable to a source page.
- Why calculations are deterministic: financial arithmetic should not be delegated to a language model.
- How to improve it: table-aware extraction, confidence scoring, semantic retrieval, and human review.
