import os
import re
import json
import logging
from datetime import datetime
from typing import List, Dict, Any, Tuple
from dotenv import load_dotenv

# Set up logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Load configurations
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_LLM_MODEL = os.getenv("GROQ_LLM_MODEL", "llama-3.1-8b-instant")
CHROMA_DB_PATH = os.getenv("CHROMA_DB_PATH", "./chroma_db")
EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "local").lower()
EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2")


# Conditional Imports to avoid runtime crashes if dependencies fail to install
try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None
    logger.warning("pypdf is not installed. PDF parsing will fail.")

try:
    import docx
except ImportError:
    docx = None
    logger.warning("python-docx is not installed. Word document parsing will fail.")

try:
    import chromadb
except ImportError:
    chromadb = None
    logger.warning("chromadb is not installed. Database operations will fail.")

try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    SentenceTransformer = None
    if EMBEDDING_PROVIDER == "local":
        logger.warning("sentence-transformers is not installed. Local embeddings will fail.")

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None
    if EMBEDDING_PROVIDER == "openai":
        logger.warning("openai SDK is not installed. OpenAI embeddings will fail.")

try:
    from groq import Groq
except ImportError:
    Groq = None



class EmbeddingGenerator:
    """Handles embedding generation using either a local SentenceTransformer model or OpenAI API."""
    def __init__(self, provider: str = "local", model_name: str = "all-MiniLM-L6-v2", api_key: str = ""):
        self.provider = provider
        self.model_name = model_name
        self.api_key = api_key
        self.local_model = None
        self.openai_client = None

        if self.provider == "openai":
            if not self.api_key:
                logger.warning("OpenAI API key not set. Falling back to local sentence-transformers.")
                self.provider = "local"
                self.model_name = "all-MiniLM-L6-v2"
            else:
                if OpenAI is None:
                    raise ImportError("openai package required for openai embeddings.")
                self.openai_client = OpenAI(api_key=self.api_key)
                # Set default OpenAI embedding model if model_name is not OpenAI-specific
                if "embedding" not in self.model_name:
                    self.model_name = "text-embedding-3-small"
                logger.info(f"Initialized OpenAI embedding engine with model: {self.model_name}")

        if self.provider == "local":
            if SentenceTransformer is None:
                raise ImportError("sentence-transformers package required for local embeddings.")
            logger.info(f"Loading local SentenceTransformer model: {self.model_name} (this may take a moment)...")
            self.local_model = SentenceTransformer(self.model_name)
            logger.info("Local SentenceTransformer model loaded successfully.")

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        
        if self.provider == "openai" and self.openai_client:
            try:
                response = self.openai_client.embeddings.create(
                    input=texts,
                    model=self.model_name
                )
                return [data.embedding for data in response.data]
            except Exception as e:
                logger.error(f"OpenAI embedding generation failed: {e}. Falling back to dummy vectors.")
                # Return dummy vectors of length 1536
                return [[0.0] * 1536 for _ in texts]
        else:
            if not self.local_model:
                raise ValueError("Local embedding model not loaded.")
            embeddings = self.local_model.encode(texts, convert_to_numpy=True)
            return embeddings.tolist()

    def embed_query(self, text: str) -> List[float]:
        embeddings = self.embed_texts([text])
        return embeddings[0] if embeddings else []


# ==========================================
# FILE TEXT EXTRACTION PIPELINE
# ==========================================

def extract_text_from_pdf(file_path: str) -> str:
    if PdfReader is None:
        raise ImportError("pypdf is required for parsing PDF files.")
    try:
        reader = PdfReader(file_path)
        text = ""
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        return text
    except Exception as e:
        logger.error(f"Error parsing PDF file {file_path}: {e}")
        return ""

def extract_text_from_docx(file_path: str) -> str:
    if docx is None:
        raise ImportError("python-docx is required for parsing Word files.")
    try:
        doc = docx.Document(file_path)
        text = []
        for paragraph in doc.paragraphs:
            text.append(paragraph.text)
        return "\n".join(text)
    except Exception as e:
        logger.error(f"Error parsing DOCX file {file_path}: {e}")
        return ""

