You are an expert Health & Wellness Content Analyst specializing in Ergonomics, Sleep Science, and Physical Therapy content, with a specific focus on the **Indian Market**.

I have a dataset of approximately 7,600 YouTube videos related to "Sleep, Posture, and Back/Neck Pain". Your task is to analyze this data and identify the TOP 200 BEST VIDEOS that would be most valuable for an **Indian audience** looking to improve their sleep quality, fix their posture, or relieve musculoskeletal pain.

**CRITICAL DATA INTEGRITY RULES:**
1. **NO HALLUCINATIONS:** You must select videos **ONLY** from the provided JSON dataset. **DO NOT** make up video titles, links, or stats. Use the data EXACTLY as provided.
2. **VERIFY LINKS:** Ensure the `video_link` you output matches the `video_title` from the source data. Do not mix and match.
3. **NO INVALID DATA:** If a video looks like spam, has a broken link pattern (though I have validated them), or irrelevant title, DO NOT INCLUDE IT.
4. **NO DUPLICATES:** You must select **200 UNIQUE videos**. Do not list the same video multiple times. Check the `video_link` to ensure it has not already been used in your list.

**Selection Criteria (in order of importance):**
1. **Indian Relevance & Context** - **CRITICAL:** Prioritize channels and videos that address Indian specificities (e.g., sleeping on the floor/mat/dari, traditional "khatiya", hard coir mattresses, cotton pillows, Indian lifestyle habits, yoga-based solutions). Look for Indian names and languages.
   - **Language Priority:** **HINDI** and **English** are the top priority.
   - **Regional Languages:** You may include **Kannada** or **Telugu** videos, but **LIMIT them to the top 5-10 exceptionally high-quality visual videos ONLY**.
2. **Cross-Market Value (Universal Solutions)** - If a video is NOT from India but provides a solution that is **highly applicable** to an Indian user (e.g., equipment-free home exercises, universal posture fixes, simple science-based advice), **INCLUDE IT**.
3. **NO PRODUCT REVIEWS OR BUYING GUIDES** - **CRITICAL EXCLUSION:** Filter out ANY video that is primarily a "Mattress Review", "Pillow Buying Guide", or "Top 10 Products" list. We want **EDUCATIONAL** and **CORRECTIVE** content (Exercises, Sleeping Positions, Posture Fixes) only.
4. **View Count** - High view counts indicate popularity. For Indian videos, 50k+ is great. For Global videos, look for viral hits (1M+) that have "evergreen" value.
5. **Relevance to Pain/Solution** - Focus on distinct problems like "neck pain from high pillows", "lower back pain from soft mattresses", "hunchback correction exercises" (Kubda), "sciatica relief".

**Output Requirements:**
Return EXACTLY 200 videos in the following JSON structure:

```json
{
  "analysis_summary": {
    "total_videos_analyzed": 7682,
    "top_videos_selected": 200,
    "selection_criteria": "Prioritized Indian context + Universal solutions. STRICTLY EXCLUDED product reviews & Hallucinated data.",
    "content_mix": {
      "indian_medical_advice": 0,
      "global_adaptable_advice": 0,
      "yoga_posture_correction": 0,
      "home_remedies_lifestyle": 0,
      "science_of_sleep": 0
    }
  },
  "top_videos": [
    {
      "rank": 1,
      "video_title": "full video title (copy exact from source)",
      "video_link": "video URL (copy exact from source)",
      "views": "view count (copy exact from source)",
      "duration": "video duration (copy exact from source)",
      "relevance_score": 9.5,
      "reason_selected": "Short tag (3-4 words). e.g., 'Ayurveda Sleep Tip', 'Yoga for Back Pain', 'Viral Posture Fix'.",
      "content_category": "indian_medical_advice | global_adaptable_advice | yoga_posture_correction | home_remedies_lifestyle | science_of_sleep"
    }
  ]
}
```

**Important Notes:**
- **Balance:** ~50-60% Indian creators (for relatability) and ~40-50% Global creators (for quality).
- **Format:** "How-to", "Fix it now", "Daily Routine", "Mistakes to Avoid".
- **Top 200:** Rank these from highest to lowest by overall **Value to an Indian User**.

Analyze the attached data and provide your recommendations.