import json
import re
from collections import OrderedDict

# === Configuration ===
INPUT_FILE = "parsed_sections.json"
OUTPUT_FILE = "cleaned_laws.json"

# ---------------------------------------------------------
# Keyword Extraction
# ---------------------------------------------------------
def extract_keywords(text):
    """Extract important keywords from section text for better search"""
    stop_words = {
        'the', 'is', 'in', 'of', 'and', 'a', 'to', 'for', 'shall', 'be',
        'or', 'any', 'such', 'may', 'as', 'by', 'with', 'from', 'under',
        'this', 'that', 'which', 'who', 'where', 'when', 'been', 'has',
        'have', 'had', 'will', 'would', 'could', 'should', 'section'
    }

    # Extract lowercase words (≥3 chars)
    words = re.findall(r'\b[a-z]{3,}\b', text.lower())
    keywords = list(set([w for w in words if w not in stop_words]))
    return keywords[:50]  # Limit to top 50 keywords


# ---------------------------------------------------------
# Section Categorization
# ---------------------------------------------------------
def categorize_section(heading, text, section_num):
    """Try to categorize what type of law this section is about"""
    combined = (heading + " " + text[:500]).lower()
    categories = []

    # Criminal categories
    if any(word in combined for word in ['murder', 'kill', 'death', 'culpable', 'homicide']):
        categories.append('Murder/Homicide')
    if any(word in combined for word in ['theft', 'steal', 'robbery', 'dacoity', 'extortion']):
        categories.append('Theft/Robbery')
    if any(word in combined for word in ['rape', 'sexual', 'assault', 'molestation', 'outraging']):
        categories.append('Sexual Offences')
    if any(word in combined for word in ['hurt', 'grievous', 'injury', 'wound', 'assault']):
        categories.append('Assault/Hurt')
    if any(word in combined for word in ['defamation', 'insult', 'reputation']):
        categories.append('Defamation')
    if any(word in combined for word in ['cheating', 'fraud', 'dishonest']):
        categories.append('Cheating/Fraud')

    # Procedural categories
    if any(word in combined for word in ['arrest', 'warrant', 'custody', 'bail']):
        categories.append('Arrest/Bail')
    if any(word in combined for word in ['investigation', 'inquiry', 'police', 'fir']):
        categories.append('Investigation')
    if any(word in combined for word in ['trial', 'court', 'judge', 'evidence', 'witness']):
        categories.append('Trial/Court')
    if any(word in combined for word in ['appeal', 'revision', 'review']):
        categories.append('Appeals')

    # Punishment related
    if any(word in combined for word in ['punishment', 'sentence', 'imprisonment', 'fine', 'penalty']):
        categories.append('Punishment')

    return categories if categories else ['General']


# ---------------------------------------------------------
# Cleaning & Enhancement
# ---------------------------------------------------------
def normalize_text(text):
    """Clean up spacing, quotes, unicode artifacts"""
    if not text:
        return ''
    text = text.replace('\u201c', '"').replace('\u201d', '"')  # quotes
    text = text.replace('\u2019', "'").replace('\u2018', "'")
    text = text.replace('\u00a0', ' ')  # non-breaking space
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def clean_and_enhance_data(data):
    """Improved cleaner that handles variations in section key formatting and fields."""
    enhanced = OrderedDict()

    # Handle both list and dict formats
    if isinstance(data, list):
        iterable = enumerate(data)
    else:
        iterable = data.items()

    for key, section in iterable:
        # Try to extract section number from either key or inside dict
        section_num = None

        # 1️⃣ Try from 'section_number' field
        raw_num = section.get('section_number') if isinstance(section, dict) else None

        # 2️⃣ Fallback to key, e.g. "Section 807 (Acts)"
        if not raw_num:
            raw_num = str(key)

        # Match e.g. 807, 105-I, 32A
        match = re.search(r'(\d+[A-Za-z\-]*)', str(raw_num))
        section_num = match.group(1) if match else None

        heading = normalize_text(section.get('heading', ''))
        full_text = normalize_text(section.get('full_text') or section.get('text') or '')
        source = section.get('source', 'Unknown')

        # 🩹 Lower threshold to 15 chars so we don’t skip short entries
        if not section_num or len(full_text) < 15:
            continue

        keywords = extract_keywords(heading + " " + full_text)
        categories = categorize_section(heading, full_text, section_num)

        enhanced[str(section_num).zfill(4)] = {
            'section_number': section_num,
            'heading': heading,
            'full_text': full_text,
            'source': source,
            'keywords': keywords,
            'categories': categories,
            'text_length': len(full_text)
        }

    return enhanced



# ---------------------------------------------------------
# Main Pipeline
# ---------------------------------------------------------
def main():
    print("=" * 70)
    print("FINAL DATA CLEANING & ENHANCEMENT")
    print("=" * 70)

    # Load input
    print(f"\n📥 Loading: {INPUT_FILE}")
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"❌ Error: {INPUT_FILE} not found. Run parse_sections.py first!")
        return

    print(f"✅ Loaded {len(data)} raw sections\n")
    print("🧹 Cleaning, normalizing & categorizing sections...")

    enhanced_data = clean_and_enhance_data(data)
    removed = len(data) - len(enhanced_data)

    print(f"\n✨ Cleaning Complete:")
    print(f"   • Original: {len(data)}")
    print(f"   • Cleaned: {len(enhanced_data)}")
    print(f"   • Removed: {removed} (invalid or too short)\n")

    # Save output
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(enhanced_data, f, indent=2, ensure_ascii=False)

    print(f"💾 Saved cleaned data → {OUTPUT_FILE}\n")

    # Statistics
    category_count = {}
    for section in enhanced_data.values():
        for cat in section['categories']:
            category_count[cat] = category_count.get(cat, 0) + 1

    print("=" * 70)
    print("📊 CATEGORY STATS")
    print("=" * 70)
    for cat, count in sorted(category_count.items(), key=lambda x: x[1], reverse=True):
        print(f"   • {cat}: {count} sections")

    # Sample preview
    print("\n🧩 Sample Enhanced Section:")
    first_key, sample = next(iter(enhanced_data.items()))
    print(f"   Section {sample['section_number']}: {sample['heading'][:60]}...")
    print(f"   → Categories: {', '.join(sample['categories'])}")
    print(f"   → Keywords: {', '.join(sample['keywords'][:10])}...")
    print("-" * 70)


if __name__ == "__main__":
    main()
