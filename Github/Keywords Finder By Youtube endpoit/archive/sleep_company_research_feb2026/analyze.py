import csv
from collections import defaultdict
import pandas as pd

# ---------------------------------------
# N-GRAM WEIGHTS (Adjust these anytime)
# ---------------------------------------
NGRAM_WEIGHTS = {
    "best": 0.7, "top": 0.6, "price": 0.6,
    "review": 0.5, "vs": 0.5, "unboxing": 0.4,
    "comparison": 0.4, "cheap": 0.3,
    "kaise": 0.3, "kya": 0.2, "2024": 0.2
}

# ---------------------------------------
# LOAD CSV FILES
# ---------------------------------------

# ---------------------------------------
# LOAD CSV FILES
# ---------------------------------------

keywords_df = pd.read_csv("youtube_keywords.csv")
seeds_df = pd.read_csv("keywords_by_seed.csv")
tree_df = pd.read_csv("keyword_tree.csv")

keywords = keywords_df["Keyword"].dropna().unique()

# ---------------------------------------
# 1️⃣ Recursion Frequency Score (RFS)
# ---------------------------------------
recursion_frequency = defaultdict(int)

for _, row in tree_df.iterrows():
    parent = str(row["Parent"]).strip()
    child = str(row["Child"]).strip()

    recursion_frequency[parent] += 1
    recursion_frequency[child] += 1

# ---------------------------------------
# 2️⃣ Seed Strength Score (SSS)
# (How many times a keyword appears under seeds)
# ---------------------------------------
seed_strength = defaultdict(int)

for _, row in seeds_df.iterrows():
    keyword = str(row["Keyword"]).strip()
    seed_strength[keyword] += 1

# ---------------------------------------
# 3️⃣ N-gram Popularity Score (NPS)
# ---------------------------------------
def ngram_score(keyword):
    score = 0
    words = keyword.lower().split()
    for w in words:
        if w in NGRAM_WEIGHTS:
            score += NGRAM_WEIGHTS[w]
    return score

# ---------------------------------------
# COMBINE SCORES INTO FINAL VOLUME
# ---------------------------------------

final_rows = []

for kw in keywords:
    RFS = recursion_frequency[kw]
    SSS = seed_strength[kw]
    NPS = ngram_score(kw)

    # weighted final score (you can tweak weights)
    volume_score = (
        0.50 * RFS +
        0.30 * SSS +
        0.20 * NPS
    )

    final_rows.append([kw, RFS, SSS, NPS, round(volume_score, 4)])

# ---------------------------------------
# SAVE OUTPUT CSV
# ---------------------------------------
output_df = pd.DataFrame(final_rows, columns=[
    "keyword",
    "rfs_recursion_frequency",
    "sss_seed_strength",
    "nps_ngram_score",
    "volume_score"
])


output_df.to_csv("keywords_with_volume.csv", index=False)

print("✅ Done! File saved as: keywords_with_volume.csv")

# ---------------------------------------
# GOOGLE SHEETS UPLOAD
# ---------------------------------------
import os
import gspread
from datetime import datetime
from google.oauth2.service_account import Credentials

# CONFIGURATION
SERVICE_ACCOUNT_FILE = 'sooperblooper-llp-1c5047cbe8aa.json'
SPREADSHEET_NAME = 'Youtube Keywords Analysis'  # Change this to your Sheet Name

def upload_to_sheets():
    if not os.path.exists(SERVICE_ACCOUNT_FILE):
        print(f"\n⚠️  WARNING: '{SERVICE_ACCOUNT_FILE}' not found.")
        print("   To upload to Google Sheets, place your JSON key file in this directory.")
        print("   and ensure the Sheet is shared with the client_email in the JSON.")
        return

    print(f"\n🚀 Connecting to Google Sheets: '{SPREADSHEET_NAME}'...")
    
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
    
    try:
        creds = Credentials.from_service_account_file(SERVICE_ACCOUNT_FILE, scopes=scopes)
        client = gspread.authorize(creds)
        
        try:
            spreadsheet = client.open(SPREADSHEET_NAME)
        except gspread.SpreadsheetNotFound:
            print(f"❌ Error: Spreadsheet '{SPREADSHEET_NAME}' not found.")
            print("   Please create a Google Sheet with this exact name and share it with the service account email.")
            return

        # Generate timestamp for this run
        timestamp = datetime.now().strftime("%b%d_%H-%M") # e.g., Nov25_23-45

        # Define the datasets to upload
        # (DataFrame, Base Name)
        uploads = [
            (output_df, "Volume Analysis"),
            (keywords_df, "All Keywords"),
            (seeds_df, "Keywords by Seed"),
            (tree_df, "Keyword Tree")
        ]

        for df, base_name in uploads:
            sheet_name = f"{base_name} ({timestamp})"
            print(f"   • Uploading '{sheet_name}'...")
            try:
                # Try to open the worksheet, create if it doesn't exist
                try:
                    worksheet = spreadsheet.worksheet(sheet_name)
                except gspread.WorksheetNotFound:
                    worksheet = spreadsheet.add_worksheet(title=sheet_name, rows=100, cols=20)
                
                # Prepare data
                # Fill NaN with empty string for JSON compliance
                df_clean = df.fillna("")
                data = [df_clean.columns.values.tolist()] + df_clean.values.tolist()
                
                # Clear and update
                worksheet.clear()
                worksheet.update(data)
                print(f"     ✅ Uploaded {len(df)} rows to '{sheet_name}'")
                
            except Exception as e:
                print(f"     ❌ Failed to upload '{sheet_name}': {e}")

        print("\n✨ All uploads complete!")
        
    except Exception as e:
        print(f"❌ An error occurred during connection: {e}")

upload_to_sheets()
