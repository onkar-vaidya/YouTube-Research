import asyncio
import os
from playwright.async_api import async_playwright

INPUT_FILE = "video_ids.txt"
OUTPUT_DIR = "audio_downloads"
CONCURRENCY = 3  # Lower concurrency to avoid detection

os.makedirs(OUTPUT_DIR, exist_ok=True)

async def download_audio_stream(context, video_id, semaphore):
    async with semaphore:
        output_path = f"{OUTPUT_DIR}/{video_id}.webm" # YouTube usually serves webm audio
        final_path = f"{OUTPUT_DIR}/{video_id}.m4a"
        
        # Skip if exists
        if (os.path.exists(output_path) and os.path.getsize(output_path) > 0) or \
           (os.path.exists(final_path) and os.path.getsize(final_path) > 0):
            print(f"[SKIP] Already downloaded: {video_id}")
            return True

        print(f"[START] Processing {video_id}...")
        page = await context.new_page()
        
        audio_url = None
        
        # Intercept network requests to find audio
        async def handle_request(route, request):
            nonlocal audio_url
            if "videoplayback" in request.url and "mime=audio" in request.url:
                # Found audio stream!
                if not audio_url:
                    audio_url = request.url
                    # print(f"   -> Found audio stream for {video_id}")
            await route.continue_()

        await page.route("**/*", handle_request)
        
        try:
            url = f"https://www.youtube.com/watch?v={video_id}"
            await page.goto(url, wait_until="commit") # Don't need full load, just enough to start playback
            
            # Wait for audio URL to be captured
            for _ in range(20): # Wait up to 10 seconds
                if audio_url:
                    break
                await asyncio.sleep(0.5)
            
            if not audio_url:
                # Try clicking play if needed?
                try:
                    await page.click("button.ytp-large-play-button", timeout=2000)
                except:
                    pass
                await asyncio.sleep(2)
            
            await page.close()
            
            if audio_url:
                # Download the stream efficiently using curl or python requests
                # For simplicity/speed, let's use curl
                # Note: webm is the container, opus is usually the codec
                print(f"[DOWNLOADING] {video_id}...")
                proc = await asyncio.create_subprocess_shell(
                    f'curl -s -o "{output_path}" "{audio_url}"',
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                await proc.communicate()
                
                if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                    print(f"[SUCCESS] Downloaded: {video_id}")
                    return True
                else:
                    print(f"[FAIL] Download failed (empty file): {video_id}")
                    return False
            else:
                print(f"[FAIL] No audio stream found for {video_id}")
                return False

        except Exception as e:
            print(f"[ERROR] {video_id}: {e}")
            try:
                await page.close()
            except:
                pass
            return False

async def main():
    if not os.path.exists(INPUT_FILE):
        print(f"Input file {INPUT_FILE} not found!")
        return

    # Read video IDs
    video_ids = []
    with open(INPUT_FILE, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("Video ID"):
                continue
            if len(line) == 11:
                video_ids.append(line)

    print(f"=" * 60)
    print(f"BROWSER AUDIO DOWNLOADER - Processing {len(video_ids)} videos")
    print(f"=" * 60)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        
        semaphore = asyncio.Semaphore(CONCURRENCY)
        tasks = [download_audio_stream(context, vid, semaphore) for vid in video_ids]
        
        # Run in batches to avoid overwhelming resources
        batch_size = 10
        for i in range(0, len(tasks), batch_size):
            batch = tasks[i:i + batch_size]
            await asyncio.gather(*batch)
            
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
