#!/usr/bin/env python3
"""
YouTube Cookie Saver
Opens 1 Chrome window. You log into YouTube, press ENTER, and it saves your session cookies 
to use in all instances of the parallel scraper.
"""

import time
import json
try:
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.chrome.options import Options
    from webdriver_manager.chrome import ChromeDriverManager
except ImportError:
    print("❌ Need selenium")
    exit(1)

def save_cookies(driver, filepath):
    cookies = driver.get_cookies()
    with open(filepath, 'w') as f:
        # Saving in Netscape format conceptually, or just simple json
        # Since our loader expects tab separated, let's just write the exact format our script reads
        for c in cookies:
            f.write(f".youtube.com\tTRUE\t/\tFALSE\t{int(time.time())+3600*24*30}\t{c['name']}\t{c['value']}\n")

opts = Options()
opts.add_argument("--start-maximized")
opts.add_argument("--disable-blink-features=AutomationControlled")
opts.add_experimental_option("excludeSwitches", ["enable-automation"])
opts.add_experimental_option('useAutomationExtension', False)
service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=opts)

print("="*60)
print("🔐 YOUTUBE LOGIN SAVER")
print("="*60)
driver.get("https://accounts.google.com/ServiceLogin?service=youtube")

# Wait for user
input("\n👉 Log into your Google/YouTube account in the Chrome window.\n   Once you are fully logged in and see the YouTube homepage, press ENTER here...")

driver.get("https://www.youtube.com")
time.sleep(3)

print("💾 Saving your live cookies...")
save_cookies(driver, "www.youtube.com_cookies.txt")
print("✅ Cookies saved to 'www.youtube.com_cookies.txt'!")
driver.quit()
print("You can now run the parallel scraper — it will use these cookies to stay logged in on all 3 browsers! 🚀")
