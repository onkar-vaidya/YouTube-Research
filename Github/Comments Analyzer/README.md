# YouTube Comments Analyzer

Analyze YouTube video comments to identify repetitive patterns, questions, and complaints using local LLM (Ollama).

## Features

- Processes TSV files containing video data and comments
- Uses Ollama with llama3.2 for local AI analysis
- Identifies repetitive content patterns in comments
- Provides exact examples from comments
- Supports parallel processing for speed
- Resume capability for interrupted runs

## Requirements

- Python 3.8+
- Ollama installed locally
- llama3.2 model pulled (`ollama pull llama3.2`)

## Installation

```bash
# Clone the repo
git clone https://github.com/onkar-vaidya/YouTube-Comments-Analyzer.git
cd YouTube-Comments-Analyzer

# Install dependencies
pip install pandas tqdm requests

# Pull the Ollama model
ollama pull llama3.2
```

## Usage

```bash
# Basic usage
python3 analyze_comments.py your_data.tsv

# With API keys file (for future cloud LLM support)
python3 analyze_comments.py your_data.tsv --key_file api_keys.txt
```

## Input Format

TSV file with columns:
- `Search Query` - How the video was found
- `Video Link` - YouTube URL
- `Title` - Video title
- `Keywords` - Video tags
- `Comment Count` - Number of comments
- `Comments` - All comments concatenated

## Output Format

CSV file with columns:
- `Video Link` - YouTube URL
- `Search Queries` - Discovery method
- `Title` - Video title
- `Comment Count` - Comments analyzed
- `Repetitive Content` - AI-identified patterns
- `Exact Examples` - Direct quotes

## Configuration

In `analyze_comments.py`:
- `MODEL_NAME` - Ollama model to use (default: llama3.2)
- `num_processes` - Parallel workers (default: 2)
- `num_ctx` - Context window size (default: 8192)

## License

MIT
