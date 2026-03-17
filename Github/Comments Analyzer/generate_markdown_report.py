#!/usr/bin/env python3
"""Generate a readable markdown report from the JSON analysis."""

import json
from pathlib import Path

def main():
    data = json.load(open("content_ideas_schema_enforced.json"))
    insights = data["consolidated_insights"]
    meta = data["report_metadata"]
    
    md = f"""# 📊 YouTube Content Ideas - Analysis Report

**Generated:** {meta['generated_at']}  
**Videos Analyzed:** {meta['total_videos_analyzed']}  
**Batches Processed:** {meta['total_batches']}  
**Model Used:** {meta['model_used']}

---

## 📈 Summary

| Metric | Count |
|--------|-------|
| Content Opportunities | {len(insights['all_content_opportunities'])} |
| Common Questions | {len(insights['all_common_questions'])} |
| Content Gaps | {len(insights['all_content_gaps'])} |
| Pain Points | {len(insights['all_pain_points'])} |
| Trending Themes | {len(insights['all_trending_themes'])} |
| Format Recommendations | {len(insights['all_format_recommendations'])} |
| Keywords | {len(insights['all_keywords'])} |
| Action Items | {len(insights['all_action_items'])} |

---

## 🎯 TOP CONTENT OPPORTUNITIES

"""
    
    for i, opp in enumerate(insights['all_content_opportunities'], 1):
        demand = opp.get('demand_score', 'N/A')
        md += f"### {i}. {opp.get('title', 'N/A')}\n\n"
        md += f"**Description:** {opp.get('description', 'N/A')}\n\n"
        md += f"**Why This Works:** {opp.get('reasoning', 'N/A')}\n\n"
        md += f"**Demand Score:** {demand}/10\n\n"
        md += "---\n\n"
    
    md += "## ❓ COMMON QUESTIONS\n\n"
    for i, q in enumerate(insights['all_common_questions'], 1):
        md += f"{i}. **{q.get('question', 'N/A')}** ({q.get('frequency', 'N/A')}) - {q.get('category', 'N/A')}\n"
    
    md += "\n---\n\n## 🔍 CONTENT GAPS\n\n"
    for i, gap in enumerate(insights['all_content_gaps'], 1):
        md += f"{i}. **{gap.get('gap', 'N/A')}**\n"
        md += f"   - Evidence: {gap.get('evidence', 'N/A')}\n"
        md += f"   - Opportunity: {gap.get('opportunity', 'N/A')}\n\n"
    
    md += "---\n\n## 😤 PAIN POINTS\n\n"
    for i, pain in enumerate(insights['all_pain_points'], 1):
        md += f"{i}. **{pain.get('pain_point', 'N/A')}** (Severity: {pain.get('severity', 'N/A')})\n"
    
    md += "\n---\n\n## 📈 TRENDING THEMES\n\n"
    for i, theme in enumerate(insights['all_trending_themes'], 1):
        md += f"{i}. **{theme.get('theme', 'N/A')}**\n"
        md += f"   - {theme.get('description', 'N/A')}\n\n"
    
    md += "---\n\n## 🎬 FORMAT RECOMMENDATIONS\n\n"
    for i, fmt in enumerate(insights['all_format_recommendations'], 1):
        md += f"{i}. **{fmt.get('format', 'N/A')}**\n"
        md += f"   - {fmt.get('reasoning', 'N/A')}\n\n"
    
    md += "---\n\n## 🔑 KEYWORDS\n\n"
    for i, kw in enumerate(insights['all_keywords'], 1):
        md += f"{i}. **{kw.get('keyword', 'N/A')}** - {kw.get('search_intent', 'N/A')}\n"
    
    md += "\n---\n\n## ✅ ACTION ITEMS\n\n"
    # Sort by priority
    sorted_actions = sorted(insights['all_action_items'], key=lambda x: x.get('priority', 99))
    for i, action in enumerate(sorted_actions, 1):
        md += f"{i}. **[Priority {action.get('priority', 'N/A')}]** {action.get('action', 'N/A')}\n"
        md += f"   - Expected Impact: {action.get('expected_impact', 'N/A')}\n\n"
    
    with open("content_ideas_report.md", "w", encoding="utf-8") as f:
        f.write(md)
    
    print("✓ Report saved to content_ideas_report.md")

if __name__ == "__main__":
    main()
