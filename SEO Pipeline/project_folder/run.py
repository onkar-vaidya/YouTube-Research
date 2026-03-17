#!/usr/bin/env python3
"""
run_optimized.py
Batch SEO Generator:
- Secrets Management (dotenv)
- Robust Error Handling & Recovery
- Advanced JSON Parsing
- Thread-Safe Token Bucket with Timeout
- Progress Persistence (Pickle)
- Optimized Batching (Bin Packing)
- Health Monitoring & Metrics
- Graceful Shutdown
- Unit Tests Foundation
- Bulletproof Enhancements: Validation, Recovery, Stats, Dry-Run
- Enterprise Features: Memory-Efficient, Adaptive Sizing, Smart Backoff, Reporting, Error Summaries
"""

import os
import json
import time
import math
import requests
import urllib.parse
import logging
import concurrent.futures
import threading
import random
import csv
import argparse
import pickle
import signal
import sys
import re
import hashlib
from tqdm import tqdm
from collections import deque
from datetime import datetime
from functools import lru_cache
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from dotenv import load_dotenv

# third-party Gemini client
import google.generativeai as genai

# Load env vars
load_dotenv()

# -------------------------
# CONFIG & SECRETS
# -------------------------
def load_api_keys():
    keys_str = os.environ.get("GEMINI_API_KEYS")
    if not keys_str:
        # Fallback for dev/testing if env not set, but warn loudly
        logging.warning("GEMINI_API_KEYS not set. Using placeholder keys (will fail).")
        return ["PLACEHOLDER_KEY_1", "PLACEHOLDER_KEY_2"]
    keys = [k.strip() for k in keys_str.split(",") if k.strip()]
    if not keys:
        raise ValueError("No valid API keys found in GEMINI_API_KEYS")
    return keys

API_KEYS = load_api_keys()

TRANSCRIPT_DIR = "transcripts"
LOG_FILE = "run.log"
PROGRESS_FILE = "progress.pkl"
METRICS_FILE = "metrics.json"
ERROR_SUMMARY_FILE = "error_summary.json"

# Limits
MAX_REQUESTS_PER_KEY_PER_DAY = 1500   # RPD (Free Tier limit for Flash)
MAX_REQUESTS_PER_KEY_PER_MINUTE = 5   # RPM
MAX_TOKENS_PER_MINUTE = 250000        # TPM
MAX_PROMPT_TOKENS = 50000             # Safe limit with truncated inputs
MAX_TRANSCRIPT_CHARS = 15000          # Cap input to ~15k chars (approx 4k tokens)

# Retry config
MAX_RETRIES = 3
RETRY_BACKOFF = 2  # seconds multiplier

# Output files
OUT_JSON = "seo_output.json"
OUT_CSV = "seo_output.csv"
FAILED_LOG = "failed_batches.log"
RAW_FAILURES_DIR = "raw_failures"

DEFAULT_EST_OUTPUT = int(os.environ.get("EST_OUTPUT_TOKENS", "1200"))

# YouTube autosuggest endpoint
YOUTUBE_SUGGEST_URL = "https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&gl=IN&hl=en-IN&q={}"

# Contact block
CONTACT_BLOCK = (
    "\n\n──────── CONTACT & SOCIAL LINKS ────────\n"
    "📌 Submit Enquiry Form: https://exceledu.co.in/enquiry\n"
    "📌 Instagram: https://www.instagram.com/excelraipur\n"
    "📌 Telegram: https://telegram.me/excelraipur\n"
    "📌 Facebook: https://www.fb.com/ExcelEduInstitute/\n"
    "📌 Website: http://exceledu.co.in/\n"
)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)

# Global Session for Autosuggest
session = requests.Session()
retry = Retry(total=3, backoff_factor=0.5, status_forcelist=(429, 500, 502, 503, 504))
adapter = HTTPAdapter(max_retries=retry)
session.mount("https://", adapter)
session.mount("http://", adapter)

# -------------------------
# Exceptions
# -------------------------
class RetryableError(Exception):
    """Errors that should trigger retry logic"""
    pass

class FatalError(Exception):
    """Errors that should not be retried"""
    pass

# -------------------------
# Health Monitor
# -------------------------
class HealthMonitor:
    """Monitor system health and API performance."""
    
    def __init__(self):
        self.start_time = time.time()
        self.total_requests = 0
        self.successful_requests = 0
        self.failed_requests = 0
        self.total_tokens = 0
        self.lock = threading.Lock()
    
    def record_success(self, tokens_used):
        with self.lock:
            self.total_requests += 1
            self.successful_requests += 1
            self.total_tokens += tokens_used
    
    def record_failure(self):
        with self.lock:
            self.total_requests += 1
            self.failed_requests += 1
    
    def get_stats(self):
        with self.lock:
            elapsed = time.time() - self.start_time
            return {
                "elapsed_seconds": elapsed,
                "total_requests": self.total_requests,
                "success_rate": self.successful_requests / max(1, self.total_requests),
                "requests_per_minute": (self.total_requests / elapsed) * 60 if elapsed > 0 else 0,
                "total_tokens": self.total_tokens,
                "tokens_per_minute": (self.total_tokens / elapsed) * 60 if elapsed > 0 else 0
            }
    
    def print_stats(self):
        stats = self.get_stats()
        print(f"\n{'='*50}")
        print(f"📊 Performance Statistics")
        print(f"{'='*50}")
        print(f"Runtime: {stats['elapsed_seconds']/60:.1f} minutes")
        print(f"Total Requests: {stats['total_requests']}")
        print(f"Success Rate: {stats['success_rate']*100:.1f}%")
        print(f"Requests/min: {stats['requests_per_minute']:.1f}")
        print(f"Tokens/min: {stats['tokens_per_minute']:,.0f}")
        print(f"{'='*50}\n")

monitor = HealthMonitor()

