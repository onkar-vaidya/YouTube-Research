import os
import json
import time
import numpy as np
from faster_whisper import WhisperModel
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import logging

# --- Configuration ---
INPUT_DIR = "audio"
OUTPUT_DIR = "chapters"
MODEL_SIZE = "tiny" # Optimized for speed as requested
COMPUTE_TYPE = "int8"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
WINDOW_SIZE_SEC = 45  # Semantic window size
STEP_SIZE_SEC = 20    # Overlap step
SIMILARITY_THRESHOLD = 0.6  # Threshold to declare a topic shift
MIN_CHAPTER_DURATION = 120  # Minimum 2 minutes per chapter
SNAP_WINDOW_SEC = 5   # Look +/- 5 seconds for boundaries

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Ensure output dir
os.makedirs(OUTPUT_DIR, exist_ok=True)

def load_models():
    logger.info("Loading models...")
    
    # Auto-detect device for GPU support (GTX 1650)
    device = "cpu"
    compute_type = COMPUTE_TYPE
    
    try:
        import torch
        if torch.cuda.is_available():
            device = "cuda"
            compute_type = "float16" # GTX 1650 supports float16 well
            logger.info("🚀 CUDA Detected: Using GPU optimization (float16)")
    except ImportError:
        pass
        
    asr_model = WhisperModel(MODEL_SIZE, device=device, compute_type=compute_type, cpu_threads=8)
    semantic_model = SentenceTransformer(EMBEDDING_MODEL)
    return asr_model, semantic_model

def format_timestamp(seconds):
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"

def snap_boundary(target_time, words):
    """
    Phase 3: Snap to nearest sentence/word boundary within window.
    Improved Logic:
    1. Sentence length heuristic (since ASR punctuation is unreliable)
    2. Lower silence threshold (0.35s) for natural pauses
    3. Bias backward (snap to start of thought, not mid-thought)
    """
    candidates = []
    
    # Filter words within window
    window_words = [
        w for w in words 
        if target_time - SNAP_WINDOW_SEC <= w.start <= target_time + SNAP_WINDOW_SEC
    ]
    
    if not window_words:
        return target_time

    # 1. Look for sentence endings (punctuation OR heuristic)
    current_sentence_len = 0
    for w in window_words:
        current_sentence_len += 1
        
        # Punctuation check
        clean_word = w.word.strip()
        has_punct = clean_word and clean_word[-1] in ".!?"
        
        # Heuristic: If sentence is long (>15 words), bias towards break
        if has_punct or current_sentence_len >= 15:
            candidates.append((w.end, 0.9)) # High priority
            current_sentence_len = 0 # Reset count

    # 2. Look for silence gaps (lowered threshold)
    for i in range(len(window_words) - 1):
        w1 = window_words[i]
        w2 = window_words[i+1]
        gap = w2.start - w1.end
        if gap > 0.35: # 350ms silence (better for Hinglish/Fast speech)
            candidates.append((w1.end + (gap/2), 0.8))

    # 3. Default: just start of nearest word (lowest priority)
    nearest_word = min(window_words, key=lambda w: abs(w.start - target_time))
    candidates.append((nearest_word.start, 0.5))
    
    # Sort by priority desc, then distance asc, WITH BACKWARD BIAS
    candidates.sort(key=lambda x: (
        -x[1],                     # Priority (High is better)
        x[0] > target_time,        # Penalize snapping forward (True > False)
        abs(x[0] - target_time)    # Distance
    ))
    
    return candidates[0][0]

