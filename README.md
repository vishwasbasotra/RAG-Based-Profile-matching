# RAG-Based Profile Matching System

An agentic Retrieval-Augmented Generation (RAG) profile matching engine that parses resumes, indexes candidate records into a local vector database, and dynamically scores them against job description criteria with natural language rationales. 

Utilizes **Groq (`llama-3.1-8b-instant`)** for structured LLM parsing and reasoning, along with local embedding and database caching to optimize query response times to **~25 milliseconds**.

---

## 🚀 Key Features

* **File Text Ingestion Pipeline:** Parses and processes documents in `.pdf`, `.docx`, and `.txt` formats safely and handles corruptions defensively.
* **Section-Aware Chunking:** Intelligently identifies section boundaries (e.g., *Education*, *Experience*, *Skills*, *Projects*) to segment documents without losing paragraphs or key contextual sentences.
* **Hybrid Metadata Extraction:** Combines local regular expressions with LLM calls (via Groq/OpenAI) to extract key profile components: Candidate Name, Skills, Years of Experience, and Highest Education level.
* **Hybrid Scoring Engine:** Consolidates semantic match similarity, skills overlap, and experience criteria into a weighted score out of 100:
  $$\text{Final Score} = (\text{Semantic Similarity} \times 0.50) + (\text{Skill Match} \times 0.30) + (\text{Experience Match} \times 0.20)$$
* **Experience Hard-Filters:** Automatically drops or penalizes candidates lacking must-have experience parameters (e.g., excluding candidates with < 5 years of experience from senior JDs).
* **LLM Cache Layer:** Caches remote LLM parses and reasoning summaries in memory to prevent duplicate API requests and bypass Groq `429 Too Many Requests` API rate limit constraints.
* **Performance Dashboard:** Includes a detailed Jupyter notebook benchmarking parser speed, query latencies, score distributions, and recall metrics.

---

## 📂 Project Directory Structure

```text
RAG Based Profile matching/
├── data/
│   ├── resumes/            # Candidate resumes (PDF/TXT)
│   └── job_descriptions/   # Target job descriptions
├── docs/
│   ├── problemStatement.md # Ingestion requirements
│   ├── architecture.md    # Diagrams and data flows
│   ├── instructions.md    # Step-by-step execution guide
│   ├── implementationPlan.md # Developmental phase log
│   ├── edgecase.md        # Risk mitigation matrix
│   └── eval.md            # Success criteria checklist
├── notebooks/
│   └── experimentation.ipynb # Jupyter metrics notebook
├── src/
│   ├── __init__.py
│   ├── resume_rag.py       # Part A: Processing & ingestion pipeline
│   ├── job_matcher.py      # Part B: Query retrieval & matching engine
│   ├── generate_test_data.py # Mock dataset builder (35 resumes, 6 JDs)
│   └── run_eval_tests.py   # System integration evaluation suite
├── chroma_db/              # Locally persistent vector DB (ChromaDB)
├── requirements.txt        # System library requirements
├── .env                    # System API keys and paths
└── README.md
```

---

## ⚡ Quickstart Guide

### 1. Installation & Environment Setup
Install dependencies:
```bash
pip install -r requirements.txt
```
Copy `.env.template` to `.env` and fill in your `GROQ_API_KEY`:
```bash
copy .env.template .env
```

### 2. Generate Sample Dataset (Optional)
Generate a mock corpus of 35 resumes and 6 JDs:
```bash
python src/generate_test_data.py
```

### 3. Ingest and Index Resumes
Parse and upload candidate files into the vector database:
```bash
python src/resume_rag.py
```

### 4. Run Profile Matching
Match candidates against a specific job description:
```bash
python src/job_matcher.py --jd "data/job_descriptions/jd_python_backend.txt" --k 5
```
*To run without Groq LLM reasoning (using fast local heuristics to completely skip remote requests):*
```bash
python src/job_matcher.py --jd "data/job_descriptions/jd_python_backend.txt" --k 5 --skip-llm
```

### 5. Running Experiments
To view benchmark plots and evaluate system recall accuracy:
```bash
jupyter notebook
```
Open and execute [notebooks/experimentation.ipynb](notebooks/experimentation.ipynb).

---

## 📊 Benchmarks Summary
* **Query Match Latency (Warmed Cache):** **~25 ms**
* **System Accuracy (Recall @ 10):** **100%**
* **Ingestion Scaling:** 35 resumes successfully indexed into 175 semantic database chunks.

For detailed project deployment instructions, see the full [Project Execution Guide](docs/instructions.md).
