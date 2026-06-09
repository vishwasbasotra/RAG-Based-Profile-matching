# Evaluation Criteria: RAG-Based Profile Matching System

This document outlines the evaluation criteria, testing checklists, and expected outcomes for each phase of the system's development. Use this file to run phase-wise validation checks.

---

## Phase 1: Workspace Setup & Dependency Installation

### Verification Checklist
- [ ] **Requirements Installation:** Running `pip install -r requirements.txt` succeeds without package version conflicts.
- [ ] **Environment Verification:** Environment variable integration functions correctly. Running a test script successfully reads variables from `.env` using `python-dotenv`.
- [ ] **Target Directories:** Folders `data/resumes/`, `data/job_descriptions/`, `docs/`, and `src/` exist.
- [ ] **Ignore Configurations:** A `.gitignore` file correctly excludes `.env` and `chroma_db/` folders from git tracking.

---

## Phase 2: RAG Pipeline Setup (Part A - `resume_rag.py`)

### Verification Checklist
- [ ] **File Ingestion:** The parsing component processes both `.pdf` and `.txt` files without errors, returning parsed text.
- [ ] **Boundary Preservation:** The chunker correctly splits resumes by headers (e.g., *Education*, *Experience*) and does not slice paragraphs or bullet points in half.
- [ ] **Metadata Accuracy:** The metadata extractor parses Name, Skills, Years of Experience, and Education. Manual inspection of a test candidate shows:
  - Name is correctly isolated.
  - Skills array contains valid key technical terms.
  - Experience years is calculated correctly as a numeric value.
- [ ] **Local Persistence:** ChromaDB stores indexed database data inside the local `./chroma_db/` folder.
- [ ] **Idempotence Check:** Running the pipeline multiple times on the same folder updates/overwrites existing records rather than duplicating matches.

---

## Phase 3: Job Matching Engine (Part B - `job_matcher.py`)

### Verification Checklist
- [ ] **Query Embedding:** Running a Job Description query converts the text query to a vector of matching dimensions to the candidate database collection.
- [ ] **Retrieval Scope:** Database search returns up to $K=10$ candidate matches.
- [ ] **Hybrid Scoring Range:** Combined scores are calculated correctly and reside strictly between `0` and `100`.
- [ ] **Hard Constraint Filters:** 
  - Test JD with `"5+ years Python"`: Candidates with under 5 years Python experience are filtered out or penalised.
  - Test JD with `"must-have: AWS"`: Candidates missing AWS in metadata are excluded from matches.
- [ ] **Excerpt Citation:** The output extracts actual sentences/paragraphs (excerpts) from candidate resume fields corresponding to the matching sections.
- [ ] **Reasoning Quality:** The JSON output contains structural textual reasoning referencing why the profile matches the job requirements.

---

## Phase 4: Integration & Verification

### Verification Checklist
- [ ] **End-to-End Flow:** Executing the ingestion script and then executing matching search queries via CLI completes successfully.
- [ ] **JSON Schema Compliance:** Output JSON perfectly aligns with the requested output format:
  ```json
  {
    "job_description": "...",
    "top_matches": [
      {
        "candidate_name": "John Doe",
        "resume_path": "resumes/john_doe.pdf",
        "match_score": 92,
        "matched_skills": ["Python", "Machine Learning"],
        "relevant_excerpts": ["..."],
        "reasoning": "Strong match for ML experience..."
      }
    ]
  }
  ```
- [ ] **Latency Benchmark:** Searching and returning formatted rankings takes less than 2.0 seconds.
- [ ] **Empty Database Handling:** Running queries when the DB collection is empty returns an empty list `[]` without throwing exceptions.

---

## Phase 5: Deliverables & Metrics Evaluation

### Verification Checklist
- [ ] **Dataset Scale & Diversity:**
  - Folder `data/resumes/` contains at least **30 distinct resume files** of varying experience levels (Junior, Mid, Senior) and technical fields (Backend, Frontend, ML, DevOps, etc.).
  - Folder `data/job_descriptions/` contains at least **5 distinct job descriptions** for testing.
- [ ] **Jupyter Notebook Execution:**
  - The file `notebooks/experimentation.ipynb` is present in the workspace.
  - All notebook cells execute sequentially without errors.
  - The notebook contains comparative analysis (e.g., impact of chunk sizes on retrieval context, embedding similarity distributions).
- [ ] **Retrieval Accuracy Metrics:**
  - Notebook logs evaluation metrics: **Recall @ 10** must exceed 80% on the mock evaluation set.
  - Match relevancy matches manual grading (no completely irrelevant profile should rank highly).
- [ ] **Latency Metrics Dashboard:**
  - Query response latency metrics are tracked and average under 2.0 seconds.
  - Ingestion latency per resume is measured and logged (e.g., average time to chunk, embed, and index a file).

