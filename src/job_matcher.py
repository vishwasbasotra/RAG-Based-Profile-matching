import os
import re
import json
import logging
from typing import List, Dict, Any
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

# Conditional Imports to avoid runtime crashes if dependencies fail
try:
    import chromadb
except ImportError:
    chromadb = None

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

try:
    from groq import Groq
except ImportError:
    Groq = None

# Import our EmbeddingGenerator from resume_rag.py
from resume_rag import EmbeddingGenerator, TECHNICAL_SKILLS_DB

# Cache for EmbeddingGenerator to prevent reloading model on every matching request
_EMBEDDER_CACHE = {}

# Caches for LLM results to avoid duplicate API calls and rate limits
_JD_REQUIREMENTS_CACHE = {}
_REASONING_CACHE = {}

def get_cached_embedder(provider: str, model_name: str, api_key: str) -> EmbeddingGenerator:
    key = (provider, model_name, api_key)
    if key not in _EMBEDDER_CACHE:
        logger.info(f"Embedding model not in cache. Initializing model: {model_name}...")
        _EMBEDDER_CACHE[key] = EmbeddingGenerator(provider, model_name, api_key)
    return _EMBEDDER_CACHE[key]


# ==========================================
# QUERY PARSER & REQUIREMENT EXTRACTOR
# ==========================================

def extract_job_requirements(jd_text: str) -> Dict[str, Any]:
    """Extracts required skills and experience from the JD using regex heuristics."""
    jd_lower = jd_text.lower()
    
    # 1. Extract required skills
    required_skills = []
    for skill in TECHNICAL_SKILLS_DB:
        pattern = r'\b' + re.escape(skill) + r'\b'
        if skill in ["c++", "c#", "node.js", "ci/cd"]:
            pattern = re.escape(skill)
        
        if re.search(pattern, jd_lower):
            # Normalize naming
            display_name = skill.title()
            if skill in ["aws", "gcp", "nlp", "llm", "rag", "rest api", "sql", "html", "css", "ci/cd"]:
                display_name = skill.upper()
            elif skill == "node.js":
                display_name = "Node.js"
            elif skill == "c++":
                display_name = "C++"
            elif skill == "c#":
                display_name = "C#"
            required_skills.append(display_name)

    # 2. Extract required years of experience (e.g. "5+ years", "3 years in Python", "minimum 5 years")
    required_experience = 0.0
    exp_matches = re.findall(r'(\d+)\+?\s*years?(?:\s+of)?(?:\s+experience)?', jd_lower)
    if exp_matches:
        required_experience = float(max([int(x) for x in exp_matches]))
    else:
        # Fallback to general lookup of digits near "experience"
        exp_near = re.findall(r'experience\s*(?:of|for)?\s*(\d+)\s*years?', jd_lower)
        if exp_near:
            required_experience = float(max([int(x) for x in exp_near]))

    # Look for specific mentions of skills + years (e.g., "5+ years Python")
    skill_exp_requirements = {}
    for skill in required_skills:
        # Search for pattern: {years} {skill} or {skill} {years}
        # e.g., "5 years of Python", "Python experience of 3 years"
        pattern_skill_exp = rf'(\d+)\+?\s*years?[\s\w\'-]*\b{re.escape(skill.lower())}\b|\b{re.escape(skill.lower())}\b[\s\w\'-]*(\d+)\+?\s*years?'
        skill_match = re.search(pattern_skill_exp, jd_lower)
        if skill_match:
            years = int(skill_match.group(1) or skill_match.group(2) or 0)
            if years > 0:
                skill_exp_requirements[skill] = float(years)

    return {
        "required_skills": required_skills,
        "required_experience": required_experience,
        "skill_specific_experience": skill_exp_requirements
    }


