import asyncio
import os
from playwright.async_api import async_playwright, TimeoutError

INPUT_FILE = "failed_ids.txt"
OUTPUT_DIR = "New_Transcripts"
CONCURRENCY = 1  # Process one at a time for better reliability

os.makedirs(OUTPUT_DIR, exist_ok=True)

async def scrape_transcript(context, video_id, semaphore):
    async with semaphore:
        page = await context.new_page()
        output_path = f"{OUTPUT_DIR}/{video_id}.txt"
        
        # Skip if already exists
        if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
            print(f"[SKIP] Already processed: {video_id}")
            await page.close()
            return True

        print(f"[START] Processing {video_id}...")
        # Force standard watch URL even for shorts to ensure consistent UI
        url = f"https://www.youtube.com/watch?v={video_id}"
        
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await asyncio.sleep(3)  # Let page fully settle and JS execute
            
            # 1. Expand description to find "Show transcript"
            try:
                # First, click "...more" in description if visible
                more_button = page.locator("tp-yt-paper-button#expand").first
                try:
                    await more_button.wait_for(state="visible", timeout=5000)
                    await more_button.click()
                    await asyncio.sleep(1)  # Wait for description to expand
                except:
                    pass  # Description might already be expanded or not present
                
                # Now look for the Show transcript button (based on live inspection)
                btn = page.locator("button[aria-label='Show transcript']").first
                
                try:
                    await btn.wait_for(state="visible", timeout=10000)
                    await btn.click()
                    print(f"[INFO] Clicked 'Show transcript' button for {video_id}")
                    await asyncio.sleep(5)  # Give panel more time to appear and render
                except:
                    print(f"[FAIL] 'Show transcript' button not found for {video_id}")
                    await page.close()
                    return False
                
                    
            except Exception as e:
                print(f"[ERROR] UI Interaction failed for {video_id}: {e}")
                await page.close()
                return False

            # 2. Wait for transcript segments to appear (more reliable than waiting for panel)
            try:
                # Wait for the first transcript segment to appear
                await page.locator("ytd-transcript-segment-renderer").first.wait_for(state="attached", timeout=30000)
                print(f"[INFO] Transcript segments loaded for {video_id}")
                # Give it time to fully render
                await asyncio.sleep(3)
            except TimeoutError:
                print(f"[FAIL] Transcript segments did not load for {video_id}")
                await page.close()
                return False

            # 3. Scroll to load all segments (Big transcript handling)
            print(f"[SCROLL] Loading full transcript for {video_id}...")
            
            # Get the scrollable container
            container = page.locator("ytd-transcript-segment-list-renderer").first
            
            # Get initial scroll height
            last_height = await container.evaluate("element => element.scrollHeight")
            
            while True:
                # Scroll to bottom of container
                await container.evaluate("element => element.scrollTo(0, element.scrollHeight)")
                await asyncio.sleep(1) # Wait for lazy load
                
                new_height = await container.evaluate("element => element.scrollHeight")
                if new_height == last_height:
                    break # Reached bottom
                last_height = new_height

            # 4. Extract all segments (based on live inspection)
            segments = await page.locator("ytd-transcript-segment-renderer").all()
            
            lines = []
            for seg in segments:
                # Extract timestamp and text using the correct selectors from live inspection
                # Timestamp: .segment-start-offset
                # Text: yt-formatted-string.segment-text
                
                data = await seg.evaluate("""el => {
                    const ts = el.querySelector('.segment-start-offset')?.textContent?.trim() || '';
                    const txt = el.querySelector('yt-formatted-string.segment-text')?.textContent?.trim() || '';
                    return {ts, txt};
                }""")
                
                if data['ts'] and data['txt']:
                    lines.append(f"{data['ts']} {data['txt']}")

            # 5. Save to file
            if lines:
                with open(output_path, "w") as f:
                    f.write("\n".join(lines))
                print(f"[SUCCESS] Saved {len(lines)} lines for {video_id}")
                await page.close()
                return True
            else:
                print(f"[FAIL] No transcript lines extracted for {video_id}")
                await page.close()
                return False

        except Exception as e:
            print(f"[ERROR] Processing {video_id}: {e}")
            # await page.screenshot(path=f"error_{video_id}.png")
            await page.close()
            return False

async def main():
    if not os.path.exists(INPUT_FILE):
        print(f"Input file {INPUT_FILE} not found!")
        return

    import re
    video_ids = []
    with open(INPUT_FILE, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("Video ID") or line.startswith("Videos LInk"):
                continue
            
            # Extract ID from URL
            # Supports:
            # - https://www.youtube.com/watch?v=VIDEO_ID
            # - https://www.youtube.com/shorts/VIDEO_ID
            # - Just VIDEO_ID (legacy)
            
            # Try shorts regex
            shorts_match = re.search(r'/shorts/([a-zA-Z0-9_-]{11})', line)
            # Try watch regex
            watch_match = re.search(r'v=([a-zA-Z0-9_-]{11})', line)
            
            if shorts_match:
                video_ids.append(shorts_match.group(1))
            elif watch_match:
                video_ids.append(watch_match.group(1))
            elif len(line) == 11 and "youtube.com" not in line: # Basic ID check
                video_ids.append(line)
            else:
                # Fallback: maybe it IS just an ID but different length/format or we can't parse it
                # print(f"Could not parse ID from: {line}")
                pass

    print(f"Loaded {len(video_ids)} video IDs. Starting scraper with {CONCURRENCY} concurrent tabs...")

    async with async_playwright() as p:
        # Launch Brave browser in visible mode for testing
        browser = await p.chromium.launch(
            headless=False,
            # executable_path="/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"
        )
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        
        semaphore = asyncio.Semaphore(CONCURRENCY)
        tasks = []
        
        for vid in video_ids:
            tasks.append(scrape_transcript(context, vid, semaphore))
            
        # Run all tasks
        results = await asyncio.gather(*tasks)
        
        success_count = results.count(True)
        print(f"\nFinished! Success: {success_count}/{len(video_ids)}")
        
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
