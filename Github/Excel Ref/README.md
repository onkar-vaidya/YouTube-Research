# 🎬 YouTube Video Analyzer

Extract and analyze the top 50 videos from multiple YouTube channels with smart filtering based on views, engagement, and performance metrics.

## 📋 Features

- **Smart Filtering**: Analyzes videos by views, likes, comments, and engagement scores
- **Performance Metrics**: Calculates views per day and days since upload
- **Top 50 Selection**: Gets the best performing videos from each channel
- **CSV Export**: Easy-to-analyze spreadsheet format
- **Batch Processing**: Handles multiple channels automatically

## 🚀 Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Get YouTube API Key

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select existing)
3. Enable **YouTube Data API v3**
4. Create credentials (API Key)
5. Copy your API key

### 3. Configure

Open `Config.txt` and paste your API key:
```
YOUR_API_KEY_HERE
```

### 4. Add Channels

Your channels are already in `Channels.txt`. You can add more if needed (one URL per line).

## ▶️ Usage

Run the script:
```bash
python youtube_video_analyzer.py
```

The script will:
1. ✅ Read all channels from `Channels.txt`
2. ✅ Fetch all videos from each channel
3. ✅ Calculate engagement and performance metrics
4. ✅ Select top 50 videos per channel
5. ✅ Export to `youtube_top_videos.csv`

## 📊 Output Format

The CSV includes these columns:

| Column | Description |
|--------|-------------|
| **Channel Name** | Channel title |
| **Video Title** | Video title |
| **Video ID** | YouTube video ID |
| **Views** | Total view count |
| **Likes** | Like count |
| **Comments** | Comment count |
| **Duration** | Video length (MM:SS) |
| **Upload Date** | When published |
| **Days Old** | Days since upload |
| **Views Per Day** | Average daily views |
| **Engagement Score** | Calculated: views + (likes × 10) + (comments × 5) |
| **URL** | Direct video link |
| **Thumbnail** | Thumbnail image URL |

## 🧮 Metrics Explained

- **Views Per Day**: Total views ÷ days since upload (shows momentum)
- **Engagement Score**: Weighted formula combining views, likes, and comments
- **Top 50**: Sorted by total views (most popular first)

## 🎯 Example Output

```
🚀 YouTube Video Analyzer
📋 Found 6 channels to process

============================================================
Processing: https://youtube.com/@caaakashkandoi
============================================================
📺 Channel: CA Aakash Kandoi
👥 Subscribers: 125000
🔍 Fetching videos...
  Found 245 videos
📊 Fetching details for 245 videos...
🧮 Calculating metrics...
✅ Processed 245 videos, keeping top 50
🏆 Top video: 'Income Tax for Beginners' (1,250,000 views)

...

============================================================
✅ Data exported to: youtube_top_videos.csv
📊 Total videos in CSV: 300
📺 Channels processed: 6
============================================================
```

## 🔧 Troubleshooting

**API Key Error:**
- Ensure YouTube Data API v3 is enabled
- Check API key is correctly pasted in `Config.txt`
- Verify there are no extra spaces or quotes

**No videos found:**
- Check channel URL is correct
- Some channels may be private or have no public videos

**Rate Limiting:**
- YouTube API has quota limits (10,000 units/day)
- Each channel uses ~100-500 units depending on video count
- If you hit limits, wait 24 hours or request quota increase

## 📝 Notes

- The script respects YouTube's API rate limits
- Videos are sorted by view count for top 50 selection
- All metrics are calculated at the time of running the script
- Re-run anytime to get updated statistics

## 🎉 Happy Analyzing!
