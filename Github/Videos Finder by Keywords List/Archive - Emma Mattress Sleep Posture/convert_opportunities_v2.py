import json
import csv

input_file = 'Transcript_Analysis/output structured.txt'
output_file = 'final_strategic_opportunities_v2.csv'

try:
    with open(input_file, 'r', encoding='utf-8') as f:
        content = f.read().strip()
        
    # Handle potentially wrapped JSON content
    if '```json' in content:
        content = content.split('```json')[1].split('```')[0]
    elif '```' in content:
        content = content.split('```')[1].split('```')[0]
    
    data = json.loads(content)
        
    rows = []
    
    for item in data:
        evidence = item.get('evidence', {})
        ev_parts = []
        
        if 'repetitive_questions' in evidence:
            qs = '\n- '.join(evidence['repetitive_questions'])
            ev_parts.append(f"REPETITIVE QUESTIONS:\n- {qs}")
            
        if 'pain_points' in evidence:
            pps = '\n- '.join(evidence['pain_points'])
            ev_parts.append(f"PAIN POINTS:\n- {pps}")
            
        if 'market_size' in evidence:
            ev_parts.append(f"MARKET SIZE: {evidence['market_size']}")
            
        if 'competition_level' in evidence:
            ev_parts.append(f"COMPETITION: {evidence['competition_level']}")
            
        rows.append({
            'Rank': item.get('opportunity_rank', ''),
            'Content Idea': item.get('content_idea', ''),
            'Why It\'s a Gap': item.get('why_its_a_gap', ''),
            'Evidence & Quotes': '\n\n'.join(ev_parts),
            'Recommended Strategy': item.get('recommended_structure', ''),
            'Target Audience': item.get('target_audience', ''),
            'Potential / Impact': item.get('monetization_potential', '')
        })
        
    # Write to CSV
    headers = ['Rank', 'Content Idea', 'Why It\'s a Gap', 'Evidence & Quotes', 'Recommended Strategy', 'Target Audience', 'Potential / Impact']
    
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)
        
    print(f"✅ Successfully created {output_file}")
    print(f"   Contains {len(rows)} high-value opportunities")

except Exception as e:
    print(f"❌ Error converting to CSV: {e}")
