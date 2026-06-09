# System Architecture: RAG-Based Profile Matching System

This document outlines the detailed system architecture, component layout, and data flow for the RAG-Based Profile Matching System. It serves as a guide for implementing [resume_rag.py](file:///d:/Learning/Assignment%20Projects/RAG%20Based%20Profile%20matching/resume_rag.py) (Part A) and [job_matcher.py](file:///d:/Learning/Assignment%20Projects/RAG%20Based%20Profile%20matching/job_matcher.py) (Part B).

---

## 1. High-Level Architecture Overview

The system is split into two primary pipelines:
1. **The Ingestion & RAG Setup Pipeline (Part A):** Processes incoming resume files (PDF/TXT), extracts metadata, chunks text intelligently by logical section, embeds each chunk, and stores it in a persistent Vector Database with structured metadata fields.
2. **The Job Matching & Retrieval Pipeline (Part B):** Accepts a job description, extracts key requirements/skills, transforms the description into an embedding query, runs a hybrid search (semantic + exact keyword/metadata filters), scores/ranks candidates, and formats the output as structured JSON.

```mermaid
graph TB
    subgraph Part A: Ingestion Pipeline
        Resumes[Resumes: PDF/TXT] --> Parser[Document Parser]
        Parser --> Chunker["Section-Aware Chunker (Education, Experience, Skills)"]
        Chunker --> MetadataExt["Metadata Extractor (LLM or Heuristic/NER)"]
        Chunker --> Embedder["Embedding Generator (OpenAI/HuggingFace/Cohere)"]
        MetadataExt --> VectorDB[("ChromaDB / Vector Store")]
        Embedder --> VectorDB
    end

    subgraph Part B: Job Matching Engine
        JD[Job Description] --> JDEmbedder["Embedding Generator"]
        JD --> JDExtractor["Keyword & Hard-Filter Extractor"]
        JDEmbedder --> Query["Vector DB Query"]
        JDExtractor --> Query
        VectorDB --> Query
        Query --> Filter["Hard-Filter Verification (e.g. Years of Exp)"]
        Filter --> Scorer["Hybrid Scoring Engine (0 - 100 Scale)"]
        Scorer --> Reasoner["Reasoning & Alignment Generator"]
        Reasoner --> Output["JSON Response"]
    end
```

---

## 2. Ingestion & RAG Setup Pipeline Details ([resume_rag.py](file:///d:/Learning/Assignment%20Projects/RAG%20Based%20Profile%20matching/resume_rag.py))

### Document Parser & Section-Aware Chunker
- **Parser:** Extract text from resume formats (like PDF, DOCX, TXT) using robust extraction libraries (e.g., `pypdf`, `pymupdf`, or `pdfplumber`).
- **Section-Aware Chunker:** Traditional recursive character chunkers can slice educational history or jobs in half, destroying vital structural relationships. Our chunker will detect section headers (e.g., "Professional Experience", "Education", "Projects", "Technical Skills") and split on section boundaries or keep section boundaries intact.

### Metadata Extraction Engine
To provide robust filtering, a structured metadata schema is extracted per resume:
- **Candidate Name:** Extracted from the top section of the resume.
- **Skills:** A normalized list of programming languages, tools, frameworks, and methodologies.
- **Years of Experience:** Calculated from dates in the job history section.
- **Education:** Highest degree attained and university name.

This extraction can be powered by:
- A local Regex/NLP rule engine (fast, deterministic).
- An LLM-based structured extractor (e.g., using Groq API tool calling or structured JSON outputs) for high accuracy.

### Vector DB Schema (ChromaDB)
For each chunk, the vector store stores:
- **Vector Embedding:** High-dimensional vector representation of the text chunk (e.g., 384 dimensions for HuggingFace `all-MiniLM-L6-v2` or 1536 dimensions for OpenAI `text-embedding-3-small`).
- **Document Text Content:** The raw text segment.
- **Metadata Document:**
  ```json
  {
    "candidate_name": "John Doe",
    "resume_path": "resumes/john_doe.pdf",
    "skills": ["Python", "Machine Learning", "PyTorch"],
    "experience_years": 6,
    "education": "Master of Science in Computer Science",
    "section": "Experience"
  }
  ```

---

## 3. Job Matching Engine Details ([job_matcher.py](file:///d:/Learning/Assignment%20Projects/RAG%20Based%20Profile%20matching/job_matcher.py))

### Semantic Search & Hybrid Retrieval
A job description contains two types of requirements:
1. **Semantic/Soft Requirements:** Contextual descriptions of responsibilities ("Collaborate with stakeholders to optimize data pipelines").
2. **Hard/Keyword Requirements:** Specific tools or credentials ("Must-have: 5+ years experience in Python", "AWS certified").

Our hybrid query flow ensures we capture both:
1. **Dense Search:** Embedding of the entire job description is queried against the vector database to retrieve the top $K$ semantic matches.
2. **Sparse Search & Metadata Filtering:** Filters are applied to the vector query (e.g., database filters matching `experience_years >= target` or checking skill sets in the metadata).

### Scoring, Ranking & Hard Filters
The engine computes a final score for each candidate using a weighted combination:

$$\text{Final Score} = w_1 \cdot \text{Semantic Score} + w_2 \cdot \text{Skill Match Score} + w_3 \cdot \text{Experience Alignment}$$

* **Hard Filter Check:** Before scoring, verify hard requirements. If a job description demands `"5+ years Python"`, and a candidate has `3`, the engine can either filter them out completely or deduct a massive penalty.
* **Skill Match Score:** Intersection of required skills in the Job Description with extracted candidate skills in the metadata.
* **Reasoning Generator:** Evaluates matches per section (e.g., "The candidate's 'Experience' section mentions 4 years of Python and Pandas, which aligns directly with the requirement for backend data engineering").

---

## 4. Component Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    actor Recruiter as User / Recruiter
    participant JM as job_matcher.py
    participant DB as ChromaDB
    participant LLM as Extraction / Reasoning LLM

    Recruiter->>JM: Input Job Description (JD) & Must-Haves
    activate JM
    JM->>LLM: Parse JD for Must-Haves & Required Skills
    LLM-->>JM: Structured JD Requirements (Skills, Min Exp)
    JM->>JM: Generate JD Text Embedding
    
    JM->>DB: Query Top 10 Similar Resumes + Apply Experience/Skill Filters
    DB-->>JM: Top Resume Chunks & Associated Metadata
    
    loop For Each Candidate Match
        JM->>JM: Compute Composite Match Score (0 - 100)
        JM->>LLM: Pass JD Requirements & Candidate Chunks/Excerpts
        LLM-->>JM: Generate Structured Reasoning (Strengths, Gap Analysis)
    end
    
    JM->>Recruiter: Formatted JSON Response (Matches & Reasoning)
    deactivate JM
```

---

## 5. Experimentation & Evaluation Framework

To measure design decisions (such as chunk size, similarity metrics, and LLM extraction quality), we implement an experimentation and evaluation workflow:

### Experimentation Notebook (`notebooks/experimentation.ipynb`)
- **Interactive Prototyping:** A playground to test alternative chunking thresholds (character overlap, recursive split vs. layout-aware).
- **Model Evaluation:** Performance comparison of different embedding representations (e.g. comparing local `sentence-transformers` vs. cloud models) and retrieval configurations.
- **Dataset Execution:** Automated execution runs over the **30+ resume profiles** using **5+ job descriptions** to construct ground-truth matching baselines.

### Performance Metrics Setup
1. **Retrieval Accuracy:**
   - **Recall @ K ($K=10$):** Measures what percentage of relevant candidates are retrieved.
   - **Precision @ K ($K=10$):** Measures the relevance density of retrieved candidates.
   - **MRR (Mean Reciprocal Rank):** Evaluates how close the best candidate is to the top retrieval slot.
2. **System Latency:**
   - **Ingestion Latency:** Time taken to parse and embed a single resume (important for document-upload scaling).
   - **Search Query Latency:** Total response time of the Job Matching Engine (target < 2.0 seconds for user experience).

