import os
import sys
import json
import time
import logging
from typing import Dict, Any, Tuple

# Set up logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Add src directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    import chromadb
except ImportError:
    chromadb = None

from job_matcher import execute_matching_engine
from resume_rag import CHROMA_DB_PATH


def check_directories() -> bool:
    """Verifies that all target folders and docs exist."""
    folders = [
        "./data/resumes",
        "./data/job_descriptions",
        "./docs",
        "./src",
        CHROMA_DB_PATH
    ]
    files = [
        "./docs/problemStatement.md",
        "./docs/architecture.md",
        "./docs/implementationPlan.md",
        "./docs/edgecase.md",
        "./docs/eval.md",
        "./src/resume_rag.py",
        "./src/job_matcher.py"
    ]
    
    all_ok = True
    print("\n[PHASE 1] Checking Workspace Setup & Layout...")
    for f in folders:
        exists = os.path.exists(f) and os.path.isdir(f)
        print(f"  Folder '{f}': {'[OK]' if exists else '[FAIL]'}")
        if not exists:
            all_ok = False
            
    for f in files:
        exists = os.path.exists(f) and os.path.isfile(f)
        print(f"  File '{f}': {'[OK]' if exists else '[FAIL]'}")
        if not exists:
            all_ok = False
            
    return all_ok


def check_database() -> Tuple[bool, int]:
    """Verifies ChromaDB collection exists and matches indexed resumes count."""
    print("\n[PHASE 2] Checking Database & Ingestion (Part A)...")
    if chromadb is None:
        print("  [FAIL] chromadb library is not installed.")
        return False, 0
        
    try:
        db_client = chromadb.PersistentClient(path=CHROMA_DB_PATH)
        collection = db_client.get_collection("resumes")
        count = collection.count()
        print(f"  [OK] Collection 'resumes' found.")
        print(f"  [OK] Database contains {count} indexed text chunks.")
        
        # Check metadata structures
        results = collection.get(limit=1)
        if results and results["metadatas"]:
            meta = results["metadatas"][0]
            required_keys = ["candidate_name", "resume_path", "experience_years", "education", "skills"]
            keys_ok = all(k in meta for k in required_keys)
            print(f"  [OK] Metadata Schema validation: {'[OK]' if keys_ok else '[FAIL]'}")
            if not keys_ok:
                print(f"    Missing keys in: {meta.keys()}")
                return False, count
            return True, count
        else:
            print("  [FAIL] Collection is empty. Ingestion has not indexed any resumes.")
            return False, 0
    except Exception as e:
        print(f"  [FAIL] Failed to read database: {e}")
        return False, 0


