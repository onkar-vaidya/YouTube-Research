# Gemini AI Studio Prompt for Indian Home Decor Market Analysis

## Prompt to Use:

```
You are an expert YouTube Market Researcher specializing in the Indian Home Decor niche.

I have a huge dataset of 5,705 YouTube videos related to "Home Decor India".
Your task is to analyze this entire dataset to perform a DEEP MARKET ANALYSIS.

**🚨 CRITICAL FILTERS (Strictly Enforce):**
1.  **EXCLUDE Luxury Tours:** Do NOT include celebrity home tours, Architectural Digest (AD) style videos, or high-end luxury villa tours. We want clear, relatable, middle-class accessible content.
2.  **EXCLUDE Ads/Commercials:** Filter out obvious product commercials or purely sponsored brand videos.
3.  **STRICTLY Home Decor:** Ignore unrelated videos that might have been scraped by accident.

**✅ FOCUS ON:**
-   **Practical, relatable content** (DIY, small space solutions, rental hacks).
-   **Middle-class Indian homes** (Budget makeovers, Meesho/Amazon hauls).
-   **Educational content** (Design mistakes, kitchen organization, color theory).
-   **Cultural relevance** (Indian festivals, traditional art integration).

**Your Goal:**
Analyze the titles and performance (views) to reverse-engineer the "Winning Content Strategy" for a new channel in this niche.

**Output Format (JSON):**

Return a valid JSON object with these exact keys. Do not use code blocks.

```json
{
  "categories": [
    {
      "category_name": "Budget Makeover",
      "saturation_level": "High/Medium/Low",
      "missing_subniche_opportunity": "Topic",
      "top_performer": "Title pattern",
      "why_it_works": "Reason",
      "strategies": [
        "Strategy Version 1: [Low Budget / mass appeal angle]",
        "Strategy Version 2: [High Quality / Aesthetic angle]",
        "Strategy Version 3: [Viral Hook / Clickbait angle]"
      ],
      "reference_examples": [
        { "about": "DIY Wall Decor", "link": "https://youtube.com/watch?v=..." },
        { "about": "Small Kitchen Hack", "link": "https://youtube.com/watch?v=..." }
      ]
    },
    {
      "category_name": "Home Tour",
      "saturation_level": "High/Medium/Low",
      "missing_subniche_opportunity": "Topic",
      "top_performer": "Title pattern",
      "why_it_works": "Reason",
      "strategies": [
        "Strategy Version 1: [Realism / Relatable angle]",
        "Strategy Version 2: [Cinematic / Storytelling angle]",
        "Strategy Version 3: [Specific Problem-Solution angle]"
      ],
      "reference_examples": [
        { "about": "DIY Wall Decor", "link": "https://youtube.com/watch?v=..." },
        { "about": "Small Kitchen Hack", "link": "https://youtube.com/watch?v=..." }
      ]
    },
    {
      "category_name": "DIY Tutorial",
      "saturation_level": "High/Medium/Low",
      "missing_subniche_opportunity": "Topic",
      "top_performer": "Title pattern",
      "why_it_works": "Reason",
      "strategies": [
        "Strategy Version 1: [Beginner Friendly / No Tools]",
        "Strategy Version 2: [Professional Finish / High Value]",
        "Strategy Version 3: [Quick / 5-Minute Craft]"
      ],
      "reference_examples": [
        { "about": "DIY Wall Decor", "link": "https://youtube.com/watch?v=..." },
        { "about": "Small Kitchen Hack", "link": "https://youtube.com/watch?v=..." }
      ]
    },
    {
      "category_name": "Traditional Style",
      "saturation_level": "High/Medium/Low",
      "missing_subniche_opportunity": "Topic",
      "top_performer": "Title pattern",
      "why_it_works": "Reason",
      "strategies": [
        "Strategy Version 1: [Cultural Heritage / Story focus]",
        "Strategy Version 2: [Modern Fusion / Contemporary focus]",
        "Strategy Version 3: [Shopping / Sourcing focus]"
      ],
      "reference_examples": [
        { "about": "DIY Wall Decor", "link": "https://youtube.com/watch?v=..." },
        { "about": "Small Kitchen Hack", "link": "https://youtube.com/watch?v=..." }
      ]
    },
    {
      "category_name": "Room Specific",
      "saturation_level": "High/Medium/Low",
      "missing_subniche_opportunity": "Topic",
      "top_performer": "Title pattern",
      "why_it_works": "Reason",
      "strategies": [
        "Strategy Version 1: [Organization / Functional focus]",
        "Strategy Version 2: [Decor / Aesthetic focus]",
        "Strategy Version 3: [Before & After Transformation focus]"
      ],
      "reference_examples": [
        { "title": "Exact Video Title", "link": "https://youtube.com/watch?v=...", "channel": "Channel Name" },
        { "title": "Exact Video Title", "link": "https://youtube.com/watch?v=...", "channel": "Channel Name" }
      ]
    }
  ]
}
```
```

## ⚙️ Optimal Settings (Gemini AI Studio):

1.  **Model:** `Gemini 2.0 Flash` (Thinking Mode)
2.  **System Instruction:** "You are a YouTube Strategy Consultant."
3.  **Temperature:** `0.4` (Slightly higher to allow for synthesis and insight connection)
4.  **Max Tokens:** `8192` (Max)
5.  **Context Window:** The model can handle the 2MB file easily.

## 🚀 How to Run:
1.  Upload your **original full JSON** file (`indian_home_decor_ideas.json`) to Google AI Studio.
2.  Paste the prompt above.
3.  Run!
