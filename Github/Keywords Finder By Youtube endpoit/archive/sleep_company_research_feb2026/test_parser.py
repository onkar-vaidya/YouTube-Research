
import json

def extract_shorts(data):
    results = []
    
    # Traverse to find gridShelfViewModel
    # It seems to be in:
    # contents -> twoColumnSearchResultsRenderer -> primaryContents -> sectionListRenderer -> contents -> itemSectionRenderer -> contents -> gridShelfViewModel
    
    def recursive_find(obj, key):
        if isinstance(obj, dict):
            if key in obj:
                yield obj[key]
            for k, v in obj.items():
                if isinstance(v, (dict, list)):
                    yield from recursive_find(v, key)
        elif isinstance(obj, list):
            for item in obj:
                yield from recursive_find(item, key)

    for grid in recursive_find(data, "gridShelfViewModel"):
        contents = grid.get("contents", [])
        for item in contents:
            if "shortsLockupViewModel" in item:
                short = item["shortsLockupViewModel"]
                
                # Extract ID
                entity_id = short.get("entityId", "")
                video_id = entity_id.replace("shorts-shelf-item-", "")
                
                # Extract Title
                title = ""
                overlay = short.get("overlayMetadata", {})
                primary = overlay.get("primaryText", {})
                title = primary.get("content", "")
                
                # Extract Views
                views = ""
                secondary = overlay.get("secondaryText", {})
                views = secondary.get("content", "")
                
                # Extract Accessibility (maybe useful)
                acc = short.get("accessibilityText", "")
                
                results.append({
                    "id": video_id,
                    "title": title,
                    "views": views,
                    "accessibility": acc,
                    "channel": "Unknown" # Placeholder
                })
                
    return results

with open("debug_shorts.json", "r") as f:
    data = json.load(f)
    shorts = extract_shorts(data)
    print(f"Found {len(shorts)} shorts")
    for s in shorts[:5]:
        print(s)
