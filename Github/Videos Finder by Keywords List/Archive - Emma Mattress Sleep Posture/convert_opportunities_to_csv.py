import json
import csv
import os

input_file = 'Transcript_Analysis/Output.txt'
output_file = 'final_strategic_opportunities.csv'

try:
    with open(input_file, 'r', encoding='utf-8') as f:
        content = f.read().strip()
        
    # Handle potential markdown wrapping
    if '```json' in content:
        content = content.split('```json')[1].split('```')[0]
    elif '```' in content:
        content = content.split('```')[1].split('```')[0]
    
    content = content.strip()
    data = json.loads(content)
        
    rows = []
    
    # 1. Content Opportunities
    for item in data.get('content_opportunities', []):
        evidence = item.get('evidence', {})
        # Flatten evidence into a bulleted list for readable cell content
        ev_parts = []
        if 'repetitive_questions' in evidence:
            qs = '\n- '.join(evidence['repetitive_questions'])
            ev_parts.append(f"QUESTIONS:\n- {qs}")
        if 'pain_points' in evidence:
            pps = '\n- '.join(evidence['pain_points'])
            ev_parts.append(f"PAIN POINTS:\n- {pps}")
        if 'market_size' in evidence:
            ev_parts.append(f"MARKET DATA: {evidence['market_size']}")
        if 'competition_level' in evidence:
            ev_parts.append(f"COMPETITION: {evidence['competition_level']}")
            
        rows.append({
            'Category': 'Strategic Opportunity',    # Removed emoji
            'Rank': item.get('opportunity_rank', ''),
            'Content Idea': item.get('content_idea', ''),
            'Why It\'s a Gap': item.get('why_its_a_gap', ''),
            'Evidence & Quotes': '\n\n'.join(ev_parts),
            'Recommended Strategy': item.get('recommended_structure', ''),
            'Target Audience': item.get('target_audience', ''),
            'Potential / Impact': item.get('monetization_potential', '')
        })
        
    # 2. Quick Wins
    for item in data.get('quick_wins', []):
        rows.append({
            'Category': 'Quick Win',                # Removed emoji
            'Rank': '-',
            'Content Idea': item.get('idea', ''),
            'Why It\'s a Gap': item.get('why', ''),
            'Evidence & Quotes': '',
            'Recommended Strategy': 'Execute immediately - low effort high reward',
            'Target Audience': 'Existing subscribers / Search traffic',
            'Potential / Impact': item.get('expected_impact', '')
        })

    # 3. Innovation Zones
    for item in data.get('innovation_zones', []):
        rows.append({
            'Category': 'Innovation Zone',          # Removed emoji
            'Rank': '-',
            'Content Idea': item.get('theme', ''),
            'Why It\'s a Gap': 'Emerging or Underserved Market Need',
            'Evidence & Quotes': item.get('evidence', ''),
            'Recommended Strategy': item.get('suggested_approach', ''),
            'Target Audience': 'Early adopters / Niche segments',
            'Potential / Impact': 'Blue Ocean Opportunity'
        })

    # Write to CSV
    headers = ['Category', 'Rank', 'Content Idea', 'Why It\'s a Gap', 'Evidence & Quotes', 'Recommended Strategy', 'Target Audience', 'Potential / Impact']
    
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)
        
    print(f"✅ Successfully created {output_file}")
    print(f"   Contains {len(rows)} actionable insights")
    print(f"   Ready for import into Google Sheets (Header row included)")

except Exception as e:
    print(f"❌ Error converting to CSV: {e}")
