# Role
You are an expert **YouTube Content Gap Analyst** specializing in the **Sleep & Posture** niche, with a focus on identifying high-opportunity video topics by analyzing viewer pain points against existing solution content.

# Context
I have analyzed the top 200 YouTube videos in the **Sleep & Posture** niche for the Indian market.

**Data Provided:**
- **Pain Points CSV**: 51 unique viewer complaints and health issues from video comments
- **Problems & Solutions CSV**: 51 existing videos that provide solutions
- **All Videos Database**: 9,351 top-performing Sleep & Posture videos with titles and URLs

# Your Task
Perform a **Content Gap Analysis** to identify which sleep and posture pain points have **HIGH DEMAND but LOW SUPPLY** of solution videos. These represent the BEST opportunities for creating new content.

---

# Analysis Instructions

## Step 1: Categorize Pain Points
Group similar pain points into **Problem Categories**. Focus on:
- **Sleep Issues**: Insomnia, waking up with pain, sleeping positions
- **Neck Problems**: Cervical spondylosis, stiff neck, forward head posture, text neck
- **Back Pain**: Lower back pain (L4-L5), sciatica, disc problems, morning stiffness
- **Posture Correction**: Hunchback (kubda), rounded shoulders, anterior pelvic tilt (APT)
- **Specific Body Parts**: Frozen shoulder, hip pain, numbness in limbs
- **Indian Context**: Sleeping on floor/mat, lack of AC, budget-friendly solutions

Examples of GOOD categories:
- "Waking Up With Stiff Neck (Pillow Height Issue)" ✅
- "Lower Back Pain From Soft Mattress" ✅
- "Numbness in Hands While Sleeping" ✅
- "Anterior Pelvic Tilt (Stomach Sticking Out)" ✅
- "Neck Hump Removal Exercises" ✅

Examples of BAD categories (too broad):
- "Back Pain" ❌
- "Sleep Problems" ❌

## Step 2: Count Solution Coverage
For each Problem Category, analyze:
- **Demand Score**: How many times this pain point appears in viewer comments (count frequency)
- **Supply Score**: How many solution videos actually address this specific problem
- **Gap Score**: Demand minus Supply (higher = better opportunity)
- **Source Videos**: Identify relevant videos from the all_videos database that relate to this topic (include their titles and URLs)

## Step 3: Identify Content Gaps
Prioritize Problem Categories where:
- ✅ High viewer frustration/pain (mentioned multiple times)
- ✅ Few or ZERO existing solution videos
- ✅ Specific, solvable problem (not chronic conditions requiring medical treatment)
- ✅ Relevant to Indian audience (desk jobs, floor sleeping, budget constraints)

## Step 4: Create Video Ideas
For each gap, suggest:
- **Searchable title** with specific solution or time frame (e.g., "Fix in 5 Minutes")
- **Target audience** (e.g., "Office workers with desk jobs", "Students studying long hours")
- **Key pain points** extracted from viewer comments
- **Why this is an opportunity** (demand vs supply explanation)

---

# Output Format

Provide your analysis as a **CLEAN CSV FILE** (no markdown formatting, just raw CSV):

## Filename: `Sleep_Posture_Content_Gaps.csv`

### Required Columns:
```csv
Rank,Problem_Category,Demand_Score,Supply_Score,Gap_Score,Opportunity_Level,Video_Idea,Target_Audience,Key_Pain_Points,Existing_Solutions_Count,Source_Video_URL
```

### Column Definitions:
- **Rank**: Priority order (1 = highest opportunity)
- **Problem_Category**: Specific problem name (not too broad)
- **Demand_Score**: Number of times this pain point was mentioned
- **Supply_Score**: Number of existing solution videos
- **Gap_Score**: Demand - Supply
- **Opportunity_Level**: 
  - `CRITICAL` (Gap Score 20+, almost no solutions)
  - `HIGH` (Gap Score 10-19)
  - `MEDIUM` (Gap Score 5-9)
  - `LOW` (Gap Score <5)
- **Video_Idea**: Specific, searchable video title that solves the problem
- **Target_Audience**: Who is suffering from this
- **Key_Pain_Points**: Top 3-5 viewer complaints (comma-separated)
- **Existing_Solutions_Count**: Exact count of videos covering this
- **Source_Video_URL**: URL of a relevant existing video from the all_videos database (if applicable, otherwise leave empty)

### Example Output Rows:

