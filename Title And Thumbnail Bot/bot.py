#!/usr/bin/env python3
"""
Single-file Discord bot:
- listens for '!title <keyword>'
- expands keywords using YouTube suggest endpoint
- ranks keywords
- calls Gemini (via google-genai) to generate title, description, tags
- posts result back to the same channel

Requirements:
  pip install discord.py requests google-genai
Set environment variables:
  export DISCORD_BOT_TOKEN="your_discord_bot_token"
  export GEMINI_API_KEY="your_gemini_api_key"
You can optionally set MODEL env var (default 'gemini-1.5-pro').
"""

import os
import certifi
os.environ["SSL_CERT_FILE"] = certifi.where()
import asyncio
import requests
from collections import Counter
import logging
import json
import textwrap
import time
import io
from dotenv import load_dotenv

load_dotenv(override=True)

import discord

# Gemini client
try:
    # Official modern client per Google docs
    from google import genai
except Exception as e:
    raise RuntimeError("google-genai package required. pip install google-genai") from e

# ------- Configuration -------
DISCORD_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
if not DISCORD_TOKEN:
    raise SystemExit("Set DISCORD_BOT_TOKEN environment variable")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise SystemExit("Set GEMINI_API_KEY environment variable (from Google AI Studio)")

MODEL = os.getenv("MODEL", "gemini-2.0-flash")  # change if you want another Gemini model
print(f"DEBUG: MODEL set to: {MODEL}")
SUGGEST_URL = "https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&gl=IN&hl=en-IN&q={}"
MAX_EXPAND = int(os.getenv("MAX_EXPAND", "10"))  # how many top suggestions to expand
TOP_K = int(os.getenv("TOP_K", "10"))  # how many top keywords to keep

# Configure Gemini client
client = genai.Client(api_key=GEMINI_API_KEY)

# Discord intents
intents = discord.Intents.default()
intents.message_content = True

bot = discord.Client(intents=intents)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("yt-title-bot")


# ------- Helper: YouTube Suggest scraping -------
def get_suggestions(keyword: str):
    """Return list of suggestions from suggestqueries endpoint."""
    try:
        url = SUGGEST_URL.format(requests.utils.requote_uri(keyword))
        resp = requests.get(url, timeout=8)
        resp.raise_for_status()
        data = resp.json()
        # format: [query, [suggestions...], ...]
        return data[1] if len(data) > 1 else []
    except Exception as e:
        logger.warning("suggest fetch failed for %s: %s", keyword, e)
        return []


def analyze_title_intent(title: str):
    """
    Analyze the input title to infer topic, keywords, and intent using the user's specific prompt.
    Returns a dictionary with keys: topic, primary_keyword, lsi_keywords, content_structure, intent, context_summary.
    """
    system_prompt = (
        "You are an expert YouTube Strategist. "
        "Your task is to analyze an 'old' YouTube title to guide a new content creation process. "
        "Return ONLY a valid JSON object."
    )
    
    user_prompt = f"""
    Old YouTube Title: "{title}"

    Your task is to:
    1. Infer the most likely topic of the video
    2. Identify the primary keyword
    3. List 5–15 semantic/LSI keywords
    4. Predict the full content structure of the video (what sections it likely contains)
    5. Classify the intent (Educational, Entertainment, Transactional)
    6. Write a clean, short context summary that will help a Python script decide which keywords to scrape from YouTube.

    DO NOT generate a new title or description here.
    Only return the context and keyword predictions.

    Output Format (JSON ONLY):
    {{
      "topic": "...",
      "primary_keyword": "...",
      "lsi_keywords": ["keyword1", "keyword2", ...],
      "content_structure": ["Section 1", "Section 2", ...],
      "intent": "...",
      "context_summary": "..."
    }}
    """

    try:
        response = client.models.generate_content(model=MODEL, contents=[system_prompt, user_prompt])
        text = response.text if hasattr(response, "text") else str(response)
        
        # Clean up JSON
        start = text.find("{")
        end = text.rfind("}") + 1
        if start != -1 and end != -1:
            return json.loads(text[start:end])
        
        # Fallback if JSON parsing fails but some text exists
        logger.warning("Could not parse JSON from analyze_title_intent, returning fallback.")
        return {
            "topic": title,
            "primary_keyword": title,
            "lsi_keywords": [title],
            "content_structure": [],
            "intent": "Unknown",
            "context_summary": "Analysis failed, using raw title."
        }
    except Exception as e:
        logger.error(f"Title analysis failed: {e}")
        return {
            "topic": title,
            "primary_keyword": title,
            "lsi_keywords": [title],
            "content_structure": [],
            "intent": "Unknown",
            "context_summary": "Analysis failed."
        }


def deep_expand(seeds: list, target_count=100):
    """Recursively expand keywords until target count is reached."""
    collected = set(s.lower().strip() for s in seeds)
    queue = list(collected)
    
    # Keep track of what we've already searched to avoid loops
    searched = set()

    while len(collected) < target_count and queue:
        current_seed = queue.pop(0)
        if current_seed in searched:
            continue
        
        searched.add(current_seed)
        suggestions = get_suggestions(current_seed)
        
        for s in suggestions:
            s_clean = s.lower().strip()
            # Filter: must be at least 3 chars
            if len(s_clean) < 3:
                continue
            
            if s_clean not in collected:
                collected.add(s_clean)
                queue.append(s_clean) # Add new suggestions to queue for deeper search
                if len(collected) >= target_count:
                    break
        
        # slight delay to be nice to the API
        time.sleep(0.1)
    
    return list(collected)


