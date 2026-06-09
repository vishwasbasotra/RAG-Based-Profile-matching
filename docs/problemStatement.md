# RAG-Based Profile Matching System

This document outlines the context, learning objectives, and development requirements for building the Retrieval-Augmented Generation (RAG) Based Profile Matching system.

---

## Project Brief
In recruitment and human resources, matching candidate resumes to job descriptions is a time-consuming but critical task. The objective of this project is to develop a RAG-based profile matching engine. This engine will ingest candidate resumes, extract structured metadata, embed the document sections, store them in a vector database, and rank candidates against a job description using hybrid semantic search and hard filtering rules.

---

## Learning Objectives
* **Implement Document Chunking and Embedding:** Master the techniques of dividing resumes into contextually coherent chunks (e.g., maintaining section boundaries) and translating them into high-dimensional vector representations.
* **Build Vector Databases:** Learn to set up and manage vector indexes (such as ChromaDB, Pinecone, or Weaviate) to support rapid similarity search queries.
* **Create Retrieval Pipelines:** Design search pipelines that combine sparse (keyword/metadata) and dense (semantic/vector) queries to optimize match relevance.
* **Understand Semantic Search:** Understand how cosine similarity and distance metrics function when matching queries to indexed documents.

---

## Assignment Requirements

### Part A: RAG System Setup (50%)
Implement the pipeline setup in [resume_rag.py](file:///d:/Learning/Assignment%20Projects/RAG%20Based%20Profile%20matching/resume_rag.py).

#### 1. Document Processing Pipeline
* **Load Resumes:** Ingest resume files from a source directory using file-loading tools.
* **Intelligent Chunking:** Segment documents such that logical sections (e.g., *Education*, *Experience*, *Skills*) remain grouped and context is preserved.
* **Generate Embeddings:** Interface with embedding models from OpenAI, Cohere, or Hugging Face.
* **Vector Database Storage:** Insert and index chunks within a vector store (ChromaDB, Pinecone, or Weaviate).

#### 2. Metadata Extraction
* **Key Fields Extraction:** Identify and extract essential fields from the resumes:
  * Name
  * Skills
  * Years of Experience
  * Education
* **Metadata Attachment:** Store these extracted keys alongside the vector embeddings in the database to enable combined vector-metadata query routing and filtering.

---

### Part B: Job Matching Engine (50%)
Implement the matching engine logic in [job_matcher.py](file:///d:/Learning/Assignment%20Projects/RAG%20Based%20Profile%20matching/job_matcher.py).

#### 1. Semantic Search & Hybrid Retrieval
* **Query Processing:** Accept a detailed job description (JD) as query text and convert it to a dense vector embedding using the same model as in Part A.
* **Top-K Retrieval:** Fetch the top $K$ ($K=10$) most similar resumes.
* **Hybrid Search:** Combine semantic similarity scores with exact keyword searches for critical or must-have skills specified in the query.

#### 2. Ranking & Scoring
* **Consolidated Scoring:** Compute a normalized match score on a `0-100` scale.
* **Excerpts & Context:** Retrieve the specific parts of the resume that contributed to the match.
* **Match Reasoning:** Explain precisely why the candidate is a strong fit, citing matching sections and skills.
* **Hard Filters:** Enforce constraints (e.g., filter out candidates if they do not meet a hard requirement like *"5+ years Python"*).

---

## Expected Output Format
The system should return candidate matches in a structured JSON response matching the schema below:

```json
{
  "job_description": "...",
  "top_matches": [
    {
      "candidate_name": "John Doe",
      "resume_path": "resumes/john_doe.pdf",
      "match_score": 92,
      "matched_skills": ["Python", "Machine Learning"],
      "relevant_excerpts": ["Over 6 years of experience building Python backend APIs and training machine learning models..."],
      "reasoning": "Strong match for ML experience; possesses more than the required 5 years of Python experience and has worked with PyTorch/TensorFlow."
    }
  ]
}
```

---

## Deliverables
1. **Complete RAG Implementation:** Production-ready source code including document ingestion, chunking, metadata extraction, embedding, vector database management, and query-matching engines ([resume_rag.py](file:///d:/Learning/Assignment%20Projects/RAG%20Based%20Profile%20matching/resume_rag.py) and [job_matcher.py](file:///d:/Learning/Assignment%20Projects/RAG%20Based%20Profile%20matching/job_matcher.py)).
2. **Dataset:** A curated corpus of **30+ diverse resumes** (PDF/TXT formats) and **5+ distinct job descriptions** for testing and matching validation.
3. **Jupyter Notebook:** A comprehensive notebook (`notebooks/experimentation.ipynb`) detailing document chunking experiments, parsing methodologies, embedding evaluations, and search performance analyses.
4. **Performance Metrics:** Concrete measurements of **retrieval accuracy** (e.g., recall at $K$, precision) and **retrieval/scoring latency** under various configuration parameters.

