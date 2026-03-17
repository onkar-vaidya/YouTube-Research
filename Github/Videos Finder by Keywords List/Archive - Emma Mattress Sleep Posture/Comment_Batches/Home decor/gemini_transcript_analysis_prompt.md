# Gemini AI Studio Prompt for Transcript Strategy Analysis

## Prompt to Use:

```
You are a YouTube Content Strategist & Script Doctor.

I have the **Raw Transcripts** from the top-performing videos in the "Indian Home Decor" niche.
Your task is to Analyze the SPOKEN CONTENT to reverse-engineer their winning script formula.

**Data Structure:**
Each video has:
- `video_id`: YouTube video identifier
- `video_title`: The actual title of the video
- `transcript_lines`: Array of timestamped transcript lines (e.g., ["0:00 Intro text", "0:15 Next part"])

**IMPORTANT:** Some videos have minimal or no transcript data. When `transcript_lines` is empty or very short (less than 3 lines), use the `video_title` to infer the likely content structure and skip detailed analysis for that video.

**GOAL:**
Tell me HOW they structure their videos to retain attention. I want to know the exact patterns in their speech, hooks, and content flow.

**Micro-Analyze the Transcripts for:**
1.  **🪝 The Hook (First 60 Seconds):** What exact words/sentences do they start with? (e.g., "In this video I will show you...", "Stop doing this mistake...")
2.  **🏗️ Video Structure:** What is the common skeleton? (Intro -> Tour -> Price Reveal -> Outro? Or Problem -> Solution -> Demo?)
3.  **🗣️ Trust Markers:** What phrases do they use to build trust? (e.g., "I personally use this...", "Not sponsored")
4.  **💰 Sales Integration:** How do they introduce products/links naturally?
5.  **🔁 Recurring Keywords:** What specific Hindi/Hinglish words appear most often? (e.g., "Jugaad", "Budget", "Durable")

**Output Format (JSON):**

```json
{
  "hook_analysis": {
    "winning_patterns": ["Pattern 1", "Pattern 2"],
    "exact_hook_examples": [
      "Exact spoken first sentence...",
      "Exact spoken first sentence..."
    ]
  },
  "universal_structure_analysis": {
    "identified_pattern": "Describe the single dominant structure found (e.g., Hook -> Problem -> Solution -> Demo -> CTA)",
    "video_breakdowns": [
      {
        "video_id": "VIDEO_ID",
        "video_title": "Title of the video",
        "insufficient_data": false,
        "segments": [
          {
            "segment_name": "[AI-Defined Segment Name]",
            "timestamp_start": "0:00",
            "what_happens_exact": "Describe exactly what is shown/said here without generic fluff."
          },
          {
            "segment_name": "[AI-Defined Segment Name]",
            "timestamp_start": "...",
            "what_happens_exact": "..."
          }
        ]
      },
      {
        "video_id": "VIDEO_ID_2",
        "video_title": "Another video title",
        "insufficient_data": true,
        "inferred_structure": "Based on title, this appears to be a [budget makeover/home tour/etc]"
      }
    ]
  },
  "power_phrases": [
    {
      "phrase": "Exact spoken Hindi/Hinglish phrase",
      "context": "When/Why was it used?"
    }
  ],
  "product_pitch_technique": "Description of how they sell without sounding salesy."
}

**CRITICAL INSTRUCTION ON STRUCTURE:**
-   Do NOT use different segment names for different videos if they follow the same pattern.
-   First, scan the videos to find the **ONE Universal Structure** they all mostly follow.
-   Then, map every video to that **Same Structure** (e.g., if you decide Segment 1 is "The Hook", call it "The Hook" for every video).
-   Do not fumble the data by changing format mid-way. Keep it strictly consistent.

Analyze the attached Transcripts and generate this structural report.
```
