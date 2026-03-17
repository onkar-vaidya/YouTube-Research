# Role
You are an expert **YouTube Content Gap Analyst** specializing in identifying high-opportunity video topics by analyzing viewer pain points against existing solution content.

# Context
I have analyzed the top 200 YouTube videos in two niches:
1. **Home Decor** 
2. **Sleep & Posture**

For each niche, I have:
- **Pain Points CSV**: All the problems, frustrations, and complaints mentioned by viewers in comments
- **Problems & Solutions CSV**: Existing videos that solve specific problems with their key solutions

# Your Task
Perform a **Content Gap Analysis** to identify which pain points have HIGH DEMAND but LOW SUPPLY of solution videos. These represent the BEST opportunities for creating new content.

---

# Analysis Instructions

## Step 1: Categorize Pain Points
Group similar pain points into **Problem Categories**. For example:
- Sleep & Posture: "Lower back pain", "Neck stiffness", "Forward head posture", "Insomnia", "Sciatica"
- Home Decor: "Small space storage", "Dust on open shelves", "Budget constraints", "Maintenance issues"

## Step 2: Count Solution Coverage
For each Problem Category, count:
- **Demand Score**: How many times this pain point appears in viewer comments (frequency)
- **Supply Score**: How many solution videos address this specific problem
- **Gap Score**: Demand minus Supply (higher = better opportunity)

## Step 3: Identify Content Gaps
Find Problem Categories where:
- High viewer frustration (mentioned frequently)
- Few or NO existing solution videos
- Specific, actionable problem (not too broad)

## Step 4: Prioritize Opportunities
Rank video opportunities by:
1. **Gap Score** (High demand, low supply)
2. **Specificity** (Narrow, solvable problem vs broad topic)
3. **Urgency** (Pain level expressed in comments)

---

# Output Format

Provide your analysis in **TWO SEPARATE CSV FILES** (one for each niche):

## Output 1: `Home_Decor_Content_Gaps.csv`

```csv
Rank,Problem_Category,Demand_Score,Supply_Score,Gap_Score,Opportunity_Level,Video_Idea,Target_Audience,Key_Pain_Points,Existing_Solutions_Count
1,Bed Blocking Wardrobe Access,45,2,43,HIGH,"How to Arrange Furniture When Your Bed Blocks the Wardrobe (5 Clever Layouts)","Indian homeowners with small 10x10 bedrooms","Cannot open wardrobe when bed is placed, furniture placement issues, small room congestion",2
2,Cardboard Cockroach Problem,38,0,38,CRITICAL,"DIY Storage That Won't Attract Cockroaches (Alternatives to Cardboard Boxes)","Indian households concerned about pests","Cardboard attracts cockroaches/silverfish, smell from old boxes, not durable in humid weather",0
```

## Output 2: `Sleep_Posture_Content_Gaps.csv`

```csv
Rank,Problem_Category,Demand_Score,Supply_Score,Gap_Score,Opportunity_Level,Video_Idea,Target_Audience,Key_Pain_Points,Existing_Solutions_Count
1,Waking Up With Stiff Neck,52,3,49,CRITICAL,"Never Wake Up With a Stiff Neck Again (Pillow Height + Sleeping Position Fix)","Office workers, students, anyone with desk jobs","Sudden neck stiffness upon waking, inability to turn head, pain rated 9/10, fear of permanent damage",3
2,Lower Back Pain From Soft Mattress,41,1,40,HIGH,"Fix Your Mattress Without Buying a New One (Plywood Hack for Lower Back Pain)","People with back pain who can't afford new mattress","Waking up with stiffness, pain from sinking into soft mattress, budget constraints",1
```

---

# Column Definitions

- **Rank**: Priority order (1 = highest opportunity)
- **Problem_Category**: Clear, specific problem name
- **Demand_Score**: Number of times this pain point was mentioned across all videos
- **Supply_Score**: Number of existing solution videos addressing this
- **Gap_Score**: Demand - Supply (the bigger, the better)
- **Opportunity_Level**: 
  - `CRITICAL` (Gap Score 30+, almost no solutions)
  - `HIGH` (Gap Score 20-29)
  - `MEDIUM` (Gap Score 10-19)
  - `LOW` (Gap Score <10)
- **Video_Idea**: Suggested video title that directly addresses the gap
- **Target_Audience**: Who is suffering from this problem
- **Key_Pain_Points**: Top 3-5 specific complaints from viewers (comma-separated)
- **Existing_Solutions_Count**: Exact count of videos already covering this

---

# Critical Rules

1. **NO HALLUCINATIONS**: Only use pain points and solutions from the PROVIDED DATA
2. **BE SPECIFIC**: "Lower back pain" is too broad. Break it into "Lower back pain from soft mattress", "Lower back pain when standing", "Lower back pain from anterior pelvic tilt"
3. **COUNT ACCURATELY**: Don't guess the supply count. Actually count how many solution videos address each problem
4. **FOCUS ON GAPS**: Prioritize problems with HIGH demand but LOW/ZERO supply
5. **ACTIONABLE TITLES**: Video ideas should be specific, searchable, and solution-focused
6. **INDIAN CONTEXT**: Prioritize problems that are specifically relevant to Indian audiences (budget constraints, small homes, humid weather, etc.)

---

# Expected Output

Return **TWO CLEAN CSV FILES** (no markdown formatting, just raw CSV):

1. `Home_Decor_Content_Gaps.csv` - Top 50 content opportunities
2. `Sleep_Posture_Content_Gaps.csv` - Top 50 content opportunities

Each ranked by Gap Score (highest opportunity first).

---

# Example of Good Analysis

**Good Problem Category**: "Bed Blocking Wardrobe Door" (Specific, mentioned 45 times, only 2 solutions)
**Bad Problem Category**: "Storage Issues" (Too broad, not actionable)

**Good Video Idea**: "How to Stop Tape from Peeling Your Wall Paint (3 Damage-Free Alternatives)"
**Bad Video Idea**: "Wall Damage Solutions" (Too vague)

---

Analyze the provided data and generate the two CSV files.
