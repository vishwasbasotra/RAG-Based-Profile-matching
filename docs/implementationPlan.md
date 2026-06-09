# Phase-wise Implementation Plan: RAG-Based Profile Matching System

This document outlines the step-by-step development process for constructing the profile matching system. It details file allocations, directory configuration, implementation phases, and test check-ins.

---

## Phase 1: Workspace Setup & Dependency Installation
Establish the repository architecture and set up development requirements.

### 1.1 Target Directory Layout
We will construct the following layout in the workspace:
```text
RAG Based Profile matching/
├── data/
│   ├── resumes/            # Input folder for 30+ PDF/TXT resumes
│   └── job_descriptions/   # Target JDs (5+ JDs for testing)
├── docs/
│   ├── problemStatement.md
│   ├── architecture.md
│   ├── edgecase.md
│   ├── eval.md
│   └── implementationPlan.md
├── notebooks/
│   └── experimentation.ipynb # Jupyter notebook for analysis & evaluations
├── src/
│   ├── __init__.py
│   ├── resume_rag.py       # Part A: Pipeline & DB ingestion
│   └── job_matcher.py      # Part B: Query retrieval engine
├── chroma_db/              # Local persistent vector database directory
├── requirements.txt        # Dependency configuration
├── .env                    # System API keys & parameters
└── .gitignore
```

### 1.2 Development Dependencies
We will list and install the following libraries inside [requirements.txt](file:///d:/Learning/Assignment%20Projects/RAG%20Based%20Profile%20matching/requirements.txt):
* **Vector Indexing & Retrieval:** `chromadb`
* **File Text Extraction:** `pypdf`, `python-docx`
* **Embeddings & LLM SDKs:** `groq`, `openai`, `sentence-transformers`
* **Experimentation & Metrics:** `jupyter`, `pandas`, `numpy`, `scikit-learn`, `matplotlib`
* **Application Utilities:** `python-dotenv`, `pydantic`


---

## Phase 2: RAG Pipeline Setup (Part A - `resume_rag.py`)
Implement document processing, section boundary chunking, metadata retrieval, and indexing.

### 2.1 File Parser Development
* Implement a parser supporting `.pdf`, `.docx`, and `.txt` documents.
* Standardize inputs into text streams associated with original filenames.

### 2.2 Section-Aware Chunker
* Construct a chunker that detects key headers (e.g., *Education*, *Experience*, *Skills*, *Projects*).
* Group text fragments dynamically so that sentences within sections remain intact, preventing loss of context.

### 2.3 Metadata Extractor
* Implement a parser to extract structured metadata:
  * **Candidate Name:** Retrieved from the headers.
  * **Skills:** Parsed using regular expressions or semantic entity recognition.
  * **Years of Experience:** Extracted using timeline date offsets.
  * **Education:** Highest degree achieved.
* **Option A (Local):** Regex/Pattern dictionary.
* **Option B (API):** LLM-based structured JSON extraction.

### 2.4 Database Ingestion
* Establish a connection to ChromaDB on `./chroma_db`.
* Build embeddings for each section-aware chunk.
* Store candidate document chunks mapped to their structured metadata collections.

---

## Phase 3: Job Matching Engine (Part B - `job_matcher.py`)
Develop the semantic query router, filters, unified scorer, and explanation engine.

### 3.1 Job Description Analysis
* Convert incoming job descriptions (JDs) to high-dimensional embeddings using the same embedding pipeline model.
* Parse the description for critical keywords, required certifications, and years of experience criteria.

### 3.2 Hybrid Retrieval Pipeline
* **Semantic Retrieval:** Execute vector query queries against ChromaDB to find the top $K=10$ candidate chunks.
* **Keyword Matching:** Scan candidates for critical must-have keywords.
* **Filter Constraints:** Filter DB results or post-process retrieved profiles using metadata conditions (e.g., minimum experience years).

### 3.3 Weighted Scoring Engine
* Calculate a final match score between `0` and `100` using:
  
  $$\text{Final Score} = (\text{Semantic Similarity} \times 0.50) + (\text{Skill Match} \times 0.30) + (\text{Experience Match} \times 0.20)$$

* Implement hard-filtering rules that penalize or drop profiles lacking critical requirements.

### 3.4 Alignment Explanation
* Group matched candidate paragraphs into relevant excerpts.
* Format human-readable reasoning explaining why the candidate matches each criteria item.

---

## Phase 4: Dataset Collection & Integration Verification
Validate database ingestion scale and query correctness on the full test corpus.

### 4.1 Integration Verification Steps
1. **Curate Resumes:** Gather or generate **30+ diverse resumes** representing various profiles (software engineer, data scientist, product manager, sales, etc.) and save them in `./data/resumes/`.
2. **Curate Job Descriptions:** Prepare **5+ distinct job descriptions** representing different roles and requirements and save them in `./data/job_descriptions/`.
3. **Run Ingestion:** Index all 30+ files into the ChromaDB collection:
   ```bash
   python src/resume_rag.py
   ```
4. **Test matching Queries:** Query the job matcher against each of the 5+ job descriptions:
   ```bash
   python src/job_matcher.py --jd "data/job_descriptions/jd_1.txt"
   ```
5. **JSON Format Verification:** Confirm that all query results conform to the specified output schema in [problemStatement.md](file:///d:/Learning/Assignment%20Projects/RAG%20Based%20Profile%20matching/docs/problemStatement.md).

---

## Phase 5: Jupyter Notebook & Performance Metrics (Est: Day 6-7)
Implement systematic experimentation and benchmark quality parameters.

### 5.1 Jupyter Notebook Development
* Create `notebooks/experimentation.ipynb`.
* Develop cells to perform:
  * Chunk configuration experiments (comparing character splits vs. section-aware chunks).
  * Similarity distance threshold analysis.
  * Extracted metadata review.

### 5.2 Performance Metrics Profiling
* **Accuracy Logging:** Verify search queries retrieve the expected candidates (Recall @ 10 analysis).
* **Latency Benchmarks:** Compute and save average execution latency for:
  - Ingestion: text parsing, embedding generation, and writing to ChromaDB.
  - Query: loading vector database, embedding query, and returning ranked results (< 2.0s goal).
* Generate metric plots (e.g., latency bars, recall trends) directly inside the notebook.