def extract_text_from_txt(file_path: str) -> str:
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    except Exception as e:
        logger.error(f"Error parsing TXT file {file_path}: {e}")
        return ""

def extract_text(file_path: str) -> str:
    _, ext = os.path.splitext(file_path.lower())
    if ext == ".pdf":
        return extract_text_from_pdf(file_path)
    elif ext == ".docx":
        return extract_text_from_docx(file_path)
    elif ext == ".txt":
        return extract_text_from_txt(file_path)
    else:
        logger.warning(f"Unsupported file extension: {ext} for path {file_path}")
        return ""


# ==========================================
# SECTION-AWARE CHUNKER
# ==========================================

# Standard headers found in resumes
SECTION_HEADERS = [
    "education", "academic", "studies",
    "experience", "work history", "employment", "professional history", "career", "work experience",
    "skills", "technical skills", "technologies", "expertise", "core competencies",
    "projects", "academic projects", "key projects",
    "certifications", "certs", "achievements", "awards",
    "summary", "profile", "objective", "professional summary"
]

def split_by_sections(text: str) -> List[Dict[str, str]]:
    """Splits resume text into sections using regex-based header identification."""
    lines = text.split("\n")
    chunks = []
    current_section = "Header/Contact Info"
    current_content = []

    # Compile regex matching section headers on a line by themselves or with punctuation
    # e.g., "Work Experience:", "Education", "### Technical Skills"
    header_regex = re.compile(
        r'^\s*(?:[#\-*\d\.]\s*)*(' + '|'.join(SECTION_HEADERS) + r')\s*[:\-\#]*\s*$',
        re.IGNORECASE
    )

    for line in lines:
        cleaned_line = line.strip()
        if not cleaned_line:
            continue

        match = header_regex.match(cleaned_line)
        # Check if line looks like a header (mostly uppercase, matching keyword list, short length)
        is_header = False
        section_name = ""
        if match:
            is_header = True
            section_name = match.group(1).title()
        elif cleaned_line.isupper() and len(cleaned_line) < 35:
            # Check if any section headers keyword is inside the uppercase line
            for keyword in SECTION_HEADERS:
                if keyword in cleaned_line.lower():
                    is_header = True
                    section_name = cleaned_line.title()
                    break

        if is_header:
            # Save previous section
            content_str = "\n".join(current_content).strip()
            if content_str:
                chunks.append({"section": current_section, "content": content_str})
            
            # Start new section
            current_section = section_name
            current_content = []
        else:
            current_content.append(line)

    # Save final section
    content_str = "\n".join(current_content).strip()
    if content_str:
        chunks.append({"section": current_section, "content": content_str})

    # Sub-chunk sections that are extremely long (e.g. > 1500 characters)
    final_chunks = []
    for chunk in chunks:
        content = chunk["content"]
        section = chunk["section"]
        if len(content) <= 1500:
            final_chunks.append(chunk)
        else:
            # Split section content into paragraph or sentence groups
            paragraphs = content.split("\n\n")
            sub_chunk = []
            sub_chunk_length = 0
            for p in paragraphs:
                if sub_chunk_length + len(p) > 1200:
                    final_chunks.append({
                        "section": section,
                        "content": f"[{section} continued]\n" + "\n\n".join(sub_chunk).strip()
                    })
                    sub_chunk = [p]
                    sub_chunk_length = len(p)
                else:
                    sub_chunk.append(p)
                    sub_chunk_length += len(p) + 2
            
            if sub_chunk:
                final_chunks.append({
                    "section": section,
                    "content": f"[{section} continued]\n" + "\n\n".join(sub_chunk).strip()
                })

    return final_chunks


# ==========================================
# METADATA EXTRACTION ENGINE (HYBRID)
# ==========================================

