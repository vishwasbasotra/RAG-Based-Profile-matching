# Project Execution Guide: RAG-Based Profile Matching System

This guide outlines the steps required to set up, populate, run, and evaluate the RAG-based profile matching engine.

---

## 1. Prerequisites
Ensure you have the following installed on your system:
* **Python 3.9+**
* An active internet connection (to download sentence-transformer weights and query remote LLM APIs)

---

## 2. Setup & Installation

### Step 2.1: Install Dependencies
Open your terminal in the project root directory and run:
```bash
pip install -r requirements.txt
```

### Step 2.2: Configure Environment Variables
1. Copy the `.env.template` file to create a `.env` file:
   ```bash
   copy .env.template .env
   ```
2. Open `.env` and fill in your API key details. The system prefers **Groq** for structured parsing and reasoning, but will fallback to OpenAI or local regex heuristics:
   ```env
   # Add your Groq API Key
   GROQ_API_KEY="your-groq-api-key"
   GROQ_LLM_MODEL="llama-3.1-8b-instant"

   # Vector database storage path
   CHROMA_DB_PATH="./chroma_db"

   # Embedding configuration (local sentence-transformers or remote OpenAI)
   EMBEDDING_PROVIDER="local"
   EMBEDDING_MODEL_NAME="all-MiniLM-L6-v2"
   ```

---

## 3. Data Population

If you do not have active resumes or job descriptions, you can generate a mock dataset of **35 candidate resumes (PDF/TXT)** and **6 job descriptions** by running the data generation script:
```bash
python src/generate_test_data.py
```
This will populate:
* `./data/resumes/`
* `./data/job_descriptions/`

---

## 4. Run the Ingestion Pipeline (Part A)

Index the resumes into the locally persistent ChromaDB vector store. This parses files, chunks sections, extracts metadata, builds embeddings, and stores vectors:
```bash
python src/resume_rag.py
```

---

## 5. Run the Profile Matching Engine (Part B)

Query the engine with a job description to retrieve and rank candidates with a consolidated weighted score (0-100) and fit explanations.

### Run with Remote LLM Features (Default)
Extracts requirements and builds natural language rationale using Groq:
```bash
python src/job_matcher.py --jd "data/job_descriptions/jd_python_backend.txt" --k 5
```

### Run with Local Heuristics only (Skip LLM)
Skips remote API calls to run extremely fast (milliseconds) and avoid hitting API rate limits:
```bash
python src/job_matcher.py --jd "data/job_descriptions/jd_python_backend.txt" --k 5 --skip-llm
```

---

## 6. Run Experimentation & Metrics (Jupyter Notebook)

Launch the Jupyter notebook interface to analyze ingestion benchmarks, query latencies, score distributions, and accuracy (Recall @ K) metrics:
```bash
jupyter notebook
```
Double-click `notebooks/experimentation.ipynb` and run all cells sequentially.

---

## 7. Run Automated System Tests

To verify layout correctness, metadata schemas, score bounds, and experience hard filters, execute the validation test suite:
```bash
python src/run_eval_tests.py
```
