import json
import re
from collections import defaultdict

# === Configuration ===
INPUT_FILE = "extracted_laws.json"
OUTPUT_FILE = "parsed_sections.json"

# === Regex Patterns for Section Detection ===

# Pattern 1: “Section 344” or “Sec. 344” or “S. 344”
SECTION_PATTERN_1 = re.compile(
    r'(?:Section|Sec\.|S\.)\s*(\d+[A-Z\-]*)[.:]?\s*(.*?)(?=\n|$)',
    re.IGNORECASE
)

# Pattern 2: “344. Punishment for murder”
SECTION_PATTERN_2 = re.compile(
    r'^\s*(\d+[A-Z\-]*)[.:]?\s+([A-Z].+?)(?=\n|$)',
    re.MULTILINE
)

# Pattern 3: Uppercase emphasized “SECTION 344 - Punishment”
SECTION_PATTERN_3 = re.compile(
    r'(?:SECTION|SEC)\s+(\d+[A-Z\-]*)[.:]?\s+([^\n]+)',
    re.IGNORECASE
)


# === Extraction Functions ===

def extract_sections_from_text(text, source_name):
    """
    Extract individual legal sections and their full text.
    Returns a list of dicts: {section_number, heading, full_text, source, char_count}
    """
    sections = []
    found_sections = set()

    # Combine all patterns for flexibility
    patterns = [SECTION_PATTERN_1, SECTION_PATTERN_3, SECTION_PATTERN_2]

    # Try each pattern until we find enough sections
    for pattern in patterns:
        matches = list(pattern.finditer(text))
        if len(matches) < 2:
            continue  # Try next pattern

        for i, match in enumerate(matches):
            section_num = match.group(1).strip()
            heading = match.group(2).strip()

            # Section boundaries
            start_pos = match.end()
            end_pos = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            section_text = text[start_pos:end_pos].strip()

            # Skip short or invalid sections
            if len(section_text) < 80:
                continue

            # Clean heading
            heading = re.sub(r'\s+', ' ', heading)
            if len(heading) > 200:
                heading = heading[:200] + "..."

            section_key = f"{source_name}_{section_num}"
            if section_key not in found_sections:
                sections.append({
                    "section_number": section_num,
                    "heading": heading,
                    "full_text": section_text,
                    "source": source_name,
                    "char_count": len(section_text)
                })
                found_sections.add(section_key)

        # Break if this pattern found enough sections
        if len(sections) > 5:
            break

    return sections


def clean_section_data(sections):
    """Cleans and validates extracted section data."""
    cleaned = []
    for section in sections:
        full_text = section["full_text"]
        heading = section["heading"]

        # Clean up
        full_text = re.sub(r'\s+', ' ', full_text)
        full_text = re.sub(r'\[.*?\]', '', full_text)  # remove [page markers]
        heading = re.sub(r'\s+', ' ', heading)

        # Validation
        valid_num = re.match(r'^\d+[A-Z\-]*$', section["section_number"])
        if valid_num and len(full_text) > 80 and len(heading) >= 3:
            section["full_text"] = full_text.strip()
            section["heading"] = heading.strip()
            cleaned.append(section)

    return cleaned


# === Main ===

def main():
    print("=" * 70)
    print("LEGAL SECTION PARSER")
    print("=" * 70)

    # Load text data
    print(f"\nLoading data from: {INPUT_FILE}")
    try:
        with open(INPUT_FILE, "r", encoding="utf-8") as f:
            raw_data = json.load(f)
    except FileNotFoundError:
        print(f"❌ Error: {INPUT_FILE} not found!")
        return
    except json.JSONDecodeError:
        print(f"❌ Error: Invalid JSON format in {INPUT_FILE}")
        return

    print(f"✅ Loaded {len(raw_data)} document(s)\n")
    print("-" * 70)

    all_sections = []
    stats = defaultdict(int)

    # Process each document
    for idx, (filename, doc_data) in enumerate(raw_data.items(), 1):
        act_name = doc_data.get("act_name", filename)
        text = doc_data.get("text", "")

        print(f"[{idx}/{len(raw_data)}] {act_name}")
        print(f"    File: {filename}")
        print(f"    Length: {len(text):,} chars")

        sections = extract_sections_from_text(text, act_name)
        print(f"    ➜ Found {len(sections)} sections")

        all_sections.extend(sections)
        stats[act_name] = len(sections)
        print()

    # Clean and validate
    print("-" * 70)
    print("Cleaning and validating sections...\n")
    cleaned_sections = clean_section_data(all_sections)
    print(f"✅ Valid sections: {len(cleaned_sections)} / {len(all_sections)}")

    # Organize data
    organized = {}
    for s in cleaned_sections:
        key = f"Section {s['section_number']} ({s['source']})"
        organized[key] = {
            "section_number": s["section_number"],
            "heading": s["heading"],
            "text": s["full_text"],
            "source": s["source"],
            "char_count": s["char_count"]
        }

    # Save to JSON
    print(f"\n💾 Saving parsed sections to: {OUTPUT_FILE}")
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(organized, f, indent=2, ensure_ascii=False)

    # Summary
    print("\n" + "=" * 70)
    print("PARSING COMPLETE ✅")
    print("=" * 70)
    print(f"\nSummary by Act:")
    for act, count in stats.items():
        print(f"  • {act}: {count} sections")

    print(f"\nTotal sections saved: {len(organized)}")
    print(f"Output file: {OUTPUT_FILE}")
    print("\nSample sections:")

    for i, (key, val) in enumerate(list(organized.items())[:5], 1):
        print(f"\n  {i}. {key}")
        print(f"     Heading: {val['heading'][:60]}...")
        print(f"     Length: {val['char_count']} chars")
    print("-" * 70)


if __name__ == "__main__":
    main()