def extract_job_requirements_via_llm(jd_text: str, client: OpenAI) -> Dict[str, Any]:
    """Uses OpenAI to extract structured requirements from the JD."""
    prompt = f"""
    Analyze the job description below and extract the technical requirements.
    Return ONLY a raw, valid JSON object with the keys 'required_skills', 'required_experience', and 'skill_specific_experience'.
    
    - 'required_skills': List of target programming languages, systems, and tools mentioned in the JD.
    - 'required_experience': Minimum general years of experience required (float or integer). If none mentioned, default to 0.0.
    - 'skill_specific_experience': Key-value pairs matching a skill from 'required_skills' to its specific years of experience requirement (e.g., {{"Python": 5.0, "AWS": 3.0}}). Only extract if specifically mentioned.
    
    Job Description:
    ---
    {jd_text}
    """
    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a recruitment data structuring assistant. You return JSON only."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.0,
            response_format={"type": "json_object"}
        )
        result = json.loads(response.choices[0].message.content)
        return {
            "required_skills": list(result.get("required_skills", [])),
            "required_experience": float(result.get("required_experience", 0.0)),
            "skill_specific_experience": dict(result.get("skill_specific_experience", {}))
        }
    except Exception as e:
        logger.error(f"LLM JD parsing failed: {e}. Falling back to regex extraction.")
        return extract_job_requirements(jd_text)