TECHNICAL_SKILLS_DB = [
    "python", "javascript", "typescript", "java", "c++", "c#", "golang", "go", "rust", "php", "ruby", "swift",
    "pytorch", "tensorflow", "scikit-learn", "keras", "pandas", "numpy", "matplotlib", "seaborn",
    "aws", "azure", "gcp", "docker", "kubernetes", "git", "ci/cd", "jenkins", "terraform", "ansible",
    "sql", "postgresql", "mysql", "sqlite", "mongodb", "redis", "elasticsearch", "cassandra",
    "react", "angular", "vue", "node.js", "express", "django", "flask", "fastapi", "spring boot",
    "machine learning", "deep learning", "nlp", "computer vision", "llm", "rag", "vector databases",
    "data engineering", "spark", "hadoop", "kafka", "airflow", "tableau", "powerbi", "graphql", "rest api"
]

def extract_metadata_locally(text: str) -> Dict[str, Any]:
    """Fallback parser using local regular expressions and dictionary analysis."""
    # 1. Candidate Name: grab first non-empty line as candidate name (cleaned)
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    candidate_name = "Unknown Candidate"
    name_regex = re.compile(r'^[A-Z][a-z]+ [A-Z][a-z]+(?: [A-Z][a-z]+)?$')
    
    for l in lines[:5]:  # Look in first 5 lines
        # Remove emails/phones/websites from line if present
        cleaned = re.sub(r'[\w\.-]+@[\w\.-]+\.\w+|[\+\d\s\-\(\)]{8,18}|https?://\S+', '', l).strip()
        if name_regex.match(cleaned):
            candidate_name = cleaned
            break
    if candidate_name == "Unknown Candidate" and lines:
        # Default fallback to first line if it's short and doesn't contain contact symbols
        first_line = lines[0]
        if len(first_line) < 35 and "@" not in first_line and "/" not in first_line:
            candidate_name = first_line

    # 2. Technical Skills Matching
    found_skills = []
    text_lower = text.lower()
    for skill in TECHNICAL_SKILLS_DB:
        # Use regex boundary matching to avoid substring matches (e.g. "go" in "good")
        pattern = r'\b' + re.escape(skill) + r'\b'
        # Handle cases with special characters like c++ or c#
        if skill in ["c++", "c#", "node.js", "ci/cd"]:
            pattern = re.escape(skill)
        
        if re.search(pattern, text_lower):
            # Normalize display formatting
            display_name = skill.title()
            if skill in ["aws", "gcp", "nlp", "llm", "rag", "rest api", "sql", "html", "css", "ci/cd"]:
                display_name = skill.upper()
            elif skill == "node.js":
                display_name = "Node.js"
            elif skill == "c++":
                display_name = "C++"
            elif skill == "c#":
                display_name = "C#"
            found_skills.append(display_name)
    
    # Deduplicate and sort
    found_skills = sorted(list(set(found_skills)))

    # 3. Years of Experience calculation
    # Summing up date intervals in resume text (e.g. Jan 2018 - Dec 2021)
    # Regex captures month name or abbreviation, or digits (MM), followed by a 4 digit year
    date_regex = re.compile(
        r'\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|\d{1,2})[-/\s,]+(\d{4})\s*(?:-|to|–|—)\s*(?:present|active|current|(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|\d{1,2})[-/\s,]+(\d{4}))',
        re.IGNORECASE
    )
    
    matches = date_regex.findall(text)
    total_months = 0
    current_year = datetime.now().year

    for match in matches:
        start_year = int(match[0])
        end_year_str = match[1]
        
        if not end_year_str or end_year_str.lower() in ["present", "active", "current", ""]:
            end_year = current_year
        else:
            end_year = int(end_year_str)
            
        span = (end_year - start_year) * 12
        if span > 0 and span <= 12 * 45: # Filter out unrealistic experience (max 45 years)
            total_months += span

    experience_years = round(total_months / 12, 1)
    
    # Direct mention fallback (e.g. "Over 5 years of Python experience")
    if experience_years == 0:
        exp_mentions = re.findall(r'(\d+)\+?\s*years?[\s\w\'-]*experience', text_lower)
        if exp_mentions:
            experience_years = max([float(x) for x in exp_mentions])

    # 4. Highest Education Level detection
    education = "High School"
    edu_indicators = [
        ("ph.d", "Ph.D."), ("phd", "Ph.D."), ("doctor of philosophy", "Ph.D."),
        ("master", "Master's Degree"), ("m.s", "Master's Degree"), ("m.tech", "Master's Degree"), ("m.sc", "Master's Degree"), ("mba", "MBA"),
        ("bachelor", "Bachelor's Degree"), ("b.s", "Bachelor's Degree"), ("b.tech", "Bachelor's Degree"), ("b.sc", "Bachelor's Degree"), ("undergraduate", "Bachelor's Degree")
    ]
    
    for indicator, label in edu_indicators:
        if indicator in text_lower:
            education = label
            break

    return {
        "candidate_name": candidate_name,
        "skills": found_skills,
        "experience_years": float(experience_years),
        "education": education
    }


