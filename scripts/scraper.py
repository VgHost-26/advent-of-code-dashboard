import json
import os
import requests
import sys
from datetime import datetime

# Configuration
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FILE = os.path.join(ROOT_DIR, '.env')
CONFIG_FILE = os.path.join(ROOT_DIR, 'aoc.json')

def _read_env():
    env = {}
    if os.path.exists(ENV_FILE):
        with open(ENV_FILE, encoding="utf-8") as f:
            for line in f.read().splitlines():
                line = line.strip()
                if "=" in line and not line.startswith("#"):
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip()
    return env

def _load_aoc_config():
    """aoc.json (year/total_days/...); {} if missing or invalid."""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return {}
    return {}

def _resolve_year():
    """AoC year for this event. Precedence: AOC_YEAR env -> .env AOC_YEAR ->
    aoc.json "year" -> current calendar year. No hardcoded year."""
    candidates = (
        os.environ.get("AOC_YEAR"),
        _read_env().get("AOC_YEAR"),
        _load_aoc_config().get("year"),
    )
    for cand in candidates:
        if cand:
            try:
                return int(cand)
            except (TypeError, ValueError):
                pass
    return datetime.now().year

# YEAR comes from aoc.json / AOC_YEAR so the template works for any AoC year
YEAR = _resolve_year()

def get_session_cookie():
    """Reads the session cookie from the .env file."""
    return _read_env().get("AOC_SESSION", "") or None

# Personalized marker on a day page (session-gated). On Advent of Code, a solved
# part has "Your puzzle answer was ..."; once = 1 star, twice = 2 stars. Count
# occurrences only (don't require "Both parts..." or inspect puzzle text).
ANSWER_MARKER = "Your puzzle answer was"

def detect_stars(html):
    """Stars earned on a day page: 0/1/2 from ANSWER_MARKER occurrence count."""
    if not html:
        return 0
    return min(html.count(ANSWER_MARKER), 2)

def fetch_input(day):
    """Fetches the input for the given day."""
    session = get_session_cookie()
    if not session:
        print("Error: AOC_SESSION not found in .env file. Cannot fetch input.")
        return False

    url = f"https://adventofcode.com/{YEAR}/day/{day}/input"
    cookies = {'session': session}
    headers = {'User-Agent': 'aoc-template-cli'}

    try:
        response = requests.get(url, cookies=cookies, headers=headers, timeout=30)
        response.raise_for_status()
        
        inputs_dir = os.path.join(ROOT_DIR, 'inputs')
        if not os.path.exists(inputs_dir):
            os.makedirs(inputs_dir)
            
        output_file = os.path.join(inputs_dir, f"day{day:02d}.txt")
        # AoC pads the payload with a trailing newline / newlines; strip them
        # once here so `strings.Split(data, "\n")`-style parsers don't see a
        # phantom empty last line.
        with open(output_file, 'w', encoding="utf-8", newline="\n") as f:
            f.write(response.text.rstrip("\r\n"))
        
        print(f"Successfully downloaded input to {output_file}")
        return True
    except requests.exceptions.RequestException as e:
        print(f"Error fetching input: {e}")
        return False

def fetch_task_info(day):
    """Fetches the puzzle title and description for the given day."""
    session = get_session_cookie()
    # Note: Task description is public, but getting the personalized part (part 2) might need session.
    # For now, we'll use session if available, but it's not strictly required for part 1 text.
    
    url = f"https://adventofcode.com/{YEAR}/day/{day}"
    cookies = {'session': session} if session else {}
    headers = {'User-Agent': 'aoc-template-cli'}

    try:
        response = requests.get(url, cookies=cookies, headers=headers, timeout=30)
        response.raise_for_status()
        
        # Simple parsing to extract the article content
        # We want the <article class="day-desc"> content
        from html.parser import HTMLParser

        class AoCHTMLParser(HTMLParser):
            def __init__(self):
                super().__init__()
                self.recording = False
                self.content = []
                self.title = ""
                self.in_title = False

            def handle_starttag(self, tag, attrs):
                if tag == 'article':
                    for name, value in attrs:
                        if name == 'class' and 'day-desc' in value:
                            self.recording = True
                
                if self.recording:
                    # Reconstruct the tag
                    attrs_str = "".join([f' {k}="{v}"' for k, v in attrs])
                    self.content.append(f"<{tag}{attrs_str}>")

                    if tag == 'h2' and not self.title:
                        # Only the first h2 ("--- Day N: Title ---") feeds
                        # the title; part-two h2 would otherwise pollute it.
                        self.in_title = True

            def handle_endtag(self, tag):
                if self.recording:
                    self.content.append(f"</{tag}>")
                
                if tag == 'article':
                    self.recording = False
                if tag == 'h2':
                    self.in_title = False

            def handle_data(self, data):
                if self.recording:
                    self.content.append(data)
                if self.in_title:
                    self.title += data

        parser = AoCHTMLParser()
        parser.feed(response.text)
        
        # Clean up title (remove "--- Day X: " and " ---")
        clean_title = parser.title.replace(f"--- Day {day}: ", "").replace(" ---", "").strip()
        
        return {
            "title": clean_title,
            "html": "".join(parser.content),  # <article class="day-desc"> only
            # Full response for transient scanning (e.g. detect_stars); the
            # answer markers live OUTSIDE day-desc. Never persisted to disk.
            "page_html": response.text,
        }

    except requests.exceptions.RequestException as e:
        print(f"Error fetching task info: {e}")
        return None
