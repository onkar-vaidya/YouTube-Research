#!/usr/bin/env python3
"""
Instagram Batch Extractor - Coordinates browser extraction
"""

import json
import csv
from datetime import datetime

# Profile list
PROFILES = """houseofinteriors.co
rk_farnichar_latur_
_anshika.creations
crafty_flower__
gujjuartandcraft
softblush_noor
ugcbynidhi11
randi_richter
decorating__mi_casa
creativeshinn
_.radhikatiwari._
jasinyavanputten
surekhinteriorbyshubham_patil
omairdesigner
luxuriateworld
vk_passiondeco_officiel
chetna_r_corner
lipsadcraft
brickbrownofficial
youngnagisa
klk.interiors
lacasadiclaudia2022
stylewithanku
peaches.and.glow
interiorswithbecky
deeps_craft
cameliadiycraft
memories_insite
riyascreativecorner
gulnoorhomes
thecraftcardio
ourlittlepieceofidahome
dailyoriginalvids
navid_metal_wood
want.zamora
green_decorzone
interior_xpressions
homesajawat
ahouse_to_myhome
the.quirkartforhome
kayla.amme
explore_home_inspo
pallavi.sonowal""".strip().split('\n')

def save_results(all_results):
    """Save collected results to CSV and JSON"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # CSV
    csv_file = f"instagram_all_videos_{timestamp}.csv"
    with open(csv_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Profile', 'Post URL', 'Shortcode', 'Views', 'Likes', 'Rank'])
        writer.writerows(all_results)
    
    # JSON
    json_file = f"instagram_all_videos_{timestamp}.json"
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)
    
    print(f"\n✓ Saved {len(all_results)} videos to:")
    print(f"  - {csv_file}")
    print(f"  - {json_file}")

if __name__ == "__main__":
    print(f"Total profiles to process: {len(PROFILES)}")
    print("This script coordinates the browser extraction.")
    print("The AI assistant will handle the actual extraction.")
