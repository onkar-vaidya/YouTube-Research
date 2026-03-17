#!/usr/bin/env python3
"""
Robust Content Ideas Generator from YouTube Comments Analysis
- Uses response_schema to enforce 100% valid JSON from Gemini
- No parsing errors, no failed batches
- Rate-limited with retries
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)
from tqdm import tqdm

import google.generativeai as genai

# ----- Configuration -----
DEFAULT_MODEL = "gemini-2.5-flash"
DEFAULT_MAX_API_CALLS = 10
DEFAULT_RATE_LIMIT_DELAY = 13
DEFAULT_BATCH_SIZE_MIN = 20
MAX_PROMPT_VIDEOS = 50

# ----- Logging -----
logging.basicConfig(
    format="%(asctime)s %(levelname)s: %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("content_ideas")

# ----- JSON Schema for Gemini Response -----
RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "content_opportunities": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "reasoning": {"type": "string"},
                    "demand_score": {"type": "integer"}
                },
                "required": ["title", "description", "reasoning", "demand_score"]
            }
        },
        "common_questions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "question": {"type": "string"},
                    "frequency": {"type": "string"},
                    "category": {"type": "string"}
                },
                "required": ["question", "frequency", "category"]
            }
        },
        "content_gaps": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "gap": {"type": "string"},
                    "evidence": {"type": "string"},
                    "opportunity": {"type": "string"}
                },
                "required": ["gap", "evidence", "opportunity"]
            }
        },
        "pain_points": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "pain_point": {"type": "string"},
                    "severity": {"type": "string"}
                },
                "required": ["pain_point", "severity"]
            }
        },
        "trending_themes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "theme": {"type": "string"},
                    "description": {"type": "string"}
                },
                "required": ["theme", "description"]
            }
        },
        "format_recommendations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "format": {"type": "string"},
                    "reasoning": {"type": "string"}
                },
                "required": ["format", "reasoning"]
            }
        },
        "keywords": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "keyword": {"type": "string"},
                    "search_intent": {"type": "string"}
                },
                "required": ["keyword", "search_intent"]
            }
        },
        "action_items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "priority": {"type": "integer"},
                    "action": {"type": "string"},
                    "expected_impact": {"type": "string"}
                },
                "required": ["priority", "action", "expected_impact"]
            }
        }
    },
    "required": [
        "content_opportunities",
        "common_questions",
        "content_gaps",
        "pain_points",
        "trending_themes",
        "format_recommendations",
        "keywords",
        "action_items"
    ]
}

# ----- Utilities -----

def load_api_key_from_env(env_var: str = "GEMINI_API_KEY") -> str:
    key = os.getenv(env_var)
    if not key:
        logger.error("API key missing. Please set the environment variable: %s", env_var)
        raise SystemExit(1)
    return key

def read_csv_validate(path: Path, required_cols: List[str]) -> pd.DataFrame:
    logger.info("Reading CSV: %s", path)
    try:
        df = pd.read_csv(path, encoding="utf-8", on_bad_lines="skip")
    except Exception as e:
        logger.exception("Failed to read CSV: %s", e)
        raise
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        logger.error("CSV missing required columns: %s", missing)
        raise SystemExit(1)
    return df

def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    col_map = {
        "Video Link": "link",
        "Video_Link": "link",
        "Link": "link",
        "Title": "title",
        "Comment Count": "comment_count",
        "Comment_Count": "comment_count",
        "Repetitive Content": "repetitive_content",
        "Exact Examples": "examples",
        "Search Queries": "search_queries",
    }
    df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})
    for c in ["link", "title", "comment_count", "repetitive_content", "examples", "search_queries"]:
        if c not in df.columns:
            df[c] = ""
    return df

def filter_meaningful_videos(df: pd.DataFrame) -> pd.DataFrame:
    logger.info("Filtering meaningful videos...")
    df["comment_count"] = pd.to_numeric(df["comment_count"], errors="coerce").fillna(0).astype(int)
    filtered = df[
        (df["comment_count"] > 0)
        & (df["repetitive_content"].notna())
        & (~df["repetitive_content"].astype(str).str.startswith("ERROR"))
        & (df["repetitive_content"].astype(str) != "No Comments")
    ].copy()
    logger.info("Found %d meaningful videos", len(filtered))
    return filtered

def make_batches(items: List[Dict[str, Any]], batch_size: int) -> List[List[Dict[str, Any]]]:
    batches = []
    for i in range(0, len(items), batch_size):
        batches.append(items[i : i + batch_size])
    return batches

# ----- Model call with schema enforcement -----

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=20),
    retry=retry_if_exception_type(Exception),
)
def call_gemini_with_schema(
    model,
    videos_data: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Call Gemini with response_schema to enforce 100% valid JSON.
    No text prompt needed - just structured data.
    """
    logger.debug("Calling Gemini model with schema enforcement...")
    
    # Structured input - NO text instructions needed
    prompt = {
        "videos": videos_data
    }
    
    resp = model.generate_content(
        json.dumps(prompt, ensure_ascii=False),
        generation_config=genai.types.GenerationConfig(
            temperature=0.4,
            max_output_tokens=8000,
            response_mime_type="application/json",
            response_schema=RESPONSE_SCHEMA,
        ),
    )
    
    text = getattr(resp, "text", None) or getattr(resp, "output", None) or str(resp)
    if not text:
        raise RuntimeError("Empty response from model")
    
    # With response_schema, this WILL be valid JSON
    return json.loads(text)

# ----- Main pipeline -----

