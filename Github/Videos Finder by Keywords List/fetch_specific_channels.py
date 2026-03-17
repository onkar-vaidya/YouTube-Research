import requests
import pandas as pd
import time

API_KEY = "AIzaSyALFo-nmWGq_ddLwzwvhgM98nxvaWVygVg"
OUTPUT_FILE = "target_channels_stats.csv"

target_channels = [
    "CA Rachana Phadke Ranade",
    "Neeraj Arora",
    "Tax Guru Ji",
    "CA Naresh Aggarwal",
    "CA Guru Ji",
    "CA Dilip Badlani",
    "Fin91",
    "Study At Home",
    "Santosh Kumar",
    "CA Bhanwar Borana",
    "Wisdom CA",
    "CA Parag Gupta",
    "CA Mayank Kothari",
    "CA Nagendra Sah",
    "Pathway to CA – With CA Arihant",
    "CA. Ranjeet Kunwar",
    "Invest Aaj For Kal",
    "CA Rajkumar IDT Classes",
    "CA Rahul Garg – RSA – Rahul Shikha Academy",
    "CA Nitin Goel",
    "CA Anshul Agarwal",
    "CA Hardik Manchandana",
    "Arjun Chhabra",
    "CA Gurpreet Singh",
    "Vishwas CA",
    "Love Kaushik",
    "CA Pranav Popat",
    "Anurag Chauhan",
    "Harshad Jaju Sir",
    "CA Nishant Kumar"
]

def search_channel(query):
    # Search for the channel by name
    search_url = f"https://www.googleapis.com/youtube/v3/search?part=snippet&type=channel&q={requests.utils.quote(query)}&maxResults=1&key={API_KEY}"
    try:
        resp = requests.get(search_url)
        data = resp.json()
        if 'items' in data and len(data['items']) > 0:
            return data['items'][0]['id']['channelId']
        return None
    except Exception as e:
        print(f"Error searching for {query}: {e}")
        return None

def get_channel_stats(channel_id):
    # Fetch accurate stats for the channel ID
    stats_url = f"https://www.googleapis.com/youtube/v3/channels?part=snippet,statistics&id={channel_id}&key={API_KEY}"
    try:
        resp = requests.get(stats_url)
        data = resp.json()
        if 'items' in data and len(data['items']) > 0:
            item = data['items'][0]
            st = item.get('statistics', {})
            sn = item.get('snippet', {})
            
            # Construct channel link
            # fallback to channel ID link if customUrl is not available
            custom_url = sn.get('customUrl', '')
            if custom_url:
                if not custom_url.startswith('@'):
                    custom_url = '@' + custom_url
                link = f"https://www.youtube.com/{custom_url}"
            else:
                link = f"https://www.youtube.com/channel/{channel_id}"
                
            return {
                'Channel ID': channel_id,
                'API Channel Title': sn.get('title', ''),
                'Current Subscribers': int(st.get('subscriberCount', 0)),
                'Total Views': int(st.get('viewCount', 0)),
                'Video Count': int(st.get('videoCount', 0)),
                'Channel Link': link
            }
        return None
    except Exception as e:
        print(f"Error fetching stats for {channel_id}: {e}")
        return None

def main():
    print("="*60)
    print("🎯 Target Channels API Fetcher")
    print("="*60)
    
    results = []
    
    for i, name in enumerate(target_channels, 1):
        print(f"[{i}/{len(target_channels)}] Querying: '{name}'...")
        cid = search_channel(name)
        if cid:
            stats = get_channel_stats(cid)
            if stats:
                stats['Queried Name'] = name
                results.append(stats)
                print(f"   ✅ Found: {stats['API Channel Title']} -> {stats['Current Subscribers']:,} subs")
            else:
                print(f"   ⚠️ Could not fetch stats for Channel ID: {cid}")
                results.append({'Queried Name': name, 'Error': 'Failed to fetch stats'})
        else:
            print(f"   ❌ Could not find channel for query.")
            results.append({'Queried Name': name, 'Error': 'Not found in search'})
            
        time.sleep(0.5) # safe rate limit
        
    # Create the mapped DataFrame with exactly the requested headers
    if len(results) > 0:
        mapped_data = []
        for r in results:
            mapped_data.append({
                'Channel': r.get('API Channel Title', r.get('Queried Name')),
                'Channel Link': r.get('Channel Link', ''),
                'Ranked Video Views (from Scrape)': pd.NA,
                'Number of Videos Ranked': pd.NA,
                'Avg Views per Video': pd.NA,
                'Subscribers': r.get('Current Subscribers', pd.NA),
                'Total Channel Views (All Time)': r.get('Total Views', pd.NA),
                'Unique Keywords Reached': pd.NA
            })
        
        df = pd.DataFrame(mapped_data)
    else:
        df = pd.DataFrame()
        
    print(f"\n💾 Saving data to {OUTPUT_FILE}...")
    df.to_csv(OUTPUT_FILE, index=False)
    print("✨ Job complete! CSV is ready.")

if __name__ == "__main__":
    main()