def extract_job_requirements_via_groq(jd_text: str, client: Groq) -> Dict[str, Any]:
    """Uses Groq to extract structured requirements from the JD."""
    prompt = f"""
    Analyze the job description below and extract the technical requirements.
    Return ONLY a raw, valid JSON object with the keys 'required_skills', 'required_experience', and 'skill_specific_experience'.
    
    - 'required_skills': List of target programming languages, systems, and tools mentioned in the JD.
    - 'required_experience': Minimum general years of experience required (float or integer). If none mentioned, default to 0.0.
    - 'skill_specific_experience': Key-value pairs matching a skill from 'required_skills' to its specific years of experience requirement (e.g., {{"Python": 5.0, "AWS": 3.0}}). Only extract if specifically mentioned.
    
    Job Description:
    ---
    {jd_text}
    """
    try:
        response = client.chat.completions.create(
            model=GROQ_LLM_MODEL,
            messages=[
                {"role": "system", "content": "You are a recruitment data structuring assistant. You return JSON only."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.0,
            response_format={"type": "json_object"}
        )
        result = json.loads(response.choices[0].message.content)
        return {
            "required_skills": list(result.get("required_skills", [])),
            "required_experience": float(result.get("required_experience", 0.0)),
            "skill_specific_experience": dict(result.get("skill_specific_experience", {}))
        }
    except Exception as e:
        logger.error(f"Groq JD parsing failed: {e}. Falling back to regex extraction.")
        return extract_job_requirements(jd_text)


# ==========================================
# REASONING ENGINE (HYBRID)
# ==========================================

def generate_reasoning_locally(candidate: Dict[str, Any], requirements: Dict[str, Any]) -> str:
    """Generates matching rationale using deterministic heuristic text templates."""
    candidate_name = candidate["candidate_name"]
    experience_years = candidate["experience_years"]
    skills = candidate["skills"]
    education = candidate["education"]

    req_skills = requirements["required_skills"]
    req_exp = requirements["required_experience"]

    matched_skills = [s for s in skills if s in req_skills]
    missing_skills = [s for s in req_skills if s not in skills]

    lines = []
    lines.append(f"Candidate {candidate_name} matches several parameters for this role.")

    # 1. Experience match rationale
    if experience_years >= req_exp:
        lines.append(f"- Experience: Candidate holds {experience_years} years of experience, exceeding the required {req_exp} years.")
    else:
        lines.append(f"- Experience Warning: Candidate holds {experience_years} years of experience, which is below the target {req_exp} years.")

    # 2. Skill match rationale
    if matched_skills:
        lines.append(f"- Skill Alignment: Possesses critical matching skills: {', '.join(matched_skills)}.")
    if missing_skills:
        lines.append(f"- Skills Gaps: Lacks direct mentions of: {', '.join(missing_skills)}.")

    # 3. Education rationale
    lines.append(f"- Academic: Completed education level of {education}.")

    return " ".join(lines)


def generate_reasoning_via_llm(candidate: Dict[str, Any], jd_text: str, client: OpenAI) -> str:
    """Generates a contextual, natural language summary of how candidate's profile matches the JD."""
    prompt = f"""
    Evaluate candidate {candidate['candidate_name']} against the Job Description.
    Provide a professional, concise explanation (2-3 sentences) summarizing their strengths and alignment.
    Highlight specific matching skills, years of experience alignment, and any relevant sections.
    
    Candidate Metadata:
    - Name: {candidate['candidate_name']}
    - Years of Experience: {candidate['experience_years']}
    - Skills: {', '.join(candidate['skills'])}
    - Education: {candidate['education']}
    - Relevant Excerpts:
      {chr(10).join(candidate['relevant_excerpts'][:2])}
      
    Job Description:
    ---
    {jd_text[:1500]}
    
    Write your analysis:
    """
    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a senior technical recruiter summarizing alignment. Keep it objective, professional, and limited to 3 sentences."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=150
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logger.error(f"LLM reasoning generation failed: {e}. Falling back to local template generator.")
        return generate_reasoning_locally(candidate, extract_job_requirements(jd_text))


def generate_reasoning_via_groq(candidate: Dict[str, Any], jd_text: str, client: Groq) -> str:
    """Generates a contextual, natural language summary of how candidate's profile matches the JD using Groq."""
    prompt = f"""
    Evaluate candidate {candidate['candidate_name']} against the Job Description.
    Provide a professional, concise explanation (2-3 sentences) summarizing their strengths and alignment.
    Highlight specific matching skills, years of experience alignment, and any relevant sections.
    
    Candidate Metadata:
    - Name: {candidate['candidate_name']}
    - Years of Experience: {candidate['experience_years']}
    - Skills: {', '.join(candidate['skills'])}
    - Education: {candidate['education']}
    - Relevant Excerpts:
      {chr(10).join(candidate['relevant_excerpts'][:2])}
      
    Job Description:
    ---
    {jd_text[:1500]}
    
    Write your analysis:
    """
    try:
        response = client.chat.completions.create(
            model=GROQ_LLM_MODEL,
            messages=[
                {"role": "system", "content": "You are a senior technical recruiter summarizing alignment. Keep it objective, professional, and limited to 3 sentences."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=150
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logger.error(f"Groq reasoning generation failed: {e}. Falling back to local template generator.")
        return generate_reasoning_locally(candidate, extract_job_requirements(jd_text))


# ==========================================
# HYBRID MATCHING & SCORING SYSTEM
# ==========================================

def execute_matching_engine(jd_text: str, top_k: int = 10, skip_llm: bool = False) -> Dict[str, Any]:
    if chromadb is None:
        raise ImportError("chromadb is required to execute the matching engine.")
    
    logger.info("Initializing Matching Engine...")
    
    # Initialize connection to persistent DB
    db_client = chromadb.PersistentClient(path=CHROMA_DB_PATH)
    try:
        collection = db_client.get_collection("resumes")
    except Exception as e:
        logger.error(f"Could not load collection 'resumes'. Ensure resume_rag.py has run. Error: {e}")
        return {"job_description": jd_text, "top_matches": []}

    # Initialize client for LLM processing if enabled
    groq_client = None
    if not skip_llm and GROQ_API_KEY and Groq is not None:
        try:
            groq_client = Groq(api_key=GROQ_API_KEY)
        except Exception as e:
            logger.warning(f"Could not build Groq client: {e}")

    openai_client = None
    if not skip_llm and OPENAI_API_KEY and OpenAI is not None:
        try:
            openai_client = OpenAI(api_key=OPENAI_API_KEY)
        except Exception as e:
            logger.warning(f"Could not build OpenAI client: {e}")

    # Step 1: Extract Job Requirements
    jd_hash = hash(jd_text)
    if not skip_llm and jd_hash in _JD_REQUIREMENTS_CACHE:
        logger.info("Retrieving parsed Job Description requirements from cache...")
        requirements = _JD_REQUIREMENTS_CACHE[jd_hash]
    else:
        if groq_client:
            logger.info("Parsing Job Description using Groq...")
            requirements = extract_job_requirements_via_groq(jd_text, groq_client)
        elif openai_client:
            logger.info("Parsing Job Description using LLM...")
            requirements = extract_job_requirements_via_llm(jd_text, openai_client)
        else:
            logger.info("Parsing Job Description using Heuristics...")
            requirements = extract_job_requirements(jd_text)
        
        # Save to cache if LLM was used
        if not skip_llm and (groq_client or openai_client):
            _JD_REQUIREMENTS_CACHE[jd_hash] = requirements
        
    logger.info(f"Extracted Requirements: General Exp: {requirements['required_experience']} years, Skills: {requirements['required_skills']}")

    # Step 2: Convert JD to Embedding Query
    embedder = get_cached_embedder(
        provider=EMBEDDING_PROVIDER,
        model_name=EMBEDDING_MODEL_NAME,
        api_key=OPENAI_API_KEY
    )
    jd_embedding = embedder.embed_query(jd_text)

    # Step 3: Query Vector DB (ChromaDB)
    # We query for more chunks (e.g. 35) because candidates have multiple chunks
    # and we want to consolidate chunks by candidate.
    logger.info("Running Semantic Vector Database Query...")
    query_results = collection.query(
        query_embeddings=[jd_embedding],
        n_results=min(35, collection.count())
    )

    if not query_results or not query_results["ids"] or not query_results["ids"][0]:
        logger.warning("No matches returned from ChromaDB collection.")
        return {"job_description": jd_text, "top_matches": []}

    # Step 4: Group Chunks by Candidate
    candidates_data = {}
    
    ids = query_results["ids"][0]
    distances = query_results["distances"][0]
    documents = query_results["documents"][0]
    metadatas = query_results["metadatas"][0]

    for idx in range(len(ids)):
        meta = metadatas[idx]
        candidate_name = meta["candidate_name"]
        
        # Parse skills string back to list
        candidate_skills = [s.strip() for s in meta["skills"].split(",") if s.strip()]

        if candidate_name not in candidates_data:
            candidates_data[candidate_name] = {
                "candidate_name": candidate_name,
                "resume_path": meta["resume_path"],
                "experience_years": float(meta["experience_years"]),
                "education": meta["education"],
                "skills": candidate_skills,
                "chunks": [],
                "scores": [],
                "excerpts": []
            }
            
        candidates_data[candidate_name]["chunks"].append({
            "section": meta["section_name"],
            "content": documents[idx],
            "distance": distances[idx]
        })
        # Add to excerpt listing
        candidates_data[candidate_name]["excerpts"].append(documents[idx])
        # Convert distance to similarity score
        # ChromaDB distance can be L2, cosine or IP. For cosine distance D, similarity = 1 - D.
        # Let's map it to 0-100. If distance is large, similarity is lower.
        sim_val = max(0.0, 1.0 - (distances[idx] / 2.0)) * 100
        candidates_data[candidate_name]["scores"].append(sim_val)

    # Step 5: Score Candidates & Enforce Hard Filters
    ranked_candidates = []
    
    for name, data in candidates_data.items():
        # Enforce Hard Filter: Minimum General Experience Years
        req_exp = requirements["required_experience"]
        if req_exp > 0.0 and data["experience_years"] < req_exp:
            logger.info(f"Filtering out candidate {name} (Exp: {data['experience_years']} < {req_exp} yrs required).")
            continue

        # Enforce Hard Filter: Must-have skill years
        # If JD says e.g. "5+ years Python" and candidate has 3, filter them out.
        failed_specific_exp = False
        for skill, min_years in requirements["skill_specific_experience"].items():
            if min_years is None:
                continue
            # Check if candidate possesses skill
            if skill.lower() in [s.lower() for s in data["skills"]]:
                # Candidate has the skill. Since we don't have granular skill-years breakdown in simple metadata,
                # we compare the candidate's general years of experience against the required skill years.
                if data["experience_years"] < min_years:
                    failed_specific_exp = True
                    break
            else:
                # Candidate doesn't possess the skill at all
                failed_specific_exp = True
                break

        if failed_specific_exp:
            logger.info(f"Filtering out candidate {name} due to specific skill-experience checks.")
            continue

        # Compute Consolidated Score
        # A. Semantic Score (Average of the top 2 matching chunks)
        sorted_chunk_scores = sorted(data["scores"], reverse=True)
        semantic_score = sum(sorted_chunk_scores[:2]) / len(sorted_chunk_scores[:2]) if sorted_chunk_scores else 0.0

        # B. Skills Match Score
        jd_skills = requirements["required_skills"]
        matched_skills = [s for s in data["skills"] if s in jd_skills]
        if jd_skills:
            skill_score = (len(matched_skills) / len(jd_skills)) * 100
        else:
            skill_score = 100.0  # Default to full points if no skills required

        # C. General Experience Alignment Score
        if req_exp > 0:
            exp_ratio = data["experience_years"] / req_exp
            experience_score = min(100.0, exp_ratio * 100.0)
        else:
            experience_score = 100.0

        # Weighted calculation
        # Final Score = (Semantic * 0.50) + (SkillMatch * 0.30) + (Experience * 0.20)
        final_score = (semantic_score * 0.50) + (skill_score * 0.30) + (experience_score * 0.20)
        final_score = min(100.0, max(0.0, final_score))
        
        # Populate structured output values
        data["match_score"] = int(round(final_score))
        data["matched_skills"] = matched_skills
        data["relevant_excerpts"] = data["excerpts"][:2] # Top 2 chunks as excerpts

        # Step 6: Generate Alignment Reasoning
        reasoning_key = (name, jd_hash)
        if not skip_llm and reasoning_key in _REASONING_CACHE:
            logger.info(f"Retrieving reasoning for candidate {name} from cache...")
            data["reasoning"] = _REASONING_CACHE[reasoning_key]
        else:
            if groq_client:
                data["reasoning"] = generate_reasoning_via_groq(data, jd_text, groq_client)
            elif openai_client:
                data["reasoning"] = generate_reasoning_via_llm(data, jd_text, openai_client)
            else:
                data["reasoning"] = generate_reasoning_locally(data, requirements)
            
            # Save to cache if LLM was used
            if not skip_llm and (groq_client or openai_client):
                _REASONING_CACHE[reasoning_key] = data["reasoning"]

        # Remove temporary debug keys
        del data["chunks"]
        del data["scores"]
        del data["excerpts"]

        ranked_candidates.append(data)

    # Sort candidates by final score descending
    ranked_candidates = sorted(ranked_candidates, key=lambda x: x["match_score"], reverse=True)

    # Limit to top-K matches
    top_matches = ranked_candidates[:top_k]

    return {
        "job_description": jd_text,
        "top_matches": top_matches
    }


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Job Matching Engine CLI")
    parser.add_argument("--jd", type=str, required=True, help="Job description text OR path to JD txt file")
    parser.add_argument("--k", type=int, default=10, help="Retrieve top K candidates")
    parser.add_argument("--skip-llm", action="store_true", help="Skip remote LLM processing (use local heuristics only)")
    args = parser.parse_args()

    jd_input = args.jd
    # If a path was passed, read the file
    if os.path.exists(jd_input):
        try:
            with open(jd_input, "r", encoding="utf-8") as f:
                jd_input = f.read()
        except Exception as e:
            logger.error(f"Failed to read Job Description file {args.jd}: {e}")

    results = execute_matching_engine(jd_input, top_k=args.k, skip_llm=args.skip_llm)
    print(json.dumps(results, indent=2))