# -------------------------
# Progress Reporting
# -------------------------
class ProgressReporter:
    """Real-time progress reporting with ETA."""
    
    def __init__(self, total_batches):
        self.total_batches = total_batches
        self.completed = 0
        self.failed = 0
        self.start_time = time.time()
        self.lock = threading.Lock()
    
    def update(self, success=True):
        """Update progress counters."""
        with self.lock:
            if success:
                self.completed += 1
            else:
                self.failed += 1
    
    def get_report(self):
        """Generate progress report."""
        with self.lock:
            elapsed = time.time() - self.start_time
            total_processed = self.completed + self.failed
            
            if total_processed == 0:
                return "No batches processed yet"
            
            # Calculate ETA
            avg_time_per_batch = elapsed / total_processed
            remaining = self.total_batches - total_processed
            eta_seconds = remaining * avg_time_per_batch
            
            # Format
            progress_pct = (total_processed / self.total_batches) * 100
            success_rate = (self.completed / total_processed) * 100 if total_processed > 0 else 0
            
            return (
                f"Progress: {total_processed}/{self.total_batches} ({progress_pct:.1f}%) | "
                f"Success: {self.completed} | Failed: {self.failed} | "
                f"Success Rate: {success_rate:.1f}% | "
                f"ETA: {eta_seconds/60:.1f} min"
            )
    
    def print_report(self):
        """Print progress report."""
        print(f"\n{self.get_report()}\n")

# -------------------------
# Error Summary
# -------------------------
class ErrorSummary:
    """Collect and summarize all errors."""
    
    def __init__(self):
        self.errors = []
        self.lock = threading.Lock()
    
    def add_error(self, batch_id, error_type, error_msg):
        """Record an error."""
        with self.lock:
            self.errors.append({
                "batch_id": batch_id,
                "error_type": error_type,
                "error_msg": str(error_msg),
                "timestamp": datetime.now().isoformat()
            })
    
    def get_summary(self):
        """Generate error summary."""
        with self.lock:
            if not self.errors:
                return "No errors encountered! ✅"
            
            # Group by error type
            error_types = {}
            for err in self.errors:
                err_type = err["error_type"]
                error_types[err_type] = error_types.get(err_type, 0) + 1
            
            summary = f"\n{'='*60}\n"
            summary += f"❌ ERROR SUMMARY ({len(self.errors)} total errors)\n"
            summary += f"{'='*60}\n"
            
            for err_type, count in sorted(error_types.items(), key=lambda x: -x[1]):
                summary += f"  {err_type}: {count} occurrences\n"
            
            summary += f"\nMost recent errors:\n"
            for err in self.errors[-5:]:
                summary += f"  [{err['batch_id']}] {err['error_type']}: {err['error_msg'][:100]}...\n"
            
            summary += f"{'='*60}\n"
            return summary
    
    def save_to_file(self, filepath=ERROR_SUMMARY_FILE):
        """Save detailed error log."""
        with self.lock:
            try:
                with open(filepath, "w") as f:
                    json.dump({
                        "total_errors": len(self.errors),
                        "errors": self.errors
                    }, f, indent=2)
                logging.info(f"Error summary saved to {filepath}")
            except Exception as e:
                logging.error(f"Failed to save error summary: {e}")

error_summary = ErrorSummary()

# -------------------------
# Progress Tracker
# -------------------------
def get_file_hash(filepath):
    """Get SHA256 hash of file."""
    hasher = hashlib.sha256()
    with open(filepath, 'rb') as f:
        hasher.update(f.read())
    return hasher.hexdigest()

class ProgressTracker:
    """Track processing progress and enable resume capability."""
    
    def __init__(self, progress_file=PROGRESS_FILE):
        self.progress_file = progress_file
        self.completed_batches = set()
        self.failed_batches = {}
        self.file_hashes = {}  # vid -> hash
        self.lock = threading.Lock()
        self.load()
    
    def load(self):
        """Load progress from disk."""
        if os.path.exists(self.progress_file):
            try:
                with open(self.progress_file, "rb") as f:
                    data = pickle.load(f)
                    self.completed_batches = data.get("completed", set())
                    self.failed_batches = data.get("failed", {})
                    self.file_hashes = data.get("file_hashes", {})
                logging.info(f"Loaded progress: {len(self.completed_batches)} completed, {len(self.failed_batches)} failed")
            except Exception as e:
                logging.warning(f"Could not load progress file: {e}")
    
    def save(self):
        """Save progress to disk."""
        with self.lock:
            try:
                data = {
                    "completed": self.completed_batches,
                    "failed": self.failed_batches,
                    "file_hashes": self.file_hashes,
                    "timestamp": datetime.now().isoformat()
                }
                tmp_file = self.progress_file + ".tmp"
                with open(tmp_file, "wb") as f:
                    pickle.dump(data, f)
                os.replace(tmp_file, self.progress_file)
            except Exception as e:
                logging.error(f"Failed to save progress: {e}")
    
    def mark_completed(self, batch_id):
        """Mark a batch as completed."""
        with self.lock:
            self.completed_batches.add(batch_id)
            if batch_id in self.failed_batches:
                del self.failed_batches[batch_id]
        self.save()
    
    def mark_failed(self, batch_id, error):
        """Mark a batch as failed."""
        with self.lock:
            self.failed_batches[batch_id] = {
                "error": str(error),
                "timestamp": datetime.now().isoformat(),
                "attempts": self.failed_batches.get(batch_id, {}).get("attempts", 0) + 1
            }
        self.save()
    
    def is_completed(self, batch_id):
        """Check if batch is already completed."""
        with self.lock:
            return batch_id in self.completed_batches
    
    def should_retry(self, batch_id, max_attempts=3):
        """Check if failed batch should be retried."""
        with self.lock:
            if batch_id not in self.failed_batches:
                return True
            return self.failed_batches[batch_id].get("attempts", 0) < max_attempts

    def should_reprocess(self, vid, filepath):
        """Check if video should be reprocessed due to file change."""
        try:
            current_hash = get_file_hash(filepath)
            with self.lock:
                stored_hash = self.file_hashes.get(vid)
                if stored_hash and stored_hash != current_hash:
                    logging.info(f"Transcript changed for {vid}, will reprocess")
                    self.file_hashes[vid] = current_hash
                    return True
                self.file_hashes[vid] = current_hash
                return False
        except Exception as e:
            logging.warning(f"Could not check hash for {vid}: {e}")
            return False

# -------------------------
# Thread-Safe I/O Handler
# -------------------------
def atomic_write(path, data):
    """Writes JSON data atomically to prevent corruption."""
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp, path)
    except Exception as e:
        logging.error(f"Failed atomic write to {path}: {e}")
        if os.path.exists(tmp):
            os.remove(tmp)

