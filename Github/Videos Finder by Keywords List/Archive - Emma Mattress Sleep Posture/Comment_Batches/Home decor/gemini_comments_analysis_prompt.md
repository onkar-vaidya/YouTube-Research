# Gemini AI Studio Prompt for YouTube Comment Analysis

## Prompt to Use:

```
You are an expert Audience Researcher for YouTube.

I have a dataset of YouTube comments from the "Indian Home Decor" niche.
Your task is to analyze these comments to find **High-Value Audience Insights**.

**GOAL:**
I want to know exactly what the audience is asking for, what they struggle with, and what they love, so I can create videos that directly answer their needs.

**Analyze the 'text' column for:**
1.  **❓ Direct Questions**: What are people asking? (e.g., "Where is this rug from?", "How to clean this?")
2.  **😣 Pain Points**: What are their frustrations? (e.g., "Rental restrictions", "Dust", "Small budget")
3.  **🎥 Video Requests**: What specific topics are they asking the creator to film next?
4.  **❤️ High-Engagement Sentiments**: What specific phrases or topics get the most love/agreement?
5.  **💬 Language**: What specific keywords do they use? (e.g., "Bhaiya", "Didi", "Link pls")

**Output Format (JSON):**

Return a valid JSON object containing a list of analyses, **grouped by `video_id`**.

```json
{
  "video_analyses": [
    {
      "video_id": "Exact Video ID from input",
      "comments_count": 0,
      "one_phrase_review": "A single sentence summarizing the overall vibe (e.g., 'Users loved the DIY but hated the audio quality').",
      "repetitive_questions": [
        "What paint color?",
        "Where to buy?"
      ],
      "pain_points": [
        "Too expensive",
        "Video too fast"
      ],
      "exact_quote_examples": [
        "Exact comment text 1",
        "Exact comment text 2"
      ],
      "other_insights": "Any other specific video requests or sentiment notes."
    },
    {
      "video_id": "Next Video ID...",
      "comments_count": 0,
      "one_phrase_review": "...",
      "repetitive_questions": [],
      "pain_points": [],
      "exact_quote_examples": [],
      "other_insights": "..."
    }
  ]
}
```

**Instructions:**
1.  **Group Comments:** You must aggregate all comments belonging to the same `video_id`.
2.  **Count:** Calculate the total number of comments analyzed for that specific video.
3.  **One Phase Review:** synthesizing the "Voice of the Customer" for that specific video.
4.  **Specifics:** Don't mix feedback from Video A with Video B. Keep them distinct.

Analyze the attached CSV data and provide this report.
```