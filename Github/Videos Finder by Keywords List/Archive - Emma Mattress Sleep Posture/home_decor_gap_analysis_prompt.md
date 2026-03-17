# Role
You are an expert **YouTube Content Gap Analyst** specializing in the **Home Decor** niche, with a focus on identifying high-opportunity video topics by analyzing viewer pain points against existing solution content.

# Context
I have analyzed the top 200 YouTube videos in the **Home Decor** niche for the Indian market.

**Data Provided:**
- **Pain Points CSV**: 179 unique viewer complaints and frustrations from video comments
- **Problems & Solutions CSV**: 107 existing videos that solve specific home decor problems
- **All Videos Database**: 3,216 top-performing Home Decor videos with titles and URLs

# Your Task
Perform a **Content Gap Analysis** to identify which home decor pain points have **HIGH DEMAND but LOW SUPPLY** of solution videos. These represent the BEST opportunities for creating new content.

---

# Analysis Instructions

## Step 1: Categorize Pain Points
Group similar pain points into **Problem Categories**. Focus on:
- **Functional Issues**: Furniture blocking access, storage problems, space constraints
- **Maintenance Concerns**: Dust accumulation, cleaning difficulties, durability
- **Budget Constraints**: Affordable alternatives, DIY solutions, cost-effective hacks
- **Indian-Specific Problems**: Small rooms (10x10), humid weather issues, traditional vs modern conflicts
- **Safety/Hygiene**: Cockroaches in cardboard, fire hazards, tape damaging walls
- **Aesthetics**: Color matching, trend fatigue, minimalism vs maximalism

Examples of GOOD categories:
- "Bed Blocking Wardrobe Access" ✅
- "Cardboard Attracting Cockroaches" ✅
- "Tape Peeling Wall Paint" ✅
- "White Kitchen Stains (Indian Cooking)" ✅

Examples of BAD categories (too broad):
- "Storage Problems" ❌
- "Design Issues" ❌

## Step 2: Count Solution Coverage
For each Problem Category, analyze:
- **Demand Score**: How many times this pain point appears in viewer comments (count frequency)
- **Supply Score**: How many solution videos actually address this specific problem
- **Gap Score**: Demand minus Supply (higher = better opportunity)
- **Source Videos**: Identify relevant videos from the all_videos database that relate to this topic (include their titles and URLs)

## Step 3: Identify Content Gaps
Prioritize Problem Categories where:
- ✅ High viewer frustration (mentioned multiple times)
- ✅ Few or ZERO existing solution videos
- ✅ Specific, actionable problem (not too vague)
- ✅ Relevant to Indian homeowners (small spaces, budget, climate)

## Step 4: Create Video Ideas
For each gap, suggest:
- **Searchable title** that solves the specific problem
- **Target audience** (e.g., "Renters in Mumbai", "Small bedroom owners")
- **Key pain points** extracted from viewer comments
- **Why this is an opportunity** (demand vs supply explanation)

---

# Output Format

Provide your analysis as a **CLEAN CSV FILE** (no markdown formatting, just raw CSV):

## Filename: `Home_Decor_Content_Gaps.csv`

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
  - `CRITICAL` (Gap Score 30+, almost no solutions)
  - `HIGH` (Gap Score 20-29)
  - `MEDIUM` (Gap Score 10-19)
  - `LOW` (Gap Score <10)
- **Video_Idea**: Specific, searchable video title that solves the problem
- **Target_Audience**: Who needs this solution
- **Key_Pain_Points**: Top 3-5 viewer complaints (comma-separated)
- **Existing_Solutions_Count**: Exact count of videos covering this
- **Source_Video_URL**: URL of a relevant existing video from the all_videos database (if applicable, otherwise leave empty)

### Example Output Rows:

