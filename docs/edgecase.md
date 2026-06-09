# Edge Case Analysis: RAG-Based Profile Matching System

This document outlines potential edge cases that may arise during the execution of both the Ingestion Pipeline (Part A) and the Job Matching Engine (Part B), providing technical handling strategies for each.

---

## 1. Document Parsing & Text Ingestion Edge Cases

| Edge Case | Description | Mitigation Strategy |
| :--- | :--- | :--- |
| **Scanned Resumes (Image-only PDFs)** | PDF resumes that contain only images without embedded text (scanned documents). | Integrate a basic OCR fallback (e.g., `pytesseract` or `pdfplumber` with image checking) or log an error requiring a machine-readable document. |
| **Multi-Column Resumes** | Resumes split into two columns (common in modern layouts). A standard parser might read lines horizontally across columns, mixing content. | Use layout-aware PDF extraction (e.g., `pdfplumber` or `pymupdf` page layout structures) instead of simple character streams. |
| **Special Characters & Encoding** | Unicode characters, emojis, or non-standard fonts causing encoding exceptions. | Read text with standard encoding fallbacks (e.g., `utf-8` with error handling `replace` or `ignore`). |

---

## 2. Chunking & Metadata Extraction Edge Cases

| Edge Case | Description | Mitigation Strategy |
| :--- | :--- | :--- |
| **Missing or Custom Headers** | Resumes that do not use standard headers (e.g., using "Where I've Been" instead of "Work Experience"). | Use semantic header mapping or let the LLM Metadata Extractor detect section types regardless of the exact title string. |
| **Ambiguous Date Formats** | Job timelines formatted as "01/20 - 05/22", "2018 - 2021", or "May 2019 to Present" making Experience calculation difficult. | Apply structured parsing libraries (e.g., `dateutil`) or prompt the extraction LLM to compute the exact total years of experience float value. |
| **Extreme Document Length** | Extremely brief (one-paragraph) resumes or bloated (10-page) academic CVs. | For short documents, bypass chunking and treat as one section. For long documents, enforce chunk-size limits to avoid exceeding embedding token limits. |
| **Missing Candidate Information** | Resumes missing contact name, education details, or explicit skills listings. | Assign default placeholders (e.g., `"Unknown Candidate"`, `[]` for skills) and prevent the indexing pipeline from throwing unhandled `None` type errors. |

---

## 3. Embedding & Vector Database Edge Cases

| Edge Case | Description | Mitigation Strategy |
| :--- | :--- | :--- |
| **Duplicate Submissions** | Re-running the ingestion pipeline on a resume file that has already been indexed. | Upsert documents using a deterministic hash of the file path/content as the document ID in ChromaDB, preventing double-counting. |
| **Too Many Skills Metadata** | Large metadata payloads causing indexing delays or query parsing errors in ChromaDB. | Deduplicate skills and limit metadata skills array length (e.g., max 30 skills) to ensure efficient database indexing. |
| **Embedding Rate Limits** | High volume of ingestion requests triggering OpenAI/Cohere API rate limits. | Implement batching with exponential backoff logic inside the embedding client wrapper. |

---

## 4. Job Matching Engine Edge Cases

| Edge Case | Description | Mitigation Strategy |
| :--- | :--- | :--- |
| **Vague or Short JDs** | Recruiter inputs a single word or extremely brief JD (e.g., "Python developer"). | Throw a schema validation warning requesting more details, or return broader semantic results. |
| **Synonyms & Acronyms** | Candidate lists "JS" but JD requires "JavaScript"; or candidate lists "Golang" but JD requires "Go". | Map tech stacks to normalized lists, or leverage semantic vector similarity (which matches synonyms closely) instead of relying solely on keyword matching. |
| **No Candidates Match Hard Filters** | When a JD demands "7+ years experience" and the highest indexed candidate has 4 years. | Return an empty list (`[]`), or return candidates with a warning label ("No candidates met all must-have filters") and lower match scores. |
| **Score Inflation/Deflation** | Scoring functions producing scores clustered too close to 100 or 0. | Apply min-max normalization or sigmoid functions to distribute scores across a useful spectrum. |

---

## 5. Large Dataset & Metrics Analysis Edge Cases

| Edge Case | Description | Mitigation Strategy |
| :--- | :--- | :--- |
| **Corrupt or Unparseable Files in Batch** | When scaling ingestion to **30+ resumes**, a single corrupt PDF/docx file can crash the entire pipeline run. | Use a `try-except` block inside the loop, logging errors for unparseable documents while successfully continuing to index valid resumes. |
| **Ingestion Performance Slowdowns** | Sequential processing of 30+ resumes sequentially creating lag. | Implement threaded parsing or batched database inserts to parallelize parsing and network calls. |
| **Notebook Path Inconsistencies** | Jupyter Notebook executed from `notebooks/` directory might use incorrect relative paths to read resumes from `data/resumes/`. | Initialize paths dynamically using project-root detection (`git root` or checking path existence relative to the notebook). |
| **Metric Bias due to Small JD Pool** | Evaluating accuracy metrics (Recall, Precision) on only **5 job descriptions** can lead to statistical outliers or overfitting. | Run multiple test variations for each JD, shuffle resume search ranks, and verify baseline random-retrieval scores to calibrate evaluation calculations. |