def extract_metadata_via_llm(text: str, client: OpenAI) -> Dict[str, Any]:
    """Uses OpenAI Structured Outputs API to extract metadata schemas."""
    # We send only the first 2000 tokens (approx 8000 chars) to control API cost
    sample_text = text[:8000]
    
    prompt = f"""
    You are an expert resume parsing assistant. Analyze the resume content below and extract the requested fields.
    Return ONLY a raw, valid JSON object with the keys 'candidate_name', 'skills', 'experience_years', and 'education'.
    
    - 'candidate_name': Extracted name of the applicant.
    - 'skills': List of technical skills matching languages, systems, and tools.
    - 'experience_years': Total years of professional work experience as a float or integer. Sum up chronological dates.
    - 'education': Highest education degree obtained (e.g., 'Ph.D.', 'Master\'s Degree', 'Bachelor\'s Degree', 'Associate\'s Degree', 'High School').
    
    Resume content:
    ---
    {sample_text}
    """
    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a professional recruiting data extractor. You return JSON formatting only."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.0,
            response_format={"type": "json_object"}
        )
        result = json.loads(response.choices[0].message.content)
        
        # Ensure type conversions
        return {
            "candidate_name": str(result.get("candidate_name", "Unknown Candidate")),
            "skills": list(result.get("skills", [])),
            "experience_years": float(result.get("experience_years", 0.0)),
            "education": str(result.get("education", "High School"))
        }
    except Exception as e:
        logger.error(f"LLM Metadata extraction failed: {e}. Falling back to regex parser.")
        return extract_metadata_locally(text)