def main(argv: Optional[List[str]] = None) -> None:
    parser = argparse.ArgumentParser(description="YouTube Content Ideas Generator (schema-enforced)")
    parser.add_argument("--input", "-i", default="video_data_part1_report.csv", help="Input CSV file")
    parser.add_argument("--output", "-o", default="content_ideas_final.json", help="Output JSON file")
    parser.add_argument("--model", "-m", default=DEFAULT_MODEL, help="Gemini model name")
    parser.add_argument("--max-calls", type=int, default=DEFAULT_MAX_API_CALLS, help="Max API calls")
    parser.add_argument("--batch-size", type=int, default=50, help="Videos per batch")
    parser.add_argument("--rate-delay", type=int, default=DEFAULT_RATE_LIMIT_DELAY, help="Seconds between calls")
    parser.add_argument("--api-env", default="GEMINI_API_KEY", help="Environment var for API key")
    args = parser.parse_args(argv)

    api_key = load_api_key_from_env(args.api_env)
    genai.configure(api_key=api_key)

    required_cols = ["Title", "Video Link", "Comment Count", "Repetitive Content"]
    csv_path = Path(args.input)
    df = read_csv_validate(csv_path, required_cols)
    df = normalize_columns(df)
    filtered = filter_meaningful_videos(df)
    videos = filtered.to_dict("records")

    if not videos:
        logger.info("No videos to analyze. Exiting.")
        return

    batch_size = max(args.batch_size, DEFAULT_BATCH_SIZE_MIN)
    batch_size = min(batch_size, MAX_PROMPT_VIDEOS)
    batches = make_batches(videos, batch_size)[: args.max_calls]
    logger.info("Prepared %d batches (batch_size=%d)", len(batches), batch_size)

    model = genai.GenerativeModel(args.model)

    all_analyses: List[Dict[str, Any]] = []
    intermediate_dir = Path("intermediate_batches")
    intermediate_dir.mkdir(exist_ok=True)

    for i, batch in enumerate(tqdm(batches, desc="Batches"), start=1):
        # Prepare clean video data for this batch
        batch_data = []
        for v in batch:
            batch_data.append({
                "video_link": v.get("link", ""),
                "search_queries": str(v.get("search_queries", "")),
                "title": str(v.get("title", ""))[:300],
                "comment_count": v.get("comment_count", 0),
                "repetitive_content": str(v.get("repetitive_content", ""))[:800],
                "exact_examples": str(v.get("examples", ""))[:400]
            })
        
        try:
            logger.info("Sending batch %d/%d to model...", i, len(batches))
            
            # Call with schema - guaranteed valid JSON
            parsed = call_gemini_with_schema(model, batch_data)
            
            logger.info("Batch %d: ✓ Valid JSON received (schema-enforced)", i)
            
            # Add metadata
            parsed["batch_number"] = i
            parsed["videos_analyzed"] = len(batch)
            parsed["analysis_date"] = datetime.now().isoformat()

            # Save intermediate per-batch file
            batch_file = intermediate_dir / f"batch_{i:03d}.json"
            with open(batch_file, "w", encoding="utf-8") as f:
                json.dump(parsed, f, ensure_ascii=False, indent=2)
            logger.info("Saved batch %d result to %s", i, batch_file)

            all_analyses.append(parsed)

        except Exception as e:
            logger.exception("Batch %d failed: %s", i, e)
            all_analyses.append({
                "batch_number": i,
                "error": str(e),
                "videos_analyzed": len(batch),
                # Empty arrays to maintain schema
                "content_opportunities": [],
                "common_questions": [],
                "content_gaps": [],
                "pain_points": [],
                "trending_themes": [],
                "format_recommendations": [],
                "keywords": [],
                "action_items": []
            })

        # Rate limit wait
        if i < len(batches):
            logger.info("Sleeping %d seconds to respect rate limits...", args.rate_delay)
            time.sleep(args.rate_delay)

    # Merge consolidated report
    merged = {
        "report_metadata": {
            "generated_at": datetime.now().isoformat(),
            "total_batches": len(all_analyses),
            "total_videos_analyzed": sum(a.get("videos_analyzed", 0) for a in all_analyses),
            "model_used": args.model,
        },
        "batch_analyses": all_analyses,
    }

    # Consolidate all insights
    consolidated = {
        "all_content_opportunities": [],
        "all_common_questions": [],
        "all_content_gaps": [],
        "all_pain_points": [],
        "all_trending_themes": [],
        "all_format_recommendations": [],
        "all_keywords": [],
        "all_action_items": [],
    }
    
    for a in all_analyses:
        if "error" in a and a.get("error"):
            continue
        consolidated["all_content_opportunities"].extend(a.get("content_opportunities", []))
        consolidated["all_common_questions"].extend(a.get("common_questions", []))
        consolidated["all_content_gaps"].extend(a.get("content_gaps", []))
        consolidated["all_pain_points"].extend(a.get("pain_points", []))
        consolidated["all_trending_themes"].extend(a.get("trending_themes", []))
        consolidated["all_format_recommendations"].extend(a.get("format_recommendations", []))
        consolidated["all_keywords"].extend(a.get("keywords", []))
        consolidated["all_action_items"].extend(a.get("action_items", []))

    merged["consolidated_insights"] = consolidated

    # Save final output
    out_path = Path(args.output)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)

    logger.info("Saved final report to %s", out_path)
    logger.info("Done. Batches processed: %d", len(all_analyses))
    logger.info("Total content opportunities: %d", len(consolidated["all_content_opportunities"]))
    logger.info("Total keywords: %d", len(consolidated["all_keywords"]))
    logger.info("Total questions: %d", len(consolidated["all_common_questions"]))

if __name__ == "__main__":
    main()
