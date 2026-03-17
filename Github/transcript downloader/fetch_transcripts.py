import asyncio
import os
import whisper
import warnings
import time
import ssl
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError
from download_audio_robust import download_audio_robust as download_audio

# Fix SSL issue on Mac
ssl._create_default_https_context = ssl._create_unverified_context

# Filter warnings
warnings.filterwarnings("ignore")

INPUT_FILE = "sleep_video_ids.txt"
OUTPUT_DIR = "Sleep_Transcripts"
CONCURRENCY = 5  # Number of concurrent browser tabs
MODEL_SIZE = "base"  # Whisper model: tiny, base, small, medium, large

os.makedirs(OUTPUT_DIR, exist_ok=True)

# Global Whisper model (loaded once when needed)
whisper_model = None

def load_whisper_model():
    """Load Whisper model once and cache it"""
    global whisper_model
    if whisper_model is None:
        print(f"\n[WHISPER] Loading model '{MODEL_SIZE}'... (This might take a moment)")
        start = time.time()
        whisper_model = whisper.load_model(MODEL_SIZE)
        print(f"[WHISPER] Model loaded in {time.time() - start:.2f}s\n")
    return whisper_model

def transcribe_audio_file(audio_path, output_path, video_id):
    """Transcribe audio file using Whisper and save to output_path"""
    model = load_whisper_model()
    
    print(f"[WHISPER] Transcribing {video_id}...")
    start_time = time.time()
    
    try:
        result = model.transcribe(audio_path, task="translate")
        segments = result["segments"]
        
        # Write to file in format: "MM:SS Text"
        with open(output_path, "w", encoding="utf-8") as f:
            for segment in segments:
                start = segment['start']
                text = segment['text'].strip()
                
                # Format timestamp
                minutes = int(start // 60)
                seconds = int(start % 60)
                timestamp = f"{minutes}:{seconds:02d}"
                
                f.write(f"{timestamp} {text}\n")
        
        duration = time.time() - start_time
        print(f"[WHISPER] ✓ Transcribed in {duration:.2f}s")
        return True
        
    except Exception as e:
        print(f"[WHISPER] ✗ Failed: {e}")
        return False

async def scrape_transcript_browser(context, video_id, semaphore):
    """Try to scrape transcript from YouTube using browser (existing captions)"""
    async with semaphore:
        page = await context.new_page()
        output_path = f"{OUTPUT_DIR}/{video_id}.txt"
        
        print(f"[BROWSER] Attempting {video_id}...")
        url = f"https://www.youtube.com/watch?v={video_id}"
        
        try:
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await asyncio.sleep(1)
            
            # Expand description
            try:
                more_button = page.locator("tp-yt-paper-button#expand").first
                try:
                    await more_button.wait_for(state="visible", timeout=5000)
                    await more_button.click()
                    await asyncio.sleep(1)
                except:
                    pass
                
                # Try to find "Show transcript" button
                btn_section = page.locator("ytd-video-description-transcript-section-renderer button").first
                btn_aria = page.locator("button[aria-label='Show transcript']").first
                btn_text = page.get_by_text("Show transcript", exact=False).first

                clicked = False
                for btn in [btn_section, btn_aria, btn_text]:
                    try:
                        if await btn.is_visible():
                            await btn.click()
                            clicked = True
                            break
                    except:
                        continue
                
                # Fallback: three-dot menu
                if not clicked:
                    try:
                        menu_btn = page.locator("ytd-menu-renderer button[aria-label='More actions']").first
                        if await menu_btn.is_visible():
                            await menu_btn.click()
                            await asyncio.sleep(0.5)
                            transcript_menu_item = page.get_by_text("Show transcript", exact=False).first
                            if await transcript_menu_item.is_visible():
                                await transcript_menu_item.click()
                                clicked = True
                    except:
                        pass
                
                if not clicked:
                    await page.close()
                    return False
                    
            except Exception:
                await page.close()
                return False

            # Wait for transcript container
            try:
                container = None
                container_selectors = [
                    "ytd-transcript-segment-list-renderer #segments-container",
                    "ytd-engagement-panel-section-list-renderer #content",
                    "#segments-container"
                ]
                
                for selector in container_selectors:
                    try:
                        c = page.locator(selector).first
                        await c.wait_for(state="attached", timeout=10000)
                        container = c
                        break
                    except:
                        continue
                
                if not container:
                    await page.close()
                    return False
                    
                await page.locator("ytd-transcript-segment-renderer").first.wait_for(state="visible", timeout=20000)
            except PlaywrightTimeoutError:
                await page.close()
                return False

            # Scroll to load all segments
            last_height = await container.evaluate("element => element.scrollHeight")
            
            while True:
                await container.evaluate("element => element.scrollTo(0, element.scrollHeight)")
                await asyncio.sleep(1)
                
                new_height = await container.evaluate("element => element.scrollHeight")
                if new_height == last_height:
                    break
                last_height = new_height

            # Extract all segments
            segments = await page.locator("ytd-transcript-segment-renderer").all()
            
            lines = []
            for seg in segments:
                data = await seg.evaluate("""el => {
                    const ts = el.querySelector('.segment-timestamp')?.textContent?.trim() || '';
                    const txt = el.querySelector('.segment-text')?.textContent?.trim() || '';
                    return {ts, txt};
                }""")
                
                if data['ts'] and data['txt']:
                    lines.append(f"{data['ts']} {data['txt']}")

            # Save to file
            if lines:
                with open(output_path, "w") as f:
                    f.write("\n".join(lines))
                print(f"[BROWSER] ✓ Saved {len(lines)} lines")
                await page.close()
                return True
            else:
                await page.close()
                return False

        except Exception as e:
            await page.close()
            return False

async def process_video(context, video_id, semaphore, failed_browser_ids):
    """Process a single video: try browser first, then audio fallback"""
    output_path = f"{OUTPUT_DIR}/{video_id}.txt"
    
    # Skip if already exists
    if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
        print(f"[SKIP] {video_id} - Already exists")
        return "skipped"
    
    # Try browser scraping first
    browser_success = await scrape_transcript_browser(context, video_id, semaphore)
    
    if browser_success:
        return "browser"
    
    # Browser failed, add to failed list for audio processing
    print(f"[BROWSER] ✗ No captions found for {video_id}")
    failed_browser_ids.append(video_id)
    return "needs_audio"

async def main():
    if not os.path.exists(INPUT_FILE):
        print(f"Input file {INPUT_FILE} not found!")
        return

    # Read video IDs
    video_ids = []
    with open(INPUT_FILE, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("Video ID") or line.startswith("Videos LInk"):
                continue
            
            # Extract ID if it's a URL
            if "v=" in line:
                import re
                match = re.search(r'v=([a-zA-Z0-9_-]{11})', line)
                if match:
                    video_ids.append(match.group(1))
            elif len(line) == 11:
                video_ids.append(line)

    print(f"=" * 60)
    print(f"TRANSCRIPT FETCHER - Processing {len(video_ids)} videos")
    print(f"Strategy: Browser captions first → Audio transcription fallback")
    print(f"=" * 60)

    # Phase 1: Try browser scraping
    # print(f"\n📋 PHASE 1: Browser Scraping ({CONCURRENCY} concurrent tabs)")
    # print("-" * 60)
    
    # failed_browser_ids = []
    
    # async with async_playwright() as p:
    #     browser = await p.chromium.launch(headless=True)
    #     context = await browser.new_context(
    #         user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    #     )
    #     
    #     semaphore = asyncio.Semaphore(CONCURRENCY)
    #     tasks = [process_video(context, vid, semaphore, failed_browser_ids) for vid in video_ids]
    #     results = await asyncio.gather(*tasks)
    #     
    #     await browser.close()
    
    # browser_success = results.count("browser")
    # skipped = results.count("skipped")
    
    # print(f"\n📊 Phase 1 Results:")
    # print(f"  ✓ Browser success: {browser_success}")
    # print(f"  ⊘ Skipped (existing): {skipped}")
    # print(f"  ✗ Needs audio fallback: {len(failed_browser_ids)}")
    
    # SKIP PHASE 1 AND GO DIRECTLY TO PHASE 2
    failed_browser_ids = video_ids
    browser_success = 0
    
    # Phase 2: Audio transcription for failed browser attempts
    if failed_browser_ids:
        print(f"\n🎵 PHASE 2: Audio Transcription Fallback")
        print("-" * 60)
        
        # Ensure audio dir exists (created by robust script usually)
        os.makedirs("audio_downloads", exist_ok=True)
        
        # Concurrency control
        download_sem = asyncio.Semaphore(3)  # Max 3 concurrent downloads
        transcribe_sem = asyncio.Semaphore(1) # Max 1 concurrent transcription (CPU/GPU intensive)
        
        audio_success = 0
        audio_failed = []
        transcribed_count = 0
        
        async def process_audio_fallback(video_id):
            nonlocal audio_success, transcribed_count
            
            # 1. Download (Concurrent)
            async with download_sem:
                 # Run blocking download in thread
                success = await asyncio.to_thread(download_audio, video_id)
            
            if not success:
                print(f"[AUDIO] ✗ Download failed for {video_id}")
                audio_failed.append(video_id)
                return False
                
            audio_path = f"audio_downloads/{video_id}.m4a"
            
            # 2. Transcribe (Sequential-ish)
            async with transcribe_sem:
                output_path = f"{OUTPUT_DIR}/{video_id}.txt"
                if await asyncio.to_thread(transcribe_audio_file, audio_path, output_path, video_id):
                    audio_success += 1
                    transcribed_count += 1
                    return True
                else:
                    audio_failed.append(video_id)
                    return False

        # Create tasks for all videos
        tasks = [process_audio_fallback(vid) for vid in failed_browser_ids]
        
        # Run all tasks (execution order managed by semaphores)
        await asyncio.gather(*tasks)
        
        print(f"\n📊 Phase 2 Results:")
        print(f"  ✓ Audio transcription success: {transcribed_count}")
        print(f"  ✗ Failed: {len(audio_failed)}")
        
        if audio_failed:
            print(f"\n❌ Failed video IDs:")
            for vid in audio_failed:
                print(f"  - {vid}")
    
    # Final summary
    total_success = browser_success + (audio_success if failed_browser_ids else 0)
    print(f"\n" + "=" * 60)
    print(f"✅ FINAL RESULTS: {total_success}/{len(video_ids)} transcripts obtained")
    print(f"=" * 60)

if __name__ == "__main__":
    asyncio.run(main())