def process_video(video_id, file_path, asr_model, semantic_model):
    # --- PHASE 1: Fast ASR ---
    logger.info(f"[{video_id}] Phase 1: Fast ASR...")
    segments, _ = asr_model.transcribe(
        file_path, 
        vad_filter=True, 
        vad_parameters=dict(min_silence_duration_ms=500),
        word_timestamps=True,
        condition_on_previous_text=False,
        beam_size=1, # Greedy decoding for max speed
        best_of=1,   # Avoid re-sampling
        temperature=0.0 # Deterministic output
    )
    
    # Flatten to word list
    words = []
    full_text_segments = []
    
    for seg in segments:
        for w in seg.words:
            words.append(w)
        full_text_segments.append({
            "start": seg.start,
            "end": seg.end,
            "text": seg.text
        })
        
    if not words:
        return []

    # --- PHASE 2: Semantic Segmentation ---
    logger.info(f"[{video_id}] Phase 2: Semantic Segmentation...")
    duration = words[-1].end
    
    # Create sliding windows
    windows = []
    times = []
    
    current_time = 0
    while current_time < duration:
        # Collect text in window
        window_text = " ".join([
            w.word for w in words 
            if current_time <= w.start < current_time + WINDOW_SIZE_SEC
        ])
        
        if window_text.strip():
            windows.append(window_text)
            times.append(current_time)
            
        current_time += STEP_SIZE_SEC
        
    if not windows:
        return []

    # Generate Embeddings
    embeddings = semantic_model.encode(windows)
    
    # Calculate Similarity between adjacent windows
    boundaries = [0.0] # Always start at 0
    last_boundary_time = 0
    
    for i in range(len(embeddings) - 1):
        sim = cosine_similarity([embeddings[i]], [embeddings[i+1]])[0][0]
        current_window_time = times[i]
        
        # Check if topic shift (low similarity) AND min duration passed
        if sim < SIMILARITY_THRESHOLD:
            # Found potential boundary at end of current step
            candidate_time = current_window_time + STEP_SIZE_SEC
            
            # --- PHASE 3: Boundary Snapping (Optimized) ---
            snapped_time = snap_boundary(candidate_time, words)
            
            # CHECK DURATION *AFTER* SNAPPING
            if snapped_time - last_boundary_time >= MIN_CHAPTER_DURATION:
                boundaries.append(snapped_time)
                last_boundary_time = snapped_time

    # --- PHASE 4: Output Generation (Layer 1 Compliance) ---
    chapters = []
    for i, start_time in enumerate(boundaries):
        # Determine end time
        end_time = boundaries[i+1] if i < len(boundaries) - 1 else duration
        
        # Extract FULL text for this chapter window
        # (This is the "text" field, NOT a title)
        chapter_words = [w.word for w in words if start_time <= w.start < end_time]
        full_text = "".join(chapter_words).strip()
        
        # Exact Layer 1 Format
        chapters.append({
            "start": format_timestamp(start_time),
            "start_seconds": round(start_time, 2),
            "end_seconds": round(end_time, 2),
            "text": full_text
        })
        
    return chapters

def main():
    asr_model, semantic_model = load_models()
    
    files = [f for f in os.listdir(INPUT_DIR) if not f.startswith(".")]
    logger.info(f"Found {len(files)} files to process.")
    
    # Sort files by size (descending) to process longest first
    # This prevents the queue from being stuck on long files at the very end
    files.sort(key=lambda x: os.path.getsize(os.path.join(INPUT_DIR, x)), reverse=True)
    
    from concurrent.futures import ThreadPoolExecutor
    import threading

    # M4 can easily handle 2 concurrent processing threads with 'tiny' model
    # Since GIL might be an issue, 'faster-whisper' releases GIL during compute.
    MAX_WORKERS = 2 

    pass_lock = threading.Lock()
    success_count = 0
    start_global = time.time()

    def process_wrapper(filename):
        nonlocal success_count
        video_id = os.path.splitext(filename)[0]
        file_path = os.path.join(INPUT_DIR, filename)
        output_path = os.path.join(OUTPUT_DIR, f"{video_id}.json")
        
        # Quick check before grabbing lock/model
        if os.path.exists(output_path):
            with pass_lock:
                logger.info(f"[{video_id}] Skipping (Already exists)")
                success_count += 1
            return

        try:
            # Models are thread-safe in faster-whisper/sentence-transformers essentially
            # but we run them inside the function
            chapters = process_video(video_id, file_path, asr_model, semantic_model)
            
            output_data = {
                "video_id": video_id,
                "chapters": chapters
            }
            
            with open(output_path, "w", encoding="utf-8") as f_out:
                json.dump(output_data, f_out, indent=2)
                
            with pass_lock:
                logger.info(f"[{video_id}] DONE. Generated {len(chapters)} chapters.")
                success_count += 1
            
        except Exception as e:
            with pass_lock:
                logger.error(f"[{video_id}] FAILED: {e}")

    logger.info(f"Starting parallel processing with {MAX_WORKERS} workers...")
    
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        executor.map(process_wrapper, files)
            
    total_time = time.time() - start_global
    logger.info(f"Pipeline Complete. Processed {success_count}/{len(files)} in {total_time/60:.2f} minutes.")

if __name__ == "__main__":
    main()