class ResultWriter:
    def __init__(self, json_path, csv_path):
        self.json_path = json_path
        self.csv_path = csv_path
        self.lock = threading.Lock()
        
        # Initialize CSV if needed
        if not os.path.exists(self.csv_path):
            with open(self.csv_path, "w", newline="", encoding="utf8") as f:
                writer = csv.writer(f, quoting=csv.QUOTE_ALL)
                writer.writerow(["video_id", "title_option_1", "title_option_2", "title_option_3", "description", "tags", "chapters", "keywords", "queries"])

    def save_batch(self, results):
        with self.lock:
            # Update JSON
            data = {}
            if os.path.exists(self.json_path):
                try:
                    with open(self.json_path, "r", encoding="utf8") as f:
                        data = json.load(f)
                except:
                    pass
            
            for vid, seo in results:
                data[vid] = seo
                
            atomic_write(self.json_path, data)

            # Append to CSV
            with open(self.csv_path, "a", newline="", encoding="utf8") as f:
                writer = csv.writer(f, quoting=csv.QUOTE_ALL)
                for vid, seo in results:
                    # Get options or fallback
                    opts = seo.get("title_options", [])
                    if not opts or not isinstance(opts, list):
                        opts = [seo.get("title", "")] * 3
                    while len(opts) < 3:
                        opts.append("")
                        
                    writer.writerow([
                        vid,
                        opts[0],
                        opts[1],
                        opts[2],
                        seo.get("description", ""),
                        json.dumps(seo.get("tags", []), ensure_ascii=False),
                        json.dumps(seo.get("chapters", []), ensure_ascii=False),
                        json.dumps(seo.get("high_volume_keywords", []), ensure_ascii=False),
                        json.dumps(seo.get("search_queries", []), ensure_ascii=False),
                    ])
            logging.info(f"Saved batch of {len(results)} videos.")

# -------------------------
# Token Bucket & Rate Limiter
# -------------------------
class TokenBucket:
    """Thread-safe token bucket for rate limiting."""
    
    def __init__(self, capacity, refill_rate):
        self.capacity = capacity
        self.tokens = capacity
        self.refill_rate = refill_rate  # tokens per second
        self.last_update = time.time()
        self.lock = threading.Lock()

    def _refill(self, now):
        """Internal method to refill tokens. Must be called under lock."""
        elapsed = now - self.last_update
        self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)
        self.last_update = now

    def consume(self, tokens):
        """Try to consume tokens. Returns True if successful."""
        with self.lock:
            now = time.time()
            self._refill(now)
            
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False

    def wait_for(self, tokens, timeout=300):
        """Wait until enough tokens are available."""
        start_time = time.time()
        
        while True:
            if self.consume(tokens):
                return
            
            # Check timeout
            if time.time() - start_time > timeout:
                raise TimeoutError(f"Waited {timeout}s for {tokens} tokens but none available")
            
            with self.lock:
                now = time.time()
                self._refill(now)
                deficit = tokens - self.tokens
                wait_time = deficit / self.refill_rate if deficit > 0 else 0.1
            
            # Sleep in small increments to be responsive
            sleep_time = min(wait_time, 2.0)
            if sleep_time > 0:
                time.sleep(sleep_time)

    def peek(self):
        """Return current token count without consuming."""
        with self.lock:
            now = time.time()
            elapsed = now - self.last_update
            return min(self.capacity, self.tokens + elapsed * self.refill_rate)

class KeyManager:
    def __init__(self, keys):
        self.keys = keys[:]
        if not self.keys:
            raise ValueError("No API keys provided.")
        self.n = len(self.keys)
        self.calls_timestamps = [deque() for _ in range(self.n)]
        self.daily_calls = [0] * self.n
        self.token_buckets = [TokenBucket(250000, 250000/60.0) for _ in range(self.n)]
        self.lock = threading.Lock() # Global lock for key selection
        self.idx = 0

    def _can_use(self, i):
        # Must be called under lock
        # 1. Check RPD
        if self.daily_calls[i] >= MAX_REQUESTS_PER_KEY_PER_DAY:
            return False
            
        # 2. Check RPM
        now = time.time()
        dq = self.calls_timestamps[i]
        while dq and now - dq[0] > 60:
            dq.popleft()
        if len(dq) >= MAX_REQUESTS_PER_KEY_PER_MINUTE:
            return False
        
        return True

    def get_key_health(self, key_idx):
        """Get health score for a key (0.0 = exhausted, 1.0 = healthy)."""
        with self.lock:
            # Factor 1: Daily quota remaining
            daily_health = 1.0 - (self.daily_calls[key_idx] / MAX_REQUESTS_PER_KEY_PER_DAY)
            
            # Factor 2: RPM headroom
            now = time.time()
            dq = self.calls_timestamps[key_idx]
            recent_calls = sum(1 for t in dq if now - t < 60)
            rpm_health = 1.0 - (recent_calls / MAX_REQUESTS_PER_KEY_PER_MINUTE)
            
            # Factor 3: Token availability
            tokens_available = self.token_buckets[key_idx].peek()
            token_health = min(1.0, tokens_available / 50000)  # Healthy if >50k tokens
            
            # Weighted average
            health = (daily_health * 0.4 + rpm_health * 0.3 + token_health * 0.3)
            return health

    def get_healthiest_key(self, estimated_tokens):
        """Select key with best health score."""
        with self.lock:
            best_idx = None
            best_health = -1
            
            for i in range(self.n):
                if not self._can_use(i):
                    continue
                
                health = self.get_key_health(i)
                if health > best_health and self.token_buckets[i].peek() >= estimated_tokens * 0.3:
                    best_health = health
                    best_idx = i
            
            if best_idx is not None:
                self.idx = (best_idx + 1) % self.n
                return best_idx
            
            # Fallback to old behavior
            return None

    def get_valid_key(self, estimated_tokens):
        min_warm = max(5000, int(estimated_tokens * 0.3))  # require at least 30% of needed tokens or 5k
        while True:
            with self.lock: # Global lock prevents race conditions
                start_idx = self.idx
                # Round robin search for a "cool" key
                for _ in range(self.n):
                    curr = self.idx
                    # Check if key is usable AND appears warm enough
                    if self._can_use(curr) and self.token_buckets[curr].peek() >= min_warm:
                        self.idx = (self.idx + 1) % self.n
                        return curr
                    
                    self.idx = (self.idx + 1) % self.n
                
                # If no key is ready
                if all(c >= MAX_REQUESTS_PER_KEY_PER_DAY for c in self.daily_calls):
                    raise RuntimeError("All API keys have reached their daily limit.")
            
            # Backoff small amount before retrying
            time.sleep(1.0 + random.random())

    def use_key(self, estimated_tokens):
        # Try to get healthiest key first
        i = self.get_healthiest_key(estimated_tokens)
        
        if i is None:
            # Fallback to waiting for any key
            i = self.get_valid_key(estimated_tokens)
        
        # Wait for tokens
        self.token_buckets[i].wait_for(estimated_tokens)
        
        # Record usage
        with self.lock:
            now = time.time()
            self.calls_timestamps[i].append(now)
            self.daily_calls[i] += 1
            key = self.keys[i]
            
            health = self.get_key_health(i)
            logging.debug(f"Key {i} used (health: {health:.2f}) — daily:{self.daily_calls[i]} rpm:{len(self.calls_timestamps[i])} tokens:{int(self.token_buckets[i].peek())}")
            
        return key