# ------- Helper: calling Gemini to generate structured output -------
def generate_final_metadata(primary_keyword: str, lsi_keywords: list, scraped_keywords: list, context_summary: str):
    """
    Generate final YouTube metadata using the user's second prompt.
    """
    system_prompt = "You are an expert YouTube Strategist. Return ONLY a valid JSON object."
    
    user_prompt = f"""
    I will give you the following inputs:

    Primary keyword: {primary_keyword}

    LSI keywords: {', '.join(lsi_keywords)}

    Scraped YouTube/Google keyword suggestions: {', '.join(scraped_keywords)}

    Original context summary: {context_summary}

    Using all inputs, generate final optimized YouTube metadata by following these steps:

    1. Create 3 Highly-Optimized Titles
    SEO-focused title (front-load keyword, under 60 chars)
    CTR/viral title (curiosity gap, emotional trigger, still accurate)
    Balanced title (CTR + SEO combined)

    2. Write a Fully Optimized Description
    Must include:
    2-line SEO hook with primary keyword
    200–250 word mini-blog body using semantic keywords
    Timestamps (you must generate them based on topic)
    Strong CTA

    3. Generate Tags & Hashtags
    15–20 tags (mix of broad, niche, long-tail, misspellings)
    Exactly 3–5 hashtags

    4. Thumbnail Direction
    Create a visual concept that matches the strongest title.

    Output Format (JSON ONLY):
    {{
      "titles": [
        {{"type": "SEO", "text": "..."}},
        {{"type": "Viral", "text": "..."}},
        {{"type": "Balanced", "text": "..."}}
      ],
      "description": "...",
      "tags": ["tag1", "tag2", ...],
      "hashtags": ["#tag1", "#tag2", ...],
      "thumbnail_direction": "..."
    }}
    """

    try:
        response = client.models.generate_content(model=MODEL, contents=[system_prompt, user_prompt])
        text = response.text if hasattr(response, "text") else str(response)
        
        start = text.find("{")
        end = text.rfind("}") + 1
        if start != -1 and end != -1:
            return json.loads(text[start:end])
        
        logger.warning("JSON parsing failed for final metadata.")
        return {}
    except Exception as e:
        logger.exception("Gemini API error in generate_final_metadata: %s", e)
        return {}


# ------- Bot events -------
@bot.event
async def on_ready():
    logger.info("Bot logged in as %s", bot.user)


@bot.event
async def on_message(message: discord.Message):
    # ignore bots and DMs
    logger.info(f"Message received from {message.author}: {message.content} in {message.channel}")
    if message.author.bot:
        logger.info("Ignoring bot message")
        return
    if message.channel.type == discord.ChannelType.private:
        return

    content = message.content.strip()
    if not content.lower().startswith("!title"):
        return

    # parse
    keyword = content[len("!title"):].strip()
    if not keyword:
        await message.channel.send("❌ Please provide a keyword. Example: `!title flute tutorial`")
        return

    # Acknowledge
    status = await message.channel.send(f"🔎 Generating title & description for **{keyword}** — this may take a few seconds...")

    try:
        # 1) AI Title Analysis
        await message.channel.send(f"🧠 Analyzing title intent and context...")
        analysis = analyze_title_intent(keyword)
        
        primary_kw = analysis.get("primary_keyword", keyword)
        lsi_kws = analysis.get("lsi_keywords", [])
        seeds = [primary_kw] + lsi_kws
        
        # Log the analysis for debugging
        logger.info(f"Analysis Result: {json.dumps(analysis, indent=2)}")
        
        # Notify user of the inferred context
        summary = analysis.get("context_summary", "No summary available.")
        await message.channel.send(f"**Context:** {summary}\n**Primary Keyword:** {primary_kw}")

        # 2) Deep Research Loop
        await message.channel.send(f"🕵️‍♀️ Deep research on: {', '.join(seeds)}...")
        all_keywords = deep_expand(seeds, target_count=300)
        logger.info(f"Found {len(all_keywords)} keywords")

        # 3) Generate Final Metadata
        await message.channel.send(f"✍️ Generating final optimized metadata...")
        
        # Use top 50 scraped keywords
        scraped_selection = all_keywords[:50]
        
        metadata = generate_final_metadata(
            primary_keyword=primary_kw,
            lsi_keywords=lsi_kws,
            scraped_keywords=scraped_selection,
            context_summary=summary
        )

        # Build message
        titles_text = "\n".join([f"**{t.get('type', 'Title')}:** {t.get('text', '')}" for t in metadata.get("titles", [])])
        desc = metadata.get("description", "N/A")
        tags = ", ".join(metadata.get("tags", []))
        hashtags = ", ".join(metadata.get("hashtags", []))
        thumb = metadata.get("thumbnail_direction", "N/A")

        msg = f"""
# 🎬 FINAL YOUTUBE METADATA

## 🏆 TITLES
{titles_text}

## 📝 DESCRIPTION
{desc}

## 🏷️ TAGS
{tags}

## #️⃣ HASHTAGS
{hashtags}

## 🖼️ THUMBNAIL DIRECTION
{thumb}
"""

        # Send as chat message, splitting if necessary
        if len(msg) <= 1900:
            await message.channel.send(msg)
        else:
            # Split into chunks
            chunks = [msg[i:i+1900] for i in range(0, len(msg), 1900)]
            for chunk in chunks:
                await message.channel.send(chunk)
    except Exception as e:
        logger.exception("Processing error")
        await message.channel.send(f"❌ Error generating title: {e}")

    # remove the processing status
    try:
        await status.delete()
    except Exception:
        pass


if __name__ == "__main__":
    bot.run(DISCORD_TOKEN)

