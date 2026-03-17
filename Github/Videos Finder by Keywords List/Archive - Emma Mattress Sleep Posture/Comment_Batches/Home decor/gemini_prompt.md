# Gemini AI Studio Prompt for Video Analysis

## Prompt to Use:

```
You are an expert YouTube content analyst specializing in home decor and interior design content for the Indian market.

I have a dataset of 5,705 YouTube videos related to Indian home decor keywords. Your task is to analyze this data and identify the TOP 200 BEST VIDEOS that would be most valuable for someone interested in Indian home decor, interior design, and home improvement.

**Selection Criteria (in order of importance):**
1. **View Count** - Prioritize videos with HIGH view counts as this indicates proven popularity and value
2. **Relevance to "home decor india"** - Focus on videos about Indian home styling, traditional/modern Indian interiors, budget-friendly Indian home solutions
3. **Engagement Quality** - High view counts combined with good video length indicate quality content
4. **Content Type** - Prefer practical tutorials, home tours, DIY ideas, and makeover videos over pure product promotions
5. **Channel Authority** - Established channels with consistent quality content
6. **Diversity** - Include a mix of: home tours, DIY projects, budget makeovers, luxury designs, traditional Indian styles, modern aesthetics

**Output Requirements:**
Return EXACTLY 200 videos in the following JSON structure:

```json
{
  "analysis_summary": {
    "total_videos_analyzed": 5705,
    "top_videos_selected": 200,
    "selection_criteria": "Brief explanation of your selection methodology prioritizing view counts",
    "content_mix": {
      "home_tours": 0,
      "diy_tutorials": 0,
      "budget_makeovers": 0,
      "luxury_designs": 0,
      "traditional_style": 0,
      "room_specific": 0
    }
  },
  "top_videos": [
    {
      "rank": 1,
      "keyword": "original keyword from dataset",
      "video_title": "full video title",
      "channel_name": "channel name",
      "channel_url": "channel URL",
      "video_link": "video URL",
      "views": "view count as number",
      "duration": "video duration",
      "relevance_score": 9.5,
      "reason_selected": "1-2 sentence explanation of why this video is valuable",
      "content_category": "home_tour | diy_tutorial | budget_makeover | luxury_design | traditional_style | room_specific"
    }
  ]
}
```

**Important Notes:**
- relevance_score should be 1-10 (10 being most relevant)
- **Prioritize videos with the highest view counts** as the primary ranking factor
- Ensure diversity in channels (don't select too many from the same channel)
- Focus on evergreen content that provides lasting value
- Avoid pure product advertisements or sponsored content if possible
- Prioritize Indian context and sensibilities
- Rank the 200 videos from highest to lowest by overall quality score (views + relevance + content type)

Analyze the attached JSON data and provide your recommendations.
```

## How to Use This:

1. **Open Google AI Studio** (https://aistudio.google.com)
2. **Create a new prompt**
3. **Upload your JSON file** (`indian_home_decor_ideas.json`)
4. **Paste the prompt above**
5. **Set the output format to JSON**
6. **Run the analysis**

## Expected Output Structure:

The output will be a JSON file with:
- Summary of analysis methodology
- Content mix breakdown
- **Top 200 videos ranked by view count and quality**
- Each video with a relevance score and selection reason
- Categorization for easy filtering
- Videos sorted from highest to lowest by combined quality metrics

## Tips for Best Results:

- Use **Gemini 2.0 Flash** or **Gemini 1.5 Pro** for best analysis
- If output is truncated, ask it to continue from where it stopped
- Videos are primarily ranked by **view count** combined with relevance
- You can modify the selection criteria based on your specific needs
- Can ask for specific content types (e.g., "more DIY tutorials" or "budget-focused only")
- The 200 videos will give you a comprehensive collection of the best Indian home decor content

---

## ⚙️ Optimal Gemini AI Studio Settings

### Recommended Configuration:

#### 1. **Model Selection**
- **Best Choice**: `Gemini 2.0 Flash` (Thinking mode)
  - Faster processing
  - Good reasoning capabilities
  - Handles large JSON files well
- **Alternative**: `Gemini 1.5 Pro` (if Flash has issues)

#### 2. **Temperature**
```
Temperature: 0.3
```
- **Why**: Low temperature for more consistent, analytical output
- Lower = more deterministic and factual analysis
- Higher would add creativity but we want objective ranking

#### 3. **Max Output Tokens**
```
Max Output Tokens: 8192 (or maximum available)
```
- **Why**: 200 videos with detailed JSON = large output
- Each video entry ~150-200 tokens
- Total needed: ~40,000+ tokens for full output
- **Note**: If output gets truncated, you can ask Gemini to "continue from rank X"

#### 4. **Thinking/Reasoning Time**
```
Enable Thinking Mode: YES (if using Gemini 2.0 Flash)
Think Budget: Maximum available
```
- **Why**: Allows model to properly analyze 5,705 videos
- Better ranking and selection quality
- More thoughtful relevance scoring

#### 5. **Top-K**
```
Top-K: 40 (default)
```
- Not critical for this task, default is fine

#### 6. **Top-P**
```
Top-P: 0.95 (default)
```
- Default works well for analytical tasks

### Complete Settings Summary:

```yaml
Model: Gemini 2.0 Flash (Thinking)
Temperature: 0.3
Max Output Tokens: 8192
Thinking Mode: Enabled
Think Budget: Maximum
Top-K: 40
Top-P: 0.95
Safety Settings: Default
```

### Expected Behavior:

1. **Upload JSON** → File will be analyzed
2. **Gemini thinks** → You'll see thinking process (if enabled)
3. **Output starts** → Begins with `analysis_summary`
4. **Videos listed** → Ranks 1-200 in order
5. **If truncated** → Type: "Continue from where you stopped"

### Handling Large Output:

If the output is truncated (likely with 200 videos):

**Option 1: Split the request**
```
"Give me top 100 videos first"
Then: "Give me videos ranked 101-200"
```

**Option 2: Continue command**
```
"Continue from rank [last number shown]"
```

**Option 3: Simplify output**
```
"Reduce the reason_selected to 1 sentence each"
```

### Pro Tips:

✅ **Use JSON mode** in AI Studio for cleaner output
✅ **Copy output to a code editor** for easy validation
✅ **Test with small batch first** (ask for top 20 to verify format)
✅ **Save the conversation** - you can refine results iteratively
✅ **Use "thinking" model** - better analysis quality for ranking

### Troubleshooting:

**Problem**: Output truncated
- **Solution**: Ask to continue or reduce to 100 videos

**Problem**: JSON format errors
- **Solution**: Ask Gemini to "fix the JSON format and continue"

**Problem**: Low quality rankings
- **Solution**: Increase temperature to 0.5 for more nuanced analysis

**Problem**: Takes too long
- **Solution**: Reduce to 100 videos or use Gemini 2.0 Flash instead of Pro
