#!/usr/bin/env python3
"""
Parse raw Gemini responses and extract insights even from incomplete JSON
"""

import json
import re
from pathlib import Path
from typing import List, Dict, Any

def extract_insights_from_raw(raw_text: str) -> Dict[str, Any]:
    """Extract insights from raw text even if JSON is incomplete."""
    insights = {
        "content_opportunities": [],
        "common_questions": [],
        "content_gaps": [],
        "pain_points": [],
        "trending_themes": [],
        "format_recommendations": [],
        "keywords": [],
        "action_items": []
    }
    
    # Try to extract content opportunities
    co_pattern = r'"title":\s*"([^"]+)"'
    titles = re.findall(co_pattern, raw_text)
    
    desc_pattern = r'"description":\s*"([^"]+)"'
    descriptions = re.findall(desc_pattern, raw_text)
    
    for i, title in enumerate(titles):
        desc = descriptions[i] if i < len(descriptions) else ""
        insights["content_opportunities"].append({
            "title": title,
            "description": desc
        })
    
    # Extract keywords
    kw_pattern = r'"keyword":\s*"([^"]+)"'
    keywords = re.findall(kw_pattern, raw_text)
    for kw in keywords:
        insights["keywords"].append({"keyword": kw})
    
    # Extract questions
    q_pattern = r'"question":\s*"([^"]+)"'
    questions = re.findall(q_pattern, raw_text)
    for q in questions:
        insights["common_questions"].append({"question": q})
    
    # Extract gaps
    gap_pattern = r'"gap":\s*"([^"]+)"'
    gaps = re.findall(gap_pattern, raw_text)
    for gap in gaps:
        insights["content_gaps"].append({"gap": gap})
    
    # Extract pain points
    pain_pattern = r'"pain_point":\s*"([^"]+)"'
    pains = re.findall(pain_pattern, raw_text)
    for pain in pains:
        insights["pain_points"].append({"pain_point": pain})
    
    # Extract themes
    theme_pattern = r'"theme":\s*"([^"]+)"'
    themes = re.findall(theme_pattern, raw_text)
    for theme in themes:
        insights["trending_themes"].append({"theme": theme})
    
    # Extract formats
    format_pattern = r'"format":\s*"([^"]+)"'
    formats = re.findall(format_pattern, raw_text)
    for fmt in formats:
        insights["format_recommendations"].append({"format": fmt})
    
    # Extract actions
    action_pattern = r'"action":\s*"([^"]+)"'
    actions = re.findall(action_pattern, raw_text)
    for action in actions:
        insights["action_items"].append({"action": action})
    
    return insights

def main():
    batch_dir = Path("intermediate_batches")
    all_insights = {
        "content_opportunities": [],
        "common_questions": [],
        "content_gaps": [],
        "pain_points": [],
        "trending_themes": [],
        "format_recommendations": [],
        "keywords": [],
        "action_items": []
    }
    
    # Process each batch file
    for batch_file in sorted(batch_dir.glob("batch_*.json")):
        print(f"Processing {batch_file.name}...")
        
        with open(batch_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if "raw" in data:
            insights = extract_insights_from_raw(data["raw"])
            
            # Merge insights
            for key in all_insights.keys():
                all_insights[key].extend(insights[key])
            
            print(f"  - Found {len(insights['content_opportunities'])} opportunities")
            print(f"  - Found {len(insights['keywords'])} keywords")
            print(f"  - Found {len(insights['common_questions'])} questions")
    
    # Save consolidated insights
    output_file = "content_ideas_parsed.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(all_insights, f, indent=2, ensure_ascii=False)
    
    print(f"\n✓ Saved parsed insights to {output_file}")
    print(f"\nSummary:")
    print(f"  - Total Content Opportunities: {len(all_insights['content_opportunities'])}")
    print(f"  - Total Keywords: {len(all_insights['keywords'])}")
    print(f"  - Total Questions: {len(all_insights['common_questions'])}")
    print(f"  - Total Content Gaps: {len(all_insights['content_gaps'])}")
    print(f"  - Total Pain Points: {len(all_insights['pain_points'])}")
    print(f"  - Total Themes: {len(all_insights['trending_themes'])}")
    print(f"  - Total Format Recommendations: {len(all_insights['format_recommendations'])}")
    print(f"  - Total Action Items: {len(all_insights['action_items'])}")
    
    # Create a readable markdown report
    md_content = f"""# YouTube Content Ideas - Analysis Report

## 📊 Summary

- **Total Content Opportunities**: {len(all_insights['content_opportunities'])}
- **Total Keywords**: {len(all_insights['keywords'])}
- **Total Questions**: {len(all_insights['common_questions'])}
- **Total Content Gaps**: {len(all_insights['content_gaps'])}
- **Total Pain Points**: {len(all_insights['pain_points'])}
- **Total Trending Themes**: {len(all_insights['trending_themes'])}
- **Total Format Recommendations**: {len(all_insights['format_recommendations'])}
- **Total Action Items**: {len(all_insights['action_items'])}

---

## 🎯 TOP CONTENT OPPORTUNITIES

"""
    
    for i, opp in enumerate(all_insights['content_opportunities'][:50], 1):
        md_content += f"{i}. **{opp.get('title', 'N/A')}**\n"
        if opp.get('description'):
            md_content += f"   - {opp['description']}\n"
        md_content += "\n"
    
    md_content += "\n## ❓ COMMON QUESTIONS\n\n"
    for i, q in enumerate(all_insights['common_questions'][:50], 1):
        md_content += f"{i}. {q.get('question', 'N/A')}\n"
    
    md_content += "\n## 🔍 CONTENT GAPS\n\n"
    for i, gap in enumerate(all_insights['content_gaps'][:50], 1):
        md_content += f"{i}. {gap.get('gap', 'N/A')}\n"
    
    md_content += "\n## 😤 PAIN POINTS\n\n"
    for i, pain in enumerate(all_insights['pain_points'][:50], 1):
        md_content += f"{i}. {pain.get('pain_point', 'N/A')}\n"
    
    md_content += "\n## 📈 TRENDING THEMES\n\n"
    for i, theme in enumerate(all_insights['trending_themes'][:30], 1):
        md_content += f"{i}. {theme.get('theme', 'N/A')}\n"
    
    md_content += "\n## 🎬 FORMAT RECOMMENDATIONS\n\n"
    for i, fmt in enumerate(all_insights['format_recommendations'][:30], 1):
        md_content += f"{i}. {fmt.get('format', 'N/A')}\n"
    
    md_content += "\n## 🔑 KEYWORDS\n\n"
    for i, kw in enumerate(all_insights['keywords'][:100], 1):
        md_content += f"{i}. {kw.get('keyword', 'N/A')}\n"
    
    md_content += "\n## ✅ ACTION ITEMS\n\n"
    for i, action in enumerate(all_insights['action_items'][:50], 1):
        md_content += f"{i}. {action.get('action', 'N/A')}\n"
    
    md_file = "content_ideas_parsed.md"
    with open(md_file, 'w', encoding='utf-8') as f:
        f.write(md_content)
    
    print(f"✓ Saved markdown report to {md_file}")

if __name__ == "__main__":
    main()
