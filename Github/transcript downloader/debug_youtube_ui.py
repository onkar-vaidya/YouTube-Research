import asyncio
from playwright.async_api import async_playwright

async def debug_youtube_transcript():
    """Debug script to inspect YouTube transcript UI with visible browser"""
    
    # Test with a known video ID
    video_id = "DdtN2OCDlic"  # First ID from the list
    url = f"https://www.youtube.com/watch?v={video_id}"
    
    async with async_playwright() as p:
        # Launch browser in HEADFUL mode to see what's happening
        browser = await p.chromium.launch(headless=False, slow_mo=1000)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        
        page = await context.new_page()
        
        print(f"Navigating to {url}...")
        await page.goto(url, wait_until="networkidle")
        await asyncio.sleep(3)  # Let page fully load
        
        print("\n=== Looking for 'more' button in description ===")
        more_button = page.locator("tp-yt-paper-button#expand").first
        try:
            if await more_button.is_visible():
                print("Found 'more' button, clicking...")
                await more_button.click()
                await asyncio.sleep(2)
            else:
                print("'More' button not visible")
        except Exception as e:
            print(f"Error with more button: {e}")
        
        print("\n=== Looking for 'Show transcript' button ===")
        
        # Try different selectors
        selectors = [
            ("ytd-video-description-transcript-section-renderer button", "Section renderer button"),
            ("button[aria-label='Show transcript']", "Aria label button"),
            ("[class*='transcript'] button", "Class contains transcript"),
            ("text=Show transcript", "Text search"),
        ]
        
        for selector, desc in selectors:
            print(f"\nTrying: {desc} ({selector})")
            try:
                elements = await page.locator(selector).count()
                print(f"  Found {elements} element(s)")
                
                if elements > 0:
                    element = page.locator(selector).first
                    is_visible = await element.is_visible()
                    print(f"  First element visible: {is_visible}")
                    
                    if is_visible:
                        # Get the element's HTML for inspection
                        html = await element.evaluate("el => el.outerHTML")
                        print(f"  HTML: {html[:200]}...")
            except Exception as e:
                print(f"  Error: {e}")
        
        print("\n=== Checking for three-dot menu ===")
        try:
            menu_selectors = [
                "ytd-menu-renderer button[aria-label='More actions']",
                "button[aria-label*='More']",
                "#menu button",
            ]
            
            for selector in menu_selectors:
                count = await page.locator(selector).count()
                print(f"{selector}: {count} elements")
        except Exception as e:
            print(f"Error: {e}")
        
        print("\n\n=== PAUSED ===")
        print("Browser window is open. Please manually inspect the page.")
        print("Look for where the transcript button/section is located.")
        print("Press Enter in this terminal when ready to close...")
        
        # Keep browser open for manual inspection
        input()
        
        await browser.close()

if __name__ == "__main__":
    asyncio.run(debug_youtube_transcript())