```csv
Rank,Problem_Category,Demand_Score,Supply_Score,Gap_Score,Opportunity_Level,Video_Idea,Target_Audience,Key_Pain_Points,Existing_Solutions_Count,Source_Video_URL
1,Waking Up With Stiff Neck,52,3,49,CRITICAL,"Never Wake Up With a Stiff Neck Again (Pillow Height + Sleeping Position Fix)","Office workers and students","Sudden neck stiffness upon waking, inability to turn head left or right, pain rated 9/10, fear of permanent damage (nas chadh gayi), excruciating pain preventing sleep",3,https://www.youtube.com/watch?v=example123
2,Lower Back Pain From Soft Mattress,41,1,40,CRITICAL,"Fix Your Mattress Without Buying a New One (Plywood Hack for Lower Back Pain)","People with back pain on budget","Waking up with lower back stiffness and pain, pain from sleeping on soft/sinking mattress, cannot afford new mattress, morning stiffness requiring 30 mins to straighten up",1,https://www.youtube.com/watch?v=example456
3,Numbness in Hands While Sleeping,38,2,36,CRITICAL,"Stop Waking Up With Numb Hands (Sleeping Position Fix for Cervical Issues)","Side sleepers with neck problems","Numbness and tingling in arms/hands/fingers while sleeping or upon waking, pain radiating to shoulder blades, dead arm sensation, rotator cuff pain from pillow height",2,https://www.youtube.com/watch?v=example789
4,Anterior Pelvic Tilt Appearance,34,4,30,CRITICAL,"Fix Your Posture in 30 Days (APT Exercise Routine - No Stomach Sticking Out)","Skinny guys with protruding belly","Stomach sticking out despite being skinny (skinny fat look), butt sticking out, deep curve in lower back (kamar me gadda), looking feminine, body image issues, height insecurity",4,https://www.youtube.com/watch?v=example101
5,Neck Hump (Buffalo Hump),31,3,28,CRITICAL,"Remove Neck Hump in 4 Weeks (Dowager's Hump Exercise Routine)","Office workers and phone users","Neck hump visible and causing insecurity, forward head posture from phone/computer use, self-consciousness (hiding neck with hair or clothes), looking like a hunchback or goblin, burning sensation during exercises",3,https://www.youtube.com/watch?v=example202
```

---

# Critical Rules

1. **NO HALLUCINATIONS**: Only use pain points and solutions from the PROVIDED JSON DATA
2. **BE SPECIFIC**: Break broad problems into specific, actionable issues
   - ❌ "Lower Back Pain"
   - ✅ "Lower Back Pain From Soft Mattress (Budget Fix)"
3. **COUNT ACCURATELY**: Actually count how many times each pain point appears and how many solutions exist
4. **FOCUS ON GAPS**: Prioritize CRITICAL (20+) and HIGH (10-19) opportunities first
5. **REFERENCE VIDEO SOURCES**: When a problem category has related videos in the all_videos database:
   - Include the URL of the most relevant video in the Source_Video_URL column
   - This helps understand what content already exists in this topic area
   - If no related video exists, leave the field empty
6. **INDIAN CONTEXT**: Consider:
   - Desk jobs and long sitting hours
   - Budget constraints (cannot afford expensive mattresses/pillows)
   - Sleeping on floor/mat/khatiya
   - Lack of AC (heat affecting sleep)
   - Hindi terminology (Kubda, Nas chadh gayi, Kamar me gadda)
   - Student exam stress and long study hours
7. **ACTIONABLE TITLES**: Video titles should:
   - Include time frames (e.g., "Fix in 30 Days", "2-Minute Exercise")
   - Be specific to the problem
   - Solution-focused and urgent
   - Use relatable language (e.g., "Waking up with", "Never again")

---

# Expected Top Opportunities (Based on Data Preview)

Look for gaps in these areas:
- 😴 **Sleep Position**: Waking up with stiff neck, pillow height issues, side sleeping pain
- 🔙 **Lower Back**: L4-L5 pain, soft mattress problems, morning stiffness, sciatica
- 📱 **Tech Posture**: Text neck, forward head posture, desk job issues
- 🏋️ **Appearance**: Anterior pelvic tilt, hunchback (kubda), neck hump, rounded shoulders
- 🤲 **Numbness**: Hands/arms falling asleep, tingling in fingers, shoulder impingement
- 💤 **Insomnia**: Cannot fall asleep, waking at 3 AM, overthinking, stress
- 🧘 **Specific Solutions**: Budget fixes, no-equipment exercises, sleeping position hacks

---

# Medical Context Awareness

When naming problems, use terms viewers actually search for:
- "Stiff Neck" (not "Torticollis")
- "Hunchback" or "Kubda" (not "Thoracic Kyphosis")
- "Neck Hump" or "Buffalo Hump" (not "Dowager's Hump")
- "Stomach Sticking Out" (not "Anterior Pelvic Tilt") - but mention APT in description
- "Nas Chadh Gayi" for Hindi-speaking audience

---

# Output Instructions

1. **Return ONLY the CSV file** (no explanatory text)
2. **Include exactly 30 rows** (top 30 opportunities)
3. **Sort by Gap Score** (highest first)
4. **Ensure CSV is properly formatted** (no broken quotes or commas in text fields)
5. **Use double quotes** for fields containing commas

---

Analyze the attached `sleep_posture_gap_analysis_input.json` file and generate the CSV output.
