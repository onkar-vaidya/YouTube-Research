# 📊 Content Gap Analysis Workflow

## Overview
This workflow helps you identify **high-opportunity video topics** by analyzing viewer pain points against existing solution videos using Google AI Studio.

---

## 📁 Files Created

1. **`home_decor_gap_analysis_prompt.md`** - Home Decor-specific prompt for AI Studio
2. **`sleep_posture_gap_analysis_prompt.md`** - Sleep & Posture-specific prompt for AI Studio
3. **`prepare_gap_analysis_data.py`** - Script to prepare your data
4. **`home_decor_gap_analysis_input.json`** - Input data for Home Decor analysis
5. **`sleep_posture_gap_analysis_input.json`** - Input data for Sleep & Posture analysis

---

## 📈 Current Data Stats

### 🏠 Home Decor
- **Pain Points**: 179 unique viewer complaints
- **Solution Videos**: 107 videos addressing problems
- **All Videos Database**: 3,216 top-performing videos with titles and URLs
- **Gap Ratio**: 1 solution per 1.7 pain points (room for growth!)

### 😴 Sleep & Posture
- **Pain Points**: 51 unique viewer complaints
- **Solution Videos**: 51 videos addressing problems
- **All Videos Database**: 9,351 top-performing videos with titles and URLs
- **Gap Ratio**: 1:1 (well-balanced, but specific gaps exist)

---

## 🚀 Step-by-Step Workflow

### Step 1: Prepare Data (✅ DONE)
```bash
python3 prepare_gap_analysis_data.py
```
This has already been run and created the JSON files.

### Step 2: Run Analysis in Google AI Studio

#### For Home Decor:
1. Go to https://aistudio.google.com
2. Create a new prompt
3. Copy **entire content** from `home_decor_gap_analysis_prompt.md`
4. Paste it into the prompt field
5. Click "Upload file" and select `home_decor_gap_analysis_input.json`
6. Click "Run"
7. Wait for analysis (may take 2-3 minutes)
8. Copy the CSV output

#### For Sleep & Posture:
1. Create a new prompt in Google AI Studio
2. Copy **entire content** from `sleep_posture_gap_analysis_prompt.md`
3. Upload `sleep_posture_gap_analysis_input.json`
4. Run analysis
5. Copy the CSV output

### Step 3: Save Output
Save the CSV files to the `Analyze /` folder with these names:
- `Analyze /Home_Decor_Content_Gaps.csv`
- `Analyze /Sleep_Posture_Content_Gaps.csv`

---

## 📋 What the Analysis Will Give You

### Expected Output Columns:
1. **Rank** - Priority order (1 = best opportunity)
2. **Problem_Category** - Specific problem name
3. **Demand_Score** - How many times viewers complained about this
4. **Supply_Score** - How many videos solve this
5. **Gap_Score** - Demand - Supply (higher = better)
6. **Opportunity_Level** - CRITICAL/HIGH/MEDIUM/LOW
7. **Video_Idea** - Suggested video title
8. **Target_Audience** - Who needs this
9. **Key_Pain_Points** - Specific complaints from viewers
10. **Existing_Solutions_Count** - Verification of supply
11. **Source_Video_URL** - Relevant video from database (if applicable)

### Example Output Row:
```csv
Rank,Problem_Category,Demand_Score,Supply_Score,Gap_Score,Opportunity_Level,Video_Idea,Target_Audience,Key_Pain_Points,Existing_Solutions_Count,Source_Video_URL
1,Bed Blocking Wardrobe Access,45,2,43,CRITICAL,"5 Bedroom Layouts When Your Bed Blocks the Wardrobe","Small bedroom owners","Cannot open wardrobe, furniture blocking access, 10x10 room congestion",2,https://www.youtube.com/watch?v=example123
```

---

## 💡 How to Use the Results

### High Priority (CRITICAL Opportunities)
- Gap Score 30+
- Almost no existing solutions
- **Action**: Create these videos FIRST

### Medium Priority (HIGH Opportunities)
- Gap Score 20-29
- Few existing solutions
- **Action**: Create after CRITICAL videos

### Nice to Have (MEDIUM/LOW)
- Gap Score <20
- Some competition exists
- **Action**: Create only if you have unique angle

---

## 🎯 Expected Top Opportunities

### Home Decor (Predictions)
Based on the pain points, expect gaps in:
- ✅ Bed blocking wardrobe/furniture access
- ✅ Cardboard attracting cockroaches (storage alternatives)
- ✅ Tape damaging walls when removed
- ✅ Dust on open shelves/storage
- ✅ White kitchen maintenance in Indian cooking

### Sleep & Posture (Predictions)
Based on the pain points, expect gaps in:
- ✅ Waking up with stiff neck (pillow height solutions)
- ✅ Lower back pain from soft mattress (budget fixes)
- ✅ Numbness in hands while sleeping
- ✅ Anterior pelvic tilt appearance issues
- ✅ Neck hump removal exercises

---

## ⚠️ Important Notes

1. **Run each niche separately** - Don't try to analyze both at once
2. **Use Gemini 2.0 Flash** or higher model in AI Studio for best results
3. **Check for duplicates** - AI might group similar pain points
4. **Verify counts** - Make sure demand/supply numbers make sense
5. **Indian context** - The prompt prioritizes Indian-specific problems

---

## 🔄 Iterating on Results

If the output isn't good:
1. Check if AI is being too broad (e.g., "Storage Issues" instead of "Cardboard Cockroach Problem")
2. Ask AI to be more specific in problem categorization
3. Verify demand scores match pain point frequency
4. Ensure supply scores are accurate

---

## 📊 Next Steps After Analysis

1. **Review the CRITICAL opportunities** (Gap Score 30+)
2. **Research competitors** on YouTube for those topics
3. **Create video scripts** for top 5 opportunities
4. **Plan content calendar** based on gap analysis
5. **Re-run analysis** every 2-3 months to update

---

## 🤝 Need Help?

- Prompt not working? Check if JSON file uploaded correctly
- CSV output malformed? Ask AI to "output raw CSV only, no markdown"
- Demand scores seem off? Verify pain points CSV is clean

---

**Created**: 2026-02-01  
**Last Updated**: 2026-02-01