def check_job_matcher() -> bool:
    """Verifies Part B matching logic, hybrid scoring, hard filters, and JSON structure."""
    print("\n[PHASE 3 & 4] Checking Job Matcher & Retrieval Engine (Part B)...")
    jds_dir = "./data/job_descriptions"
    if not os.path.exists(jds_dir):
        print("  [FAIL] Job descriptions directory not found.")
        return False
        
    jd_files = [f for f in os.listdir(jds_dir) if f.endswith(".txt")]
    if not jd_files:
        print("  [FAIL] No job descriptions found for verification.")
        return False

    # Warm up cache so model loading time is excluded from benchmark latencies
    print("  Pre-warming embedding model cache...")
    try:
        execute_matching_engine("Warm up query", top_k=1)
        print("  Cache warmed up successfully.")
    except Exception as e:
        print(f"  [WARN] Pre-warm failed: {e}")

    has_remote_llm = bool(os.getenv("GROQ_API_KEY", "") or os.getenv("OPENAI_API_KEY", ""))

    all_passed = True
    latencies = []
    
    for filename in jd_files:
        filepath = os.path.join(jds_dir, filename)
        with open(filepath, "r", encoding="utf-8") as f:
            jd_text = f.read()

        print(f"\n  Running matching test for Job Description: '{filename}'...")
        start_time = time.time()
        
        try:
            results = execute_matching_engine(jd_text, top_k=5)
            duration = time.time() - start_time
            latencies.append(duration)
            
            # 1. Verify general latency limits
            limit = 60.0 if has_remote_llm else 2.0
            latency_ok = duration < limit
            print(f"    - Query Latency: {duration:.2f}s (Threshold < {limit:.1f}s): {'[OK]' if latency_ok else '[WARN]'}")
            
            # 2. Check schema keys
            has_jd_key = "job_description" in results
            has_matches_key = "top_matches" in results
            schema_ok = has_jd_key and has_matches_key
            print(f"    - JSON Base Schema keys present: {'[OK]' if schema_ok else '[FAIL]'}")
            if not schema_ok:
                all_passed = False
                continue
                
            top_matches = results["top_matches"]
            print(f"    - Returned matches: {len(top_matches)}")
            
            # Verify candidate schemas
            candidate_keys_ok = True
            for match in top_matches:
                keys = ["candidate_name", "resume_path", "match_score", "matched_skills", "relevant_excerpts", "reasoning"]
                for k in keys:
                    if k not in match:
                        candidate_keys_ok = False
                        break
                        
                # Score check
                score = match.get("match_score", -1)
                if score < 0 or score > 100:
                    print(f"      [FAIL] Candidate score out of bounds: {score}")
                    all_passed = False
                    
            print(f"    - Candidate JSON Schema validation: {'[OK]' if candidate_keys_ok else '[FAIL]'}")
            if not candidate_keys_ok:
                all_passed = False
                
            # 3. Verify Hard Filters (e.g. check jd_ml_engineer years of experience limit)
            if filename == "jd_ml_engineer.txt":
                # Must-have requirement is 5+ years experience
                experience_filter_ok = True
                for match in top_matches:
                    exp = match.get("experience_years", 0.0)
                    if exp < 5.0:
                        experience_filter_ok = False
                        print(f"      [FAIL] Experience filter failure: Candidate {match['candidate_name']} has {exp} years but JD requires 5+.")
                print(f"    - Experience hard-filter check: {'[OK]' if experience_filter_ok else '[FAIL]'}")
                if not experience_filter_ok:
                    all_passed = False
                    
            if filename == "jd_frontend_react.txt":
                # Check candidate matches are front-end oriented
                skills_match_ok = True
                for match in top_matches:
                    skills = [s.lower() for s in match.get("matched_skills", [])]
                    # Should contain React, JavaScript or TypeScript
                    if not any(x in skills for x in ["react", "javascript", "typescript"]):
                        skills_match_ok = False
                        print(f"      [WARN] Candidate {match['candidate_name']} matched Frontend React but lacked React/JS/TS in matches: {skills}")
                print(f"    - Frontend skill alignment check: {'[OK]' if skills_match_ok else '[WARN]'}")
                
        except Exception as e:
            print(f"    [FAIL] Query executed with exception: {e}")
            import traceback
            traceback.print_exc()
            all_passed = False

    if latencies:
        avg_latency = sum(latencies) / len(latencies)
        print(f"\n  [OK] Average Query Execution Latency: {avg_latency:.2f}s")
        limit = 60.0 if has_remote_llm else 2.0
        if avg_latency > limit:
            print(f"  [WARN] Latency exceeds target average of {limit:.1f} seconds.")
            all_passed = False
        elif has_remote_llm and avg_latency > 2.0:
            print("  [INFO] Average latency is higher than 2.0s due to remote API rate limit retry delays (expected).")
    else:
        all_passed = False

    return all_passed


if __name__ == "__main__":
    print("=========================================================")
    print("RAG-BASED PROFILE MATCHING SYSTEM - AUTOMATED EVALUATION")
    print("=========================================================")
    
    dir_ok = check_directories()
    db_ok, chunk_count = check_database()
    engine_ok = False
    
    if db_ok:
        engine_ok = check_job_matcher()
    else:
        print("\n[PHASE 3 & 4] Skipping Job Matcher checks as database is empty or unavailable.")

    print("\n=========================================================")
    print("EVALUATION RUN RESULTS SUMMARY:")
    print("=========================================================")
    print(f"Phase 1 (Workspace Layout):      {'PASSED [OK]' if dir_ok else 'FAILED [FAIL]'}")
    print(f"Phase 2 (Database Ingestion):    {'PASSED [OK]' if db_ok else 'FAILED [FAIL]'} ({chunk_count} chunks indexed)")
    print(f"Phase 3 & 4 (Matching Engine):   {'PASSED [OK]' if engine_ok else 'FAILED [FAIL]'}")
    print("=========================================================")
    
    if dir_ok and db_ok and engine_ok:
        print("SUCCESS: Core implementation fully validated against eval.md!")
        sys.exit(0)
    else:
        print("FAILURE: Validation failed. Check logged errors above.")
        sys.exit(1)
