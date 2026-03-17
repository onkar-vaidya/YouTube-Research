import asyncio
import os
import csv
import re
from playwright.async_api import async_playwright, TimeoutError

# Configuration
INPUT_CSV = "emma_mattress_clean.csv"
OUTPUT_DIR = "Emma_Transcripts"
CONCURRENCY = 2  # Process 2 at a time for better reliability

os.makedirs(OUTPUT_DIR, exist_ok=True)

def extract_video_id(url):
    """Extract video ID from YouTube URL"""
    # Try shorts regex
    shorts_match = re.search(r'/shorts/([a-zA-Z0-9_-]{11})', url)
    # Try watch regex
    watch_match = re.search(r'v=([a-zA-Z0-9_-]{11})', url)
    
    if shorts_match:
        return shorts_match.group(1)
    elif watch_match:
        return watch_match.group(1)
    elif len(url) == 11 and "youtube.com" not in url:  # Basic ID check
        return url
    return None

async def scrape_transcript(context, video_id, video_info, semaphore):
    """Scrape transcript for a single video using browser automation"""
    async with semaphore:
        page = await context.new_page()
        output_path = f"{OUTPUT_DIR}/{video_id}.txt"
        
        # Skip if already exists
        if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
            print(f"[SKIP] Already processed: {video_id} - {video_info['title'][:50]}")
            await page.close()
            return {"video_id": video_id, "status": "skipped", "info": video_info}

        print(f"[START] {video_id} - {video_info['title'][:50]}...")
        url = f"https://www.youtube.com/watch?v={video_id}"
        
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await asyncio.sleep(3)  # Let page fully settle
            
            # 1. Expand description to find "Show transcript"
            try:
                # First, click "...more" in description if visible
                more_button = page.locator("tp-yt-paper-button#expand").first
                try:
                    await more_button.wait_for(state="visible", timeout=5000)
                    await more_button.click()
                    await asyncio.sleep(1)
                except:
                    pass  # Description might already be expanded
                
                # Look for the Show transcript button
                btn = page.locator("button[aria-label='Show transcript']").first
                
                try:
                    await btn.wait_for(state="visible", timeout=10000)
                    await btn.click()
                    print(f"[INFO] Clicked 'Show transcript' button")
                    await asyncio.sleep(5)
                except:
                    print(f"[FAIL] 'Show transcript' button not found for {video_id}")
                    await page.close()
                    return {"video_id": video_id, "status": "no_transcript", "info": video_info}
                    
            except Exception as e:
                print(f"[ERROR] UI Interaction failed: {e}")
                await page.close()
                return {"video_id": video_id, "status": "error", "info": video_info, "error": str(e)}

            # 2. Wait for transcript segments to appear
            try:
                await page.locator("ytd-transcript-segment-renderer").first.wait_for(state="attached", timeout=30000)
                print(f"[INFO] Transcript segments loaded")
                await asyncio.sleep(3)
            except TimeoutError:
                print(f"[FAIL] Transcript segments did not load")
                await page.close()
                return {"video_id": video_id, "status": "timeout", "info": video_info}

            # 3. Scroll to load all segments
            print(f"[SCROLL] Loading full transcript...")
            container = page.locator("ytd-transcript-segment-list-renderer").first
            
            last_height = await container.evaluate("element => element.scrollHeight")
            
            while True:
                await container.evaluate("element => element.scrollTo(0, element.scrollHeight)")
                await asyncio.sleep(1)
                
                new_height = await container.evaluate("element => element.scrollHeight")
                if new_height == last_height:
                    break
                last_height = new_height

            # 4. Extract all segments
            segments = await page.locator("ytd-transcript-segment-renderer").all()
            
            lines = []
            for seg in segments:
                data = await seg.evaluate("""el => {
                    const ts = el.querySelector('.segment-start-offset')?.textContent?.trim() || '';
                    const txt = el.querySelector('yt-formatted-string.segment-text')?.textContent?.trim() || '';
                    return {ts, txt};
                }""")
                
                if data['ts'] and data['txt']:
                    lines.append(f"{data['ts']} {data['txt']}")

            # 5. Save to file
            if lines:
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(f"Video ID: {video_id}\n")
                    f.write(f"Title: {video_info['title']}\n")
                    f.write(f"Channel: {video_info['channel']}\n")
                    f.write(f"Views: {video_info['views']}\n")
                    f.write(f"URL: {video_info['url']}\n")
                    f.write("\n" + "="*80 + "\n\n")
                    f.write("\n".join(lines))
                print(f"[SUCCESS] Saved {len(lines)} lines")
                await page.close()
                return {"video_id": video_id, "status": "success", "info": video_info, "lines": len(lines)}
            else:
                print(f"[FAIL] No transcript lines extracted")
                await page.close()
                return {"video_id": video_id, "status": "no_lines", "info": video_info}

        except Exception as e:
            print(f"[ERROR] {e}")
            await page.close()
            return {"video_id": video_id, "status": "error", "info": video_info, "error": str(e)}

async def main():
    if not os.path.exists(INPUT_CSV):
        print(f"Input file {INPUT_CSV} not found!")
        return

    # Read CSV and extract video info
    videos = []
    with open(INPUT_CSV, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            video_id = extract_video_id(row['Video Link'])
            if video_id:
                videos.append({
                    'video_id': video_id,
                    'url': row['Video Link'],
                    'title': row['Video Title'],
                    'channel': row['Channel'],
                    'views': row['Views'],
                    'keyword': row['Keyword']
                })

    print(f"="*80)
    print(f"EMMA MATTRESS TRANSCRIPT DOWNLOADER")
    print(f"Total videos to process: {len(videos)}")
    print(f"Output directory: {OUTPUT_DIR}")
    print(f"Concurrency: {CONCURRENCY}")
    print(f"="*80)
    print()

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=False  # Set to True for headless mode
        )
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        
        semaphore = asyncio.Semaphore(CONCURRENCY)
        tasks = []
        
        for video in videos:
            tasks.append(scrape_transcript(context, video['video_id'], video, semaphore))
            
        # Run all tasks
        results = await asyncio.gather(*tasks)
        
        # Summary statistics
        print("\n" + "="*80)
        print("SUMMARY")
        print("="*80)
        
        stats = {
            "success": 0,
            "skipped": 0,
            "no_transcript": 0,
            "timeout": 0,
            "error": 0,
            "no_lines": 0
        }
        
        failed_videos = []
        
        for result in results:
            status = result.get("status", "unknown")
            stats[status] = stats.get(status, 0) + 1
            
            if status not in ["success", "skipped"]:
                failed_videos.append(result)
        
        print(f"Total videos: {len(videos)}")
        print(f"Success: {stats['success']}")
        print(f"Skipped (already exists): {stats['skipped']}")
        print(f"No transcript available: {stats['no_transcript']}")
        print(f"Timeout: {stats['timeout']}")
        print(f"No lines extracted: {stats['no_lines']}")
        print(f"Errors: {stats['error']}")
        
        # Save failed videos to a file
        if failed_videos:
            with open("failed_emma_videos.txt", "w", encoding="utf-8") as f:
                for vid in failed_videos:
                    f.write(f"{vid['video_id']}\t{vid['status']}\t{vid['info']['title']}\n")
            print(f"\nFailed videos saved to: failed_emma_videos.txt")
        
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