```csv
Rank,Problem_Category,Demand_Score,Supply_Score,Gap_Score,Opportunity_Level,Video_Idea,Target_Audience,Key_Pain_Points,Existing_Solutions_Count,Source_Video_URL
1,Bed Blocking Wardrobe Access,45,2,43,CRITICAL,"5 Bedroom Layouts When Your Bed Blocks the Wardrobe (10x10 Room Solutions)","Indian homeowners with small bedrooms","Cannot open wardrobe when bed is placed, furniture blocking access, small 10x10 room congestion, charpai vs almirah placement",2,https://www.youtube.com/watch?v=example123
2,Cardboard Cockroach Problem,38,0,38,CRITICAL,"DIY Storage Boxes That Won't Attract Cockroaches (Cardboard Alternatives for Indian Homes)","Indian households concerned about pests","Cardboard attracts cockroaches and silverfish, smell from old boxes, not durable in humid weather, termite risk",0,
3,Tape Damaging Wall Paint,31,1,30,CRITICAL,"How to Hang Decor Without Damaging Walls (Renter-Friendly Alternatives to Tape)","Renters and homeowners","Tape peeling off wall paint upon removal, landlord permission issues, damage to walls when removing wallpaper, adhesive residue",1,https://www.youtube.com/watch?v=example456
4,White Kitchen Maintenance,28,3,25,HIGH,"Keep Your White Kitchen Clean in Indian Cooking (Turmeric Stain Prevention)","Modern kitchen owners doing traditional cooking","Difficulty maintaining white countertops and cabinets, turmeric stains, oil splatter, modular kitchen maintenance in Indian homes",3,https://www.youtube.com/watch?v=example789
5,Dust on Open Shelves,27,5,22,HIGH,"Open Shelving Without the Dust Nightmare (Maintenance Hacks for Indian Homes)","Homeowners with open kitchen/display shelves","Dust accumulation on open storage, open shelves trap grease and dust, cleaning difficulties, impractical for Indian cooking",5,https://www.youtube.com/watch?v=example101
```

---

# Critical Rules

1. **NO HALLUCINATIONS**: Only use pain points and solutions from the PROVIDED JSON DATA
2. **BE SPECIFIC**: Break broad problems into specific, actionable issues
   - ❌ "Storage Issues"
   - ✅ "Cannot Reach Items in Deep Modular Kitchen Cabinets"
3. **COUNT ACCURATELY**: Actually count how many times each pain point appears and how many solutions exist
4. **FOCUS ON GAPS**: Prioritize CRITICAL (30+) and HIGH (20-29) opportunities first
5. **REFERENCE VIDEO SOURCES**: When a problem category has related videos in the all_videos database:
   - Include the URL of the most relevant video in the Source_Video_URL column
   - This helps understand what content already exists in this topic area
   - If no related video exists, leave the field empty
6. **INDIAN CONTEXT**: Consider:
   - Small room sizes (10x10, 10x12)
   - Budget constraints (middle class affordability)
   - Humid weather (coastal cities)
   - Traditional vs modern conflicts (Pooja room placement, etc.)
   - Pest control (cockroaches, termites, silverfish)
7. **ACTIONABLE TITLES**: Video titles should be:
   - Specific to the problem
   - Solution-focused
   - Searchable on YouTube
   - Include target room/space if relevant

---

# Expected Top Opportunities (Based on Data Preview)

Look for gaps in these areas:
- 🏠 **Furniture Placement**: Bed blocking wardrobe, small room layouts
- 🪳 **Pest Prevention**: Cardboard/storage attracting cockroaches
- 🎨 **Wall Damage**: Tape residue, wallpaper removal, adhesive damage
- 🧹 **Maintenance**: White surfaces, open shelves, dust control
- 💰 **Budget DIY**: Affordable alternatives to expensive products
- 📏 **Small Spaces**: 10x10 bedroom design, compact kitchen storage
- 🌡️ **Climate Issues**: Humid weather durability, heat insulation

---

# Output Instructions

1. **Return ONLY the CSV file** (no explanatory text)
2. **Include exactly 50 rows** (top 50 opportunities)
3. **Sort by Gap Score** (highest first)
4. **Ensure CSV is properly formatted** (no broken quotes or commas in text fields)
5. **Use double quotes** for fields containing commas

---

Analyze the attached `home_decor_gap_analysis_input.json` file and generate the CSV output.
