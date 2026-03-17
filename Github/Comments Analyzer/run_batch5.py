#!/usr/bin/env python3
"""Run batch 5 in micro-batches to avoid JSON truncation."""

import json
import os
import pandas as pd
from datetime import datetime
from pathlib import Path
import time
from tqdm import tqdm

import google.generativeai as genai

# Configure API
API_KEY = "AIzaSyAlA1LBwRxlrQo_lIgIDmXJWjiggbMRfGk"
genai.configure(api_key=API_KEY)

# Simplified Schema to save tokens
RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "content_opportunities": {"type": "array", "items": {"type": "object", "properties": {"title": {"type": "string"}, "description": {"type": "string"}, "demand_score": {"type": "integer"}}, "required": ["title", "description", "demand_score"]}},
        "common_questions": {"type": "array", "items": {"type": "object", "properties": {"question": {"type": "string"}, "category": {"type": "string"}}, "required": ["question", "category"]}},
        "keywords": {"type": "array", "items": {"type": "object", "properties": {"keyword": {"type": "string"}}, "required": ["keyword"]}},
    },
    "required": ["content_opportunities", "common_questions", "keywords"]
}

def call_gemini(model, batch_data):
    prompt = {"videos": batch_data}
    
    # Retry loop
    for attempt in range(3):
        try:
            resp = model.generate_content(
                json.dumps(prompt, ensure_ascii=False),
                generation_config=genai.types.GenerationConfig(
                    temperature=0.3,
                    max_output_tokens=4000,
                    response_mime_type="application/json",
                    response_schema=RESPONSE_SCHEMA,
                ),
            )
            return json.loads(resp.text)
        except Exception as e:
            print(f"  Error (attempt {attempt+1}): {e}")
            time.sleep(5)
    return {"content_opportunities": [], "common_questions": [], "keywords": []}

def main():
    print("Loading data...")
    
    # Load CSV
    df = pd.read_csv("video_data_part1_report.csv", encoding="utf-8", on_bad_lines="skip")
    df = df.rename(columns={"Video Link": "link", "Title": "title", "Comment Count": "comment_count", "Repetitive Content": "repetitive_content", "Exact Examples": "examples", "Search Queries": "search_queries"})
    df["comment_count"] = pd.to_numeric(df["comment_count"], errors="coerce").fillna(0).astype(int)
    filtered = df[(df["comment_count"] > 0) & (df["repetitive_content"].notna()) & (~df["repetitive_content"].astype(str).str.startswith("ERROR")) & (df["repetitive_content"].astype(str) != "No Comments")].copy()
    videos = filtered.to_dict("records")
    
    # Get batch 5 (videos 200-247)
    batch_5_videos = videos[200:247]
    print(f"Batch 5 has {len(batch_5_videos)} videos")
    
    model = genai.GenerativeModel("gemini-2.5-flash")
    
    # Split into micro-batches of 8 videos (47/8 = 6 batches -> 6 calls)
    micro_batch_size = 8
    micro_batches = [batch_5_videos[i:i + micro_batch_size] for i in range(0, len(batch_5_videos), micro_batch_size)]
    
    all_results = {
        "content_opportunities": [],
        "common_questions": [],
        "keywords": [],
        "pain_points": [],
        "content_gaps": [],
        "trending_themes": [],
        "format_recommendations": [],
        "action_items": []
    }
    
    for i, mb in enumerate(micro_batches, 1):
        print(f"Processing micro-batch {i}/{len(micro_batches)} ({len(mb)} videos)...")
        
        # Aggressively trim input to save tokens
        batch_data = [{"title": str(v.get("title", ""))[:100], "themes": str(v.get("repetitive_content", ""))[:200]} for v in mb]
        
        res = call_gemini(model, batch_data)
        
        all_results["content_opportunities"].extend(res.get("content_opportunities", []))
        all_results["common_questions"].extend(res.get("common_questions", []))
        all_results["keywords"].extend(res.get("keywords", []))
        
        print("  Waiting 13s...")
        time.sleep(13)
    
    # Merge results
    merged = {
        "batch_number": 5,
        "videos_analyzed": 47,
        "analysis_date": datetime.now().isoformat(),
        **all_results
    }
    
    # Save batch 5
    with open("intermediate_batches/batch_005.json", "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)
    print("✓ Saved batch 5")
    
    # Load existing report
    with open("content_ideas_schema_enforced.json", "r", encoding="utf-8") as f:
        report = json.load(f)
    
    # Replace batch 5 in the report
    for i, a in enumerate(report["batch_analyses"]):
        if a.get("batch_number") == 5:
            report["batch_analyses"][i] = merged
            break
    
    # Rebuild consolidated insights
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
    
    for a in report["batch_analyses"]:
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
    
    report["consolidated_insights"] = consolidated
    
    # Save updated report
    with open("content_ideas_schema_enforced.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    
    print("\n✓ Updated main report!")
    print(f"\nNew totals:")
    print(f"  Content Opportunities: {len(consolidated['all_content_opportunities'])}")
    print(f"  Keywords: {len(consolidated['all_keywords'])}")
    print(f"  Questions: {len(consolidated['all_common_questions'])}")

if __name__ == "__main__":
    main()