# -------------------------
# Helpers
# -------------------------
try:
    import tiktoken
    _tiktoken_enc = tiktoken.get_encoding("cl100k_base")
    def estimate_tokens(text):
        return len(_tiktoken_enc.encode(text))
except Exception:
    logging.warning("tiktoken not available, using heuristic token estimation")
    _tiktoken_enc = None
    def estimate_tokens(text):
        # Better heuristic: avg 4 chars per token for English + overhead
        return max(1, int(len(text) / 4 * 1.2))

def estimate_tokens_from_size(file_size_bytes):
    """Estimate tokens from file size."""
    # Assume UTF-8 encoding, ~4 bytes per token average
    return max(1, int(file_size_bytes / 4 * 1.2))

def validate_transcript(vid, text, min_length=50):
    """Validate transcript before processing."""
    if not text or len(text.strip()) < min_length:
        raise ValueError(f"Transcript too short: {vid} ({len(text)} chars)")
    
    # Check for common corruption patterns
    if text.count('\x00') > 0:
        raise ValueError(f"Transcript contains null bytes: {vid}")
    
    # Check encoding issues
    try:
        text.encode('utf-8')
    except UnicodeEncodeError as e:
        raise ValueError(f"Transcript encoding error: {vid} - {e}")
    
    return True

def extract_text(resp):
    # Native JSON mode produces resp.text (string)
    if hasattr(resp, "text") and isinstance(resp.text, str) and resp.text.strip():
        return resp.text

    # Gemini sometimes returns content.parts[x].text or content.parts[x].value
    try:
        if hasattr(resp, "candidates") and resp.candidates:
            parts = resp.candidates[0].content.parts
            for p in parts:
                if hasattr(p, "text") and isinstance(p.text, str) and p.text:
                    return p.text
                if hasattr(p, "value") and isinstance(p.value, str) and p.value:
                    return p.value
    except:
        pass

    # Last fallback (rare)
    return str(resp)

def _call_generate(model, prompt):
    """Helper function to call generate_content - used with executor for timeout."""
    return model.generate_content(prompt)

# OpenRouter configuration
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
LLM_MODEL = os.environ.get("LLM_MODEL", "amazon/nova-2-lite-v1:free")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

def safe_generate(prompt, model_name=None, km: KeyManager=None, timeout=180):
    """Generate content using OpenRouter API with reliable timeout."""
    model_name = model_name or LLM_MODEL
    attempt = 0
    input_tokens = estimate_tokens(prompt)
    total_estimated = input_tokens + DEFAULT_EST_OUTPUT
    
    # With 1M context window, we can be more lenient
    max_tokens = 500000  # 500k tokens limit
    if input_tokens > max_tokens:
        raise ValueError(
            f"Prompt too large: {input_tokens:,} tokens "
            f"(max: {max_tokens:,}). "
            f"Consider reducing batch size or transcript length."
        )
    
    while attempt < MAX_RETRIES:
        attempt += 1
        try:
            # Use KeyManager for rate limiting if provided (still useful for tracking)
            if km:
                km.use_key(total_estimated)
            
            headers = {
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://github.com/seo-pipeline",
                "X-Title": "SEO Pipeline"
            }
            
            payload = {
                "model": model_name,
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.7,
                "max_tokens": DEFAULT_EST_OUTPUT,
                "response_format": {"type": "json_object"}
            }
            
            import httpx
            with httpx.Client(timeout=httpx.Timeout(timeout, connect=30.0)) as client:
                response = client.post(OPENROUTER_URL, headers=headers, json=payload)
                
                # Log response status for debugging
                if response.status_code != 200:
                    logging.error(f"OpenRouter API error: {response.status_code} - {response.text[:500]}")
                
                response.raise_for_status()
                data = response.json()
            
            # Extract text from OpenRouter response
            text = ""
            if "choices" in data and data["choices"]:
                choice = data["choices"][0]
                if "message" in choice and "content" in choice["message"]:
                    text = choice["message"]["content"]
            
            # Validate response
            if not text or len(text.strip()) < 10:
                raise RetryableError("Empty or invalid response from API")
                
            monitor.record_success(total_estimated)
            logging.debug(f"API call successful, response length: {len(text)}")
            return text
            
        except Exception as e:
            err_str = str(e).lower()
            monitor.record_failure()
            
            # Classify error type
            is_rate_limit = any(x in err_str for x in ["429", "quota", "resource exhausted", "rate limit"])
            is_server_error = any(x in err_str for x in ["500", "502", "503", "504", "internal error"])
            is_auth_error = any(x in err_str for x in ["401", "403", "invalid api key", "authentication"])
            is_timeout = "timeout" in err_str or "timed out" in err_str
            
            if is_auth_error:
                raise FatalError(f"Authentication failed: {e}")
            
            # Jittered backoff
            jitter = 1 + random.random() * 0.5
            wait = (RETRY_BACKOFF ** attempt) * jitter
            
            # Respect Retry-After
            if hasattr(e, "response") and hasattr(e.response, "headers"):
                retry_after = e.response.headers.get("Retry-After")
                if retry_after:
                    try:
                        wait = max(wait, float(retry_after))
                    except ValueError:
                        pass

            if is_rate_limit:
                wait *= 3
                logging.warning(f"Rate limit hit (attempt {attempt}). Waiting {wait:.1f}s...")
            elif is_server_error:
                wait *= 2
                logging.warning(f"Server error (attempt {attempt}). Waiting {wait:.1f}s...")
            elif is_timeout:
                logging.warning(f"Timeout (attempt {attempt}). Waiting {wait:.1f}s...")
            else:
                logging.error(f"API Error: {e} (attempt {attempt}). Waiting {wait:.1f}s...")
            
            if attempt < MAX_RETRIES:
                time.sleep(wait)
            else:
                raise RuntimeError(f"Max retries exceeded: {e}")

