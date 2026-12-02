import argparse
import os
import sys

import languages
import scraper
import update_progress

# Configuration
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGUAGES = update_progress.LANGUAGES  # enabled languages from aoc.json


def scaffold_day(day, langs=None):
    langs = langs or LANGUAGES
    day_str = f"day{day:02d}"
    print(f"Scaffolding {day_str} ({', '.join(langs)})...")

    # Make sure the selected language packs are installed (no-op if present)
    languages.ensure_installed(langs)

    # Create input file
    inputs_dir = os.path.join(ROOT_DIR, "inputs")
    os.makedirs(inputs_dir, exist_ok=True)
    input_file = os.path.join(inputs_dir, f"{day_str}.txt")
    if not os.path.exists(input_file):
        print(f"Fetching input for day {day}...")
        if scraper.fetch_input(day):
            print(f"Created {input_file}")
        else:
            # Fallback to creating empty file if scraping fails
            with open(input_file, "w", encoding="utf-8", newline="\n") as f:
                f.write("")
            print(f"Created empty input file {input_file} (Scraping failed)")
    else:
        print(f"Input file {input_file} already exists")

    # Create language directories (existing solution files are never touched)
    for lang in langs:
        meta = languages.LANGUAGES[lang]
        lang_dir = os.path.join(ROOT_DIR, lang, day_str)
        if not os.path.exists(lang_dir):
            os.makedirs(lang_dir)
            print(f"Created directory {lang_dir}")

            # Copy template (with {DAY}/{DAY2} placeholders substituted)
            template_file = os.path.join(
                ROOT_DIR, lang, languages.template_filename(lang)
            )
            target_file = os.path.join(lang_dir, languages.solution_filename(lang))

            if os.path.exists(template_file):
                with open(template_file, "r", encoding="utf-8") as tf:
                    content = tf.read()
                content = content.replace("{DAY2}", f"day{day:02d}").replace(
                    "{DAY}", str(day)
                )
                with open(target_file, "w", encoding="utf-8", newline="\n") as tf:
                    tf.write(content)
                print(f"Copied template to {target_file}")
            else:
                print(f"Warning: Template not found at {template_file} "
                      f"(run `aoc lang add {lang}`)")
        else:
            print(f"Directory {lang_dir} already exists")

    # Update dashboard (only this day; existing data preserved)
    print("Updating dashboard...")
    data = update_progress.scan_progress({day})
    update_progress.update_dashboard_data(data)


def main():
    parser = argparse.ArgumentParser(description="Scaffold Advent of Code day")
    parser.add_argument("day", type=int, help="Day number")
    parser.add_argument("--languages", type=str, default=None,
                        help="comma list, e.g. go,python (default: all configured languages)")
    args = parser.parse_args()

    max_day = update_progress.CONFIG["total_days"]
    if 1 <= args.day <= max_day:
        langs = None
        if args.languages:
            langs = [l.strip() for l in args.languages.split(",") if l.strip()]
            bad = [l for l in langs if l not in languages.LANGUAGES]
            if bad:
                print(f"Unknown language(s): {', '.join(bad)} — "
                      f"valid: {', '.join(languages.LANGUAGES)}")
                return 2
            disabled = [l for l in langs if l not in LANGUAGES]
            if disabled:
                print(f"Language(s) not enabled: {', '.join(disabled)} — "
                      f"run `aoc lang add {' '.join(disabled)}`")
                return 2
        scaffold_day(args.day, langs)
        return 0
    print(f"Day must be between 1 and {max_day}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