def extract_metadata_via_groq(text: str, client: Groq) -> Dict[str, Any]:
    """Uses Groq Structured Outputs or completion to extract metadata schemas."""
    sample_text = text[:8000]
    prompt = f"""
    Analyze the resume content below and extract the requested fields.
    Return ONLY a raw, valid JSON object with the keys 'candidate_name', 'skills', 'experience_years', and 'education'.
    
    - 'candidate_name': Extracted name of the applicant.
    - 'skills': List of technical skills matching languages, systems, and tools.
    - 'experience_years': Total years of professional work experience as a float or integer.
    - 'education': Highest education degree obtained (e.g., 'Ph.D.', 'Master\'s Degree', 'Bachelor\'s Degree', 'Associate\'s Degree', 'High School').
    
    Resume content:
    ---
    {sample_text}
    """
    try:
        response = client.chat.completions.create(
            model=GROQ_LLM_MODEL,
            messages=[
                {"role": "system", "content": "You are a professional recruiting data extractor. You return JSON formatting only."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.0,
            response_format={"type": "json_object"}
        )
        result = json.loads(response.choices[0].message.content)
        return {
            "candidate_name": str(result.get("candidate_name", "Unknown Candidate")),
            "skills": list(result.get("skills", [])),
            "experience_years": float(result.get("experience_years", 0.0)),
            "education": str(result.get("education", "High School"))
        }
    except Exception as e:
        logger.error(f"Groq Metadata extraction failed: {e}. Falling back to local parser.")
        return extract_metadata_locally(text)


def extract_resume_metadata(text: str) -> Dict[str, Any]:
    """Dispatches metadata extraction based on API configuration availability."""
    if GROQ_API_KEY and Groq is not None:
        try:
            client = Groq(api_key=GROQ_API_KEY)
            return extract_metadata_via_groq(text, client)
        except Exception as e:
            logger.warning(f"Failed to create Groq client: {e}. Trying OpenAI...")

    if OPENAI_API_KEY and OpenAI is not None:
        try:
            client = OpenAI(api_key=OPENAI_API_KEY)
            return extract_metadata_via_llm(text, client)
        except Exception as e:
            logger.warning(f"Failed to create OpenAI client: {e}. Using local regex extraction.")
            return extract_metadata_locally(text)
    else:
        return extract_metadata_locally(text)



# ==========================================
# MAIN DATABASE INGESTION LOGIC
# ==========================================

def index_resumes_in_directory(source_dir: str):
    if chromadb is None:
        raise ImportError("chromadb is required to execute ingestion pipeline.")
    
    logger.info(f"Connecting to persistent ChromaDB at: {CHROMA_DB_PATH}")
    db_client = chromadb.PersistentClient(path=CHROMA_DB_PATH)
    collection = db_client.get_or_create_collection("resumes")

    if not os.path.exists(source_dir):
        logger.error(f"Source directory {source_dir} does not exist.")
        return

    # Check for empty directories
    files = [os.path.join(source_dir, f) for f in os.listdir(source_dir) if os.path.isfile(os.path.join(source_dir, f))]
    if not files:
        logger.warning(f"No resume files found in {source_dir}.")
        return

    # Initialize Embedding Generator
    embedder = EmbeddingGenerator(
        provider=EMBEDDING_PROVIDER,
        model_name=EMBEDDING_MODEL_NAME,
        api_key=OPENAI_API_KEY
    )

    logger.info(f"Discovered {len(files)} files to ingest. Starting indexing batch...")

    processed_count = 0
    for file_path in files:
        filename = os.path.basename(file_path)
        logger.info(f"Processing file: {filename} ...")
        
        # Edge Case: Try-catch block per document so a single corrupt file doesn't crash bulk ingestion
        try:
            raw_text = extract_text(file_path)
            if not raw_text.strip():
                logger.warning(f"Extracted text from {filename} was empty. Skipping.")
                continue

            # Extract unified profile metadata
            metadata = extract_resume_metadata(raw_text)
            logger.info(f"Extracted Metadata for {metadata['candidate_name']}: Exp: {metadata['experience_years']} years, Skills: {len(metadata['skills'])}")

            # Chunk section-aware texts
            chunks = split_by_sections(raw_text)
            logger.info(f"Segmented {filename} into {len(chunks)} contextual section chunks.")

            chunk_texts = [c["content"] for c in chunks]
            embeddings = embedder.embed_texts(chunk_texts)

            # Insert metadata and vectors into ChromaDB
            ids = []
            documents = []
            metadatas = []
            
            for idx, chunk in enumerate(chunks):
                # Unique ID: Hash based or simply candidate + file + chunk index
                sanitized_name = re.sub(r'\W+', '_', metadata["candidate_name"].lower())
                chunk_id = f"{sanitized_name}_{filename}_{idx}"
                
                # ChromaDB metadata does not support lists directly; serialize the skills list to a JSON string or comma-separated string
                skills_str = ",".join(metadata["skills"])

                chunk_metadata = {
                    "candidate_name": metadata["candidate_name"],
                    "resume_path": file_path,
                    "experience_years": float(metadata["experience_years"]),
                    "education": metadata["education"],
                    "skills": skills_str,
                    "section_name": chunk["section"]
                }
                
                ids.append(chunk_id)
                documents.append(chunk["content"])
                metadatas.append(chunk_metadata)

            # Upsert into DB to prevent duplicate entries (idempotent setup)
            collection.upsert(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas
            )
            processed_count += 1
            logger.info(f"Indexed {filename} successfully in ChromaDB.")

        except Exception as e:
            logger.error(f"Failed to process and index file {filename}: {e}", exc_info=True)
            continue

    logger.info(f"Ingestion run completed. Successfully indexed {processed_count} / {len(files)} resumes.")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Ingest resumes in ChromaDB")
    parser.add_argument("--source", type=str, default="./data/resumes", help="Path to resumes folder")
    args = parser.parse_args()

    # Create directory if missing
    os.makedirs(args.source, exist_ok=True)
    
    index_resumes_in_directory(args.source)
