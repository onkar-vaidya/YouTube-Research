You are a YouTube Content Strategist analyzing the Indian Home Decor market.

I have a dataset of **129 top-performing videos** in the Home Decor niche.

**DATA CONTEXT:**
- **68 Videos** have FULL data (Deep Transcript Analysis + Comment Analysis).
- **61 Videos** have ONLY Comment Analysis (Video Structure is "N/A").
*Crucially: Even if a video has no transcript analysis, its COMMENTS are a goldmine of viewer pain points. Use them!*

**Data Structure:**
Each row contains:
- Video ID, Title, Views, Duration, Channel, Category
- **Video Structure:** How top creators structure their content (Available for 68 videos, "N/A" for others)
- **Comments Count:** Total engagement
- **One Phrase Review:** Audience verdict on the video
- **Repetitive Questions:** What viewers keep asking (Available for ALL 129 videos)
- **Pain Points:** Frustrations/problems mentioned (Available for ALL 129 videos)
- **Exact Quotes:** Direct viewer feedback
- **Other Insights:** Additional patterns

**YOUR MISSION:**
Find **ALL SIGNIFICANT CONTENT OPPORTUNITIES** by analyzing gaps between:
1. What audiences are ASKING for (questions, pain points in comments)
2. What successful videos are MAKING (video structure available in 68 videos)
3. What's MISSING (unmet needs found in the 61 comment-only videos)

---

## OUTPUT FORMAT:

**Structure the findings however you see best to communicate the Strategic Opportunities.**

At a minimum, for each opportunity include:
- **The Concept/Title**
- **Why it's a gap** (Evidence from comments)
- **Target Audience**
- **Recommended Approach**
- **Evidence** (Quotes, specific Video IDs)

*Prioritize opportunities backed by repetitive viewer questions across multiple videos.*

---

## ANALYSIS INSTRUCTIONS:

### Step 1: Cross-Reference Analysis
For each video:
- Check if **Repetitive Questions** match that video's **Video Structure**
- If viewers are asking questions that the video DOESN'T answer → GAP

### Step 2: Pattern Recognition
- Find **pain points** mentioned in 10+ videos but only addressed in 1-2 videos
- Find **questions** that appear across different channels/categories → universal need

### Step 3: Structure Mapping
- Identify the **Video Structure** of highest-viewed videos
- Check if this winning structure is being applied to all viewer needs or just a few

### Step 4: Prioritization
Rank opportunities by:
1. **Demand Signal:** How many times the need appears (questions count × videos mentioning it)
2. **Gap Size:** How few videos address it
3. **Trend Alignment:** If it relates to high-view categories
4. **Feasibility:** Can be done with existing winning structure

---

## CRITICAL RULES:

1. **Use EXACT QUOTES from the data** - Don't invent viewer questions
2. **Reference specific Video IDs** when citing evidence
3. **Be SPECIFIC** - "5 videos asked about monsoon storage" not "some videos mentioned storage"
4. **Find ANTI-PATTERNS** - If all videos do X but comments complain about X → opportunity to do Y
5. **Cross-Category Innovation** - If a structure works for bedrooms, suggest it for kitchens too

---

## EXAMPLE OUTPUT FOR REFERENCE:

```json
{
  "opportunity_rank": 1,
  "content_idea": "₹300 Monsoon-Proof Kitchen Organization for Renters",
  "why_its_a_gap": "12 videos mention 'monsoon mold problems' in comments but zero videos address waterproof organization for renters",
  "evidence": {
    "repetitive_questions": [
      "How to prevent kitchen utensils from rusting in monsoon? (Video ID: xyz, 8 times)",
      "Waterproof storage for small rental kitchen? (Video ID: abc, 5 times)"
    ],
    "pain_points": [
      "Exact quote: 'Everything in my kitchen gets wet during monsoon' (Video ID: def)"
    ],
    "market_size": "17 videos have monsoon-related frustrations, 250+ comments total",
    "competition_level": "ZERO videos specifically address this"
  },
  "recommended_structure": "Apply 'Middle Class Kitchen Makeover' structure (Context → Problem → Jugaad Solution → Reveal) to monsoon-specific challenge",
  "target_audience": "Renters in coastal cities (Mumbai, Chennai) from comments context",
  "monetization_potential": "High - combines 'Rental Friendly' + 'Budget' power phrases which drive 3x engagement based on transcript analysis"
}
```

---

Analyze the attached unified database and generate this strategic report.
```
