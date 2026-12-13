# Veritas AI
A local research desk for comparing PDF policies with page-level citations. Built by Dharshan J V.

[Open the hosted PDF workspace](https://veritas-ai-dharshan.onrender.com/) · [Open the interactive demo](https://varahidhar-commits.github.io/Veritas-AI/)

The Render workspace uses BM25, MiniLM vectors, reciprocal rank fusion and cross-encoder reranking with page citations and temporary browser sessions. Compare the two team handbooks using "annual leave". Upload public test documents only (3 MB, 60 pages and 120,000 characters per PDF, six documents including samples). Sessions expire after 15 idle minutes or a process restart. Use one HTTPS worker with backend.hosted:app. The static GitHub Pages demo uses fixed examples. For private PDFs use the local app with cloud generation off.

### Hosted search and optional generation

The single-worker Render service installs requirements-hosted.txt alongside FastAPI, Uvicorn, PyMuPDF and python-multipart. It downloads quantized ONNX models on startup and uses BM25 while warming up. To limit CPU usage, vector search operates on a lexical shortlist of 32 passages plus up to eight per selected document. This can miss paraphrases in larger collections. Analytics reports a separate local benchmark.

Bedrock is disabled by default. To enable owner-only generation, set AWS_REGION, BEDROCK_MODEL_ID, AWS_BEARER_TOKEN_BEDROCK and a separate random VERITAS_OWNER_TOKEN (at least 32 characters) in the hosting environment. Never commit secrets. Only enter the app owner token in the browser prompt. Opting in sends the question and retrieved excerpts to AWS and may incur charges. The service allows one generation attempt per 30 seconds per process. This is not a spending cap. Tests mock Bedrock and do not establish live AWS access.

## What to try
Compare two versions of a handbook, inspect each source page, then check how ranking changes with a cross-encoder. The included demo generator creates three fictional PDFs. Local search works without an AWS account.

## Clean setup (PowerShell, Python 3.14)
    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe -m backend.demo
    .\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8019

Open http://127.0.0.1:8019 after startup. On Windows, use Start-Veritas.cmd for subsequent launches. The browser build is included. To change React, run npm install --legacy-peer-deps and npm run build inside frontend. The first index build downloads MiniLM and the cross-encoder if not cached. VERITAS_CACHE selects the model folder. RAM index resets on restart or document changes. Use one worker.

## Two-minute demo
1. Ask "What is the training budget?" and expand S1. Open page 1 to check the 800-credit passage.
2. Compare the 2025 and 2026 team handbooks using "Compare annual leave entitlements". The examples show 15 and 18 days respectively. Open the cited pages to inspect the replacement clause.
3. Ask "Mars population" to see the insufficient-evidence path. Explore the topic map and request timings.
4. Use Documents to add a non-sensitive selectable-text PDF. Build the index again. Removing a document deletes its workspace copy.

## Architecture
PyMuPDF reads page text. The chunker uses 500 characters and 100 overlap within each page. BM25 ranks words, MiniLM embeds meaning, and in-memory Qdrant searches by cosine similarity. Reciprocal rank fusion merges candidates before cross-encoder ranking. For comparison the API selects one excerpt per document and falls back to lexical overlap if one document is missing from the candidates. The React UI and FastAPI share one origin. API docs are at /docs.

Local mode quotes passages and uses a simple word overlap check. It can miss paraphrases or return irrelevant results. Topic map uses term frequency across passages. Run python -m backend.graph.knowledge_graph for a standalone interactive keyword network. Neither graph infers real-world relationships.

## Optional generation
To enable the Bedrock checkbox set AWS_REGION and BEDROCK_MODEL_ID in a local .env and authenticate through the AWS credential chain. For example use ap-southeast-1 and apac.amazon.nova-lite-v1:0 if available to your account. Do not put keys in source. Enabling generation sends selected PDF excerpts and questions to AWS and may incur charges. The legacy rag_pipeline CLI uses AWS directly. Use the web app for local mode.

Generated citations are checked against source IDs. Maximum embedding similarity is a heuristic, not entailment. Comparison relies on the selected excerpts and cannot establish which policy is binding. Regex checks are limited. This single-user prototype has no authentication or tenant isolation. Keep it on loopback and use trusted, non-sensitive documents. No OCR.

## Reproduce
    python -m unittest discover -s tests -v
    python -m backend.benchmark

Eight synthetic questions each have one labeled passage among twelve. Vector and hybrid each ranked 7/8 first. Reranking placed 8/8 first, with and without a lexical gate. All four retrieved 8/8 in the first three. The fourth arm checks word overlap, not generated-answer verification. See benchmark.json for single-run timings excluding model startup. The small fixture set cannot establish real-world accuracy, hallucination rates or cost savings. Future evaluation should add human-labeled conflicting, unanswerable and paraphrased questions.

## Local Docker trial
    docker build -t veritas-local .
    docker run --rm -p 127.0.0.1:8019:8019 veritas-local

Container changes disappear on removal. Docker and GitHub Actions are supplied as configurations and were not executed. Do not publish private PDF data or .env files.

On memory-constrained computers stop the app with Ctrl+C before running tests or benchmarks. Each process loads its own models. Avoid concurrent servers.
Generated numerical claims are screened against numbers in their sentence-level citations. This conservative text check can miss unit or context errors and reject different formatting. The six citation tests use identical simulated embeddings to isolate this rule.