def safe_load_json(s, context="", save_raw_failure_path=RAW_FAILURES_DIR):
    if not s or not isinstance(s, str):
        raise ValueError(f"Invalid input: expected non-empty string, got {type(s)}")
    
    s = s.strip()
    
    # Strategy 1: Direct parse
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        pass

    # Strategy 2: Handle JSON array responses
    try:
        if s.startswith("["):
            arr = json.loads(s)
            if isinstance(arr, list) and len(arr) > 0:
                if len(arr) == 1:
                    return arr[0]
                if all(isinstance(x, dict) for x in arr):
                    merged = {}
                    for item in arr:
                        merged.update(item)
                    return merged
    except json.JSONDecodeError:
        pass

    # Strategy 3: Extract first valid JSON object
    brace_depth = 0
    start_idx = -1
    
    for i, char in enumerate(s):
        if char == '{':
            if start_idx == -1:
                start_idx = i
            brace_depth += 1
        elif char == '}':
            brace_depth -= 1
            if brace_depth == 0 and start_idx != -1:
                try:
                    return json.loads(s[start_idx:i+1])
                except json.JSONDecodeError:
                    start_idx = -1
                    continue

    # Strategy 4: Remove markdown code blocks
    if "```" in s:
        try:
            match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', s, re.DOTALL)
            if match:
                return json.loads(match.group(1))
        except:
            pass

    # Save failure for debugging
    try:
        os.makedirs(save_raw_failure_path, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        fname = os.path.join(save_raw_failure_path, f"raw_{timestamp}_{context}.txt")
        with open(fname, "w", encoding="utf8") as fh:
            fh.write(f"Context: {context}\n")
            fh.write(f"Length: {len(s)}\n")
            fh.write("="*50 + "\n")
            fh.write(s)
        logging.error(f"JSON parse failed. Raw output saved to {fname}")
    except Exception as e:
        logging.error(f"Failed to save raw output: {e}")

    raise ValueError(f"Could not parse JSON from model output (context: {context})")

# -------------------------
# Autosuggest (Parallel + Cached + Session)
# -------------------------
_suggestion_cache = {}
_suggestion_cache_lock = threading.Lock()

def get_suggestions(keyword, max_retries=2):
    """Get YouTube autosuggest with retry logic."""
    for attempt in range(max_retries):
        try:
            url = YOUTUBE_SUGGEST_URL.format(urllib.parse.quote(keyword))
            r = session.get(url, timeout=5)
            r.raise_for_status()
            
            data = r.json()
            if len(data) > 1 and isinstance(data[1], list):
                return [x for x in data[1] if isinstance(x, str)]
            return []
            
        except requests.exceptions.Timeout:
            logging.debug(f"Autosuggest timeout for '{keyword}' (attempt {attempt+1})")
            if attempt < max_retries - 1:
                time.sleep(0.5 * (attempt + 1))
        except requests.exceptions.RequestException as e:
            logging.debug(f"Autosuggest error for '{keyword}': {e}")
            break
        except (json.JSONDecodeError, IndexError, KeyError):
            logging.debug(f"Autosuggest parse error for '{keyword}'")
            break
    
    return []

def get_suggestions_cached(keyword, max_retries=2):
    """Thread-safe cached autosuggest."""
    with _suggestion_cache_lock:
        if keyword in _suggestion_cache:
            return _suggestion_cache[keyword]
    
    result = get_suggestions(keyword, max_retries)
    
    with _suggestion_cache_lock:
        _suggestion_cache[keyword] = result
    
    return result

def collect_trending_keywords_parallel(seed_keywords):
    seeds = list(set(seed_keywords))
    results = set()
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        future_to_kw = {executor.submit(get_suggestions_cached, kw): kw for kw in seeds}
        for future in concurrent.futures.as_completed(future_to_kw):
            try:
                res = future.result()
                if res:
                    results.update(res)
            except:
                pass
    return list(results)

# -------------------------
# Prompts
# -------------------------
def truncate_transcript(text):
    """Truncate transcript to fixed character limit."""
    if len(text) <= MAX_TRANSCRIPT_CHARS:
        return text
    return text[:MAX_TRANSCRIPT_CHARS] + "\n...[TRUNCATED]..."

def build_extraction_prompt(batch):
    header = (
        "You will be given multiple YouTube transcripts. For EACH transcript, extract:\n"
        "- topic (concise, 3-6 words)\n"
        "- 10 seed keywords (short phrases relevant to search)\n"
        "- primary_keyword (single best keyword/phrase)\n"
        "- speaker (if named, else empty)\n"
        "- short_summary (1-2 lines)\n\n"
        "Return ONLY valid JSON mapping VIDEO_ID -> Object.\n"
        "TRANSCRIPTS:\n\n"
    )
    parts = []
    for vid, text in batch:
        truncated = truncate_transcript(text)
        parts.append(f"<<<{vid}>>>\n{truncated}\n")
    return header + "\n".join(parts)

def build_generation_prompt(batch_info):
    header = (
        "Act as a YouTube SEO Expert for an educational channel. I need you to generate 3 Title options and 1 optimized Description for each video.\n"
        "Constraint 1: The Title Structure\n"
        "You must strictly follow this formula for the titles: [Primary Keyword] + [Separator] + [Specific Result/Hook]\n"
        "Example: Linear Algebra | Understand Matrices in 5 Minutes\n"
        "Example: Sourdough Bread | The Foolproof Beginner Recipe\n"
        "Generate 3 options. Pick the best one as 'title'.\n\n"
        "Constraint 2: The Description Structure\n"
        "The description must follow this specific 4-block layout:\n"
        "Block 1 (The Hook): The first sentence must include the [Primary Keyword] naturally. The second sentence must state the value proposition (what they will achieve).\n"
        "Block 2 (The Meat): Use 3-4 bullet points summarizing specific concepts covered.\n"
        "Block 3 (Resources): Add a placeholder for a 'Next Video' link and a 'External Resource' link.\n"
        "Block 4 (SEO Tags): At the very bottom, list the top 3-4 related keywords or hashtags that are highly searchable for this specific topic.\n"
        "Append the provided CONTACT BLOCK at the very end of the description.\n\n"
        "Constraint 3: Tone\n"
        "Keep the tone helpful, authoritative, and encouraging.\n\n"
        "Output JSON: { video_id: { title, title_options: [str, str, str], description, tags, high_volume_keywords, search_queries } }\n"
        f"CONTACT BLOCK:\n{CONTACT_BLOCK}\n\n"
        "VIDEOS:\n"
    )
    parts = []
    for vid, info in batch_info.items():
        part = (
            f"<<<{vid}>>>\n"
            f"Topic: {info.get('topic')}\n"
            f"Primary Keyword: {info.get('primary_keyword')}\n"
            f"Speaker: {info.get('speaker')}\n"
            f"Summary: {info.get('short_summary')}\n"
            f"Trending: {info.get('trending_keywords', [])[:30]}\n\n"
        )
        parts.append(part)
    return header + "\n".join(parts)

# -------------------------
# Core Logic
# -------------------------
def process_batch(batch, km, batch_id="unknown"):
    """Process batch with enhanced error context."""
    video_ids = [vid for vid, _ in batch]
    
    try:
        # 1. Extract
        logging.info(f"[{batch_id}] Starting Extraction...")
        prompt = build_extraction_prompt(batch)
        resp = safe_generate(prompt, km=km)
        extracted = safe_load_json(resp, context=f"{batch_id}_extract")
        logging.info(f"[{batch_id}] Extraction Complete.")
    except Exception as e:
        logging.error(f"Extraction failed for {batch_id} (videos: {video_ids[:3]}...): {e}")
        raise

    # 2. Autosuggest & Prep
    logging.info(f"[{batch_id}] Starting Autosuggest...")
    batch_info = {}
    
    # Safety check: ensure extracted is a dict
    if not isinstance(extracted, dict):
        logging.warning(f"[{batch_id}] Unexpected extraction format, using empty dict")
        extracted = {}
    
    for vid, text in batch:
        data = extracted.get(vid, {}) if isinstance(extracted, dict) else {}
        if not isinstance(data, dict):
            data = {}
        seeds = data.get("seed_keywords", [])
        if isinstance(seeds, str): seeds = [seeds]
        if not isinstance(seeds, list): seeds = []
        
        # Skip autosuggest for low-content videos
        if len(text) < 200:
            trending = []
        else:
            trending = collect_trending_keywords_parallel(seeds)
        
        batch_info[vid] = {
            "topic": data.get("topic", ""),
            "primary_keyword": data.get("primary_keyword", ""),
            "speaker": data.get("speaker", ""),
            "short_summary": data.get("short_summary", ""),
            "trending_keywords": trending
        }
    logging.info(f"[{batch_id}] Autosuggest Complete.")

    # 3. Generate
    try:
        logging.info(f"[{batch_id}] Starting Generation...")
        gen_prompt = build_generation_prompt(batch_info)
        gen_resp = safe_generate(gen_prompt, km=km)
        final_data = safe_load_json(gen_resp, context=f"{batch_id}_generate")
        logging.info(f"[{batch_id}] Generation Complete.")
    except Exception as e:
        logging.error(f"Generation failed for {batch_id} (videos: {video_ids[:3]}...): {e}")
        raise

    # 4. Format
    results = []
    for vid, info in batch_info.items():
        seo = final_data.get(vid, {})
        if not seo:
            seo = {"title": "Error", "description": CONTACT_BLOCK}
        
        desc = seo.get("description", "")
        if "Submit Enquiry Form" not in desc:
            desc += CONTACT_BLOCK
        seo["description"] = desc
        
        results.append((vid, seo))
    
    return results

def process_batch_with_fallback(batch, km, batch_id="unknown"):
    """Process batch with per-video fallback on failure."""
    video_ids = [vid for vid, _ in batch]
    
    try:
        # Try processing entire batch
        return process_batch(batch, km, batch_id)
    except Exception as e:
        logging.warning(f"Batch {batch_id} failed, attempting per-video fallback: {e}")
        
        # If batch fails, try processing videos individually
        results = []
        for vid, text in batch:
            try:
                single_result = process_batch([(vid, text)], km, batch_id=f"{batch_id}_{vid}")
                results.extend(single_result)
            except Exception as vid_error:
                logging.error(f"Video {vid} failed even in fallback: {vid_error}")
                # Create minimal fallback result
                results.append((vid, {
                    "title": f"Error Processing: {vid}",
                    "title_options": ["Error", "Error", "Error"],
                    "description": f"Failed to process this video.\n{CONTACT_BLOCK}",
                    "tags": [],
                    "chapters": [],
                    "high_volume_keywords": [],
                    "search_queries": []
                }))
        
        return results

def log_batch_statistics(batches, transcript_dir):
    """Log detailed batch statistics."""
    if not batches:
        return
    
    sizes = [len(b[1]) for b in batches]
    char_counts = []
    token_estimates = []
    
    for bid, vids in batches:
        total_chars = 0
        total_tokens = 0
        for v in vids:
            path = os.path.join(transcript_dir, v + ".txt")
            if os.path.exists(path):
                raw_size = os.path.getsize(path)
                # Cap at truncated size to reflect actual prompt size
                size = min(raw_size, MAX_TRANSCRIPT_CHARS)
                total_chars += size
                total_tokens += estimate_tokens_from_size(size)
        char_counts.append(total_chars)
        token_estimates.append(total_tokens)
    
    logging.info(f"Created {len(batches)} batches")
    logging.info(f"  Videos/batch: min={min(sizes)}, max={max(sizes)}, avg={sum(sizes)/len(sizes):.1f}")
    logging.info(f"  Chars/batch: min={min(char_counts):,}, max={max(char_counts):,}, avg={sum(char_counts)/len(char_counts):,.0f}")
    logging.info(f"  Tokens/batch (est): min={min(token_estimates):,}, max={max(token_estimates):,}, avg={sum(token_estimates)/len(token_estimates):,.0f}")
    
    if max(token_estimates) > MAX_PROMPT_TOKENS * 0.9:
        logging.warning(f"⚠️  Some batches approach token limit ({max(token_estimates):,} tokens)")

def create_adaptive_batches(video_ids, transcript_dir, max_chars=160000, max_tokens=MAX_PROMPT_TOKENS):
    """Create batches with adaptive sizing based on token limits."""
    batches = []
    current_batch = []
    current_chars = 0
    current_tokens_estimate = 0
    
    # Reserve tokens for prompt template overhead (~500 tokens)
    PROMPT_OVERHEAD = 500
    max_content_tokens = max_tokens - PROMPT_OVERHEAD - DEFAULT_EST_OUTPUT
    
    video_sizes = []
    for vid in video_ids:
        try:
            path = os.path.join(transcript_dir, vid + ".txt")
            raw_size = os.path.getsize(path)
            # Cap at truncated size since we truncate before sending
            size = min(raw_size, MAX_TRANSCRIPT_CHARS)
            video_sizes.append((vid, size))
        except Exception as e:
            logging.warning(f"Skipping {vid}: {e}")
    
    video_sizes.sort(key=lambda x: x[1], reverse=True)
    
    logging.info(f"Creating adaptive batches from {len(video_sizes)} videos...")
    
    for vid, size in video_sizes:
        # Estimate tokens for this video
        estimated_tokens = estimate_tokens_from_size(size)
        
        # Check if single video exceeds limits
        if estimated_tokens > max_content_tokens:
            if current_batch:
                batch_id = f"batch_{len(batches):04d}"
                batches.append((batch_id, current_batch))
                current_batch = []
                current_chars = 0
                current_tokens_estimate = 0
            
            # Split large video into chunks
            batch_id = f"batch_{len(batches):04d}_oversized"
            batches.append((batch_id, [vid]))
            logging.warning(f"Video {vid} exceeds token limit ({estimated_tokens:,} tokens), processing separately")
            continue
        
        # Check both char and token limits
        would_exceed_chars = current_chars + size > max_chars
        would_exceed_tokens = current_tokens_estimate + estimated_tokens > max_content_tokens
        
        if (would_exceed_chars or would_exceed_tokens) and current_batch:
            batch_id = f"batch_{len(batches):04d}"
            batches.append((batch_id, current_batch))
            current_batch = [vid]
            current_chars = size
            current_tokens_estimate = estimated_tokens
        else:
            current_batch.append(vid)
            current_chars += size
            current_tokens_estimate += estimated_tokens
    
    if current_batch:
        batch_id = f"batch_{len(batches):04d}"
        batches.append((batch_id, current_batch))
    
    # Log statistics
    log_batch_statistics(batches, transcript_dir)
    
    return batches

def get_videos_to_process(transcript_dir, processed_ids, limit=None):
    """Generator for videos to process - memory efficient."""
    count = 0
    for filename in sorted(os.listdir(transcript_dir)):
        if not filename.endswith(".txt"):
            continue
        
        vid = os.path.splitext(filename)[0]
        if vid in processed_ids:
            continue
        
        yield vid
        count += 1
        
        if limit and count >= limit:
            break

# -------------------------
# Graceful Shutdown
# -------------------------
class GracefulShutdown:
    def __init__(self, progress_tracker=None):
        self.shutdown_requested = False
        self.progress_tracker = progress_tracker
        signal.signal(signal.SIGINT, self.request_shutdown)
        signal.signal(signal.SIGTERM, self.request_shutdown)
    
    def request_shutdown(self, signum, frame):
        logging.info(f"Received signal {signum}. Saving progress and shutting down...")
        self.shutdown_requested = True
        
        # Force save progress
        if self.progress_tracker:
            try:
                self.progress_tracker.save()
                logging.info("Progress saved successfully")
            except Exception as e:
                logging.error(f"Failed to save progress on shutdown: {e}")
    
    def should_continue(self):
        return not self.shutdown_requested

# -------------------------
# Metrics Export
# -------------------------
def export_metrics(monitor, output_file=METRICS_FILE):
    stats = monitor.get_stats()
    stats["timestamp"] = datetime.now().isoformat()
    try:
        with open(output_file, "w") as f:
            json.dump(stats, f, indent=2)
        logging.info(f"Metrics exported to {output_file}")
    except Exception as e:
        logging.error(f"Failed to export metrics: {e}")

# -------------------------
# Validation & Estimation
# -------------------------
def validate_configuration():
    """Validate configuration before starting."""
    errors = []
    
    # Check API keys
    if not API_KEYS or all(k.startswith("PLACEHOLDER") for k in API_KEYS):
        errors.append("No valid API keys configured. Set GEMINI_API_KEYS environment variable.")
    
    # Check transcript directory
    if not os.path.exists(TRANSCRIPT_DIR):
        errors.append(f"Transcript directory not found: {TRANSCRIPT_DIR}")
    
    # Check write permissions
    try:
        test_file = OUT_JSON + ".test"
        with open(test_file, "w") as f:
            f.write("test")
        os.remove(test_file)
    except Exception as e:
        errors.append(f"Cannot write to output directory: {e}")
    
    # Check dependencies
    try:
        import google.generativeai
    except ImportError:
        errors.append("google-generativeai package not installed")
    
    try:
        from dotenv import load_dotenv
    except ImportError:
        errors.append("python-dotenv package not installed")
    
    if errors:
        for err in errors:
            logging.error(f"Configuration Error: {err}")
        raise RuntimeError(f"Configuration validation failed with {len(errors)} error(s)")
    
    logging.info("✓ Configuration validation passed")

def estimate_completion_time(num_batches, workers, avg_batch_time=45):
    """Estimate processing time based on rate limits."""
    # Each batch needs 2 API calls (extract + generate)
    total_calls = num_batches * 2
    
    # Account for rate limits
    calls_per_key_per_minute = MAX_REQUESTS_PER_KEY_PER_MINUTE
    total_capacity_per_minute = len(API_KEYS) * calls_per_key_per_minute
    
    # Estimate time
    if total_calls <= total_capacity_per_minute * workers:
        # No rate limit bottleneck
        estimated_minutes = (num_batches * avg_batch_time / workers) / 60
    else:
        # Rate limited
        estimated_minutes = total_calls / total_capacity_per_minute
    
    return estimated_minutes

# -------------------------
# Main run()
# -------------------------
def run():
    parser = argparse.ArgumentParser(
        description="Optimized Batch SEO Generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n  %(prog)s --workers 3 --limit 100\n  %(prog)s --dry-run\n  %(prog)s --resume --workers 5"
    )
    parser.add_argument("--workers", type=int, default=3, help="Number of parallel workers")
    parser.add_argument("--dry-run", action="store_true", help="Simulate without calling API")
    parser.add_argument("--limit", type=int, default=None, help="Process at most N videos")
    parser.add_argument("--resume", action="store_true", help="Resume from previous run using progress tracker")
    parser.add_argument("--retry-failed", action="store_true", help="Retry previously failed batches")
    parser.add_argument("--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"], help="Set logging level")
    
    args = parser.parse_args()
    logging.getLogger().setLevel(getattr(logging, args.log_level))

    validate_configuration()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    transcript_dir_abs = os.path.join(script_dir, TRANSCRIPT_DIR)
    out_json_abs = os.path.join(script_dir, OUT_JSON)
    out_csv_abs = os.path.join(script_dir, OUT_CSV)
    failed_log_abs = os.path.join(script_dir, FAILED_LOG)

    # Init Writer
    writer = ResultWriter(out_json_abs, out_csv_abs)

    # Load processed
    processed_ids = set()
    if os.path.exists(out_json_abs):
        try:
            with open(out_json_abs, "r", encoding="utf8") as f:
                d = json.load(f)
                processed_ids = set(d.keys())
        except:
            pass
    logging.info(f"Found {len(processed_ids)} already processed videos.")

    # Memory-efficient video collection
    to_process = list(get_videos_to_process(transcript_dir_abs, processed_ids, args.limit))
    logging.info(f"Remaining to process: {len(to_process)}")
    
    if not to_process:
        print("All done!")
        return

    # Create Batches
    batches = create_adaptive_batches(to_process, transcript_dir_abs)
    
    progress = ProgressTracker()
    
    if args.resume:
        batches = [(bid, vids) for bid, vids in batches if not progress.is_completed(bid)]
        logging.info(f"Resuming: {len(batches)} batches remaining")
    
    if args.retry_failed:
        failed_to_retry = [(bid, vids) for bid, vids in batches if progress.should_retry(bid)]
        logging.info(f"Retrying {len(failed_to_retry)} failed batches")
        batches = failed_to_retry

    if args.dry_run:
        print("\n" + "="*60)
        print("DRY RUN - No API calls will be made")
        print("="*60)
        print(f"Total videos to process: {len(to_process)}")
        print(f"Total batches: {len(batches)}")
        print(f"Workers: {args.workers}")
        print(f"API Keys: {len(API_KEYS)}")
        
        if batches:
            sizes = [len(b[1]) for b in batches]
            print(f"\nBatch Statistics:")
            print(f"  Min videos/batch: {min(sizes)}")
            print(f"  Max videos/batch: {max(sizes)}")
            print(f"  Avg videos/batch: {sum(sizes)/len(sizes):.1f}")
            
            est_time = estimate_completion_time(len(batches), args.workers)
            print(f"\nEstimated Time: {est_time:.1f} minutes")
            
            print(f"\nFirst 5 batches:")
            for i, (bid, vids) in enumerate(batches[:5]):
                print(f"  {bid}: {len(vids)} videos - {vids[:3]}...")
        
        print("="*60)
        logging.info("Dry run complete. Exiting.")
        return

    km = KeyManager(API_KEYS)
    shutdown_handler = GracefulShutdown(progress_tracker=progress)
    progress_reporter = ProgressReporter(len(batches))
    
    est_time = estimate_completion_time(len(batches), args.workers)
    logging.info(f"⏱️  Estimated time: {est_time:.1f} min")
    
    print(f"Starting parallel processing ({args.workers} threads)...")
    
    def process_batch_wrapper(batch_item):
        if not shutdown_handler.should_continue():
            return
            
        batch_id, batch_vids = batch_item
        success = False
        
        # Read data
        batch_data = []
        for vid in batch_vids:
            try:
                with open(os.path.join(transcript_dir_abs, vid+".txt"), "r", encoding="utf8") as f:
                    text = f.read()
                    validate_transcript(vid, text)
                    batch_data.append((vid, text))
            except Exception as e:
                logging.error(f"Error reading/validating {vid}: {e}")
                progress.mark_failed(f"vid_{vid}", e)
                error_summary.add_error(batch_id, "ValidationError", e)
        
        if not batch_data:
            return
            
        try:
            results = process_batch_with_fallback(batch_data, km, batch_id)
            writer.save_batch(results)
            progress.mark_completed(batch_id)
            success = True
        except ValueError as e:
            logging.error(f"BATCH FAILED: {batch_id} - {e}")
            progress.mark_failed(batch_id, e)
            error_summary.add_error(batch_id, "ValueError", e)
            with open(failed_log_abs, "a") as f:
                f.write(f"{datetime.now()} - Failed batch: {batch_id} - {e}\n")
        except TimeoutError as e:
            logging.error(f"BATCH FAILED: {batch_id} - {e}")
            progress.mark_failed(batch_id, e)
            error_summary.add_error(batch_id, "TimeoutError", e)
            with open(failed_log_abs, "a") as f:
                f.write(f"{datetime.now()} - Failed batch: {batch_id} - {e}\n")
        except Exception as e:
            logging.error(f"BATCH FAILED: {batch_id} - {e}")
            progress.mark_failed(batch_id, e)
            error_summary.add_error(batch_id, "UnknownError", e)
            with open(failed_log_abs, "a") as f:
                f.write(f"{datetime.now()} - Failed batch: {batch_id} - {e}\n")
        finally:
            progress_reporter.update(success=success)
            if (progress_reporter.completed + progress_reporter.failed) % 5 == 0:
                progress_reporter.print_report()

    # Use ThreadPoolExecutor
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as executor:
            list(tqdm(executor.map(process_batch_wrapper, batches), total=len(batches), desc="Processing"))
    except KeyboardInterrupt:
        logging.info("Interrupted by user — shutting down executor...")
        print("\n🛑 Interrupted by user. Progress saved where possible.")
    finally:
        monitor.print_stats()
        export_metrics(monitor)
        print(error_summary.get_summary())
        error_summary.save_to_file()

if __name__ == "__main__":
    run()
