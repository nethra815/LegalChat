import re
import json

def parse_sections_from_text(text):
    # Regex pattern to match section headers (Section, Sec., or S.)
    section_pattern = re.compile(
        r'(?:Section|Sec\.?|S\.)\s*(\d+[A-Za-z\-]*)[\.:]?\s*(.*?)(?=(?:Section|Sec\.?|S\.)\s*\d+[A-Za-z\-]*[\.:]|$)',
        re.DOTALL | re.IGNORECASE
    )

    sections = {}

    for match in section_pattern.finditer(text):
        section_number = match.group(1).strip()
        section_content = match.group(2).strip()

        # Extract heading (usually first sentence or first line)
        heading = section_content.split('\n')[0].split('.')[0].strip()

        sections[section_number] = section_content.strip()

    return sections

# Main execution
if __name__ == "__main__":
    # Load the extracted JSON file
    try:
        with open("extracted_laws.json", "r", encoding="utf-8") as f:
            extracted_data = json.load(f)
    except FileNotFoundError:
        print("Error: extracted_laws.json not found. Run extract_legal_sections.py first.")
        exit(1)

    # Parse sections for each act
    parsed_data = {}
    for act_file, act_data in extracted_data.items():
        act_name = act_data["act_name"]
        text = act_data["text"]
        
        sections = parse_sections_from_text(text)
        
        parsed_data[act_name] = {
            "filename": act_file,
            "section_count": len(sections),
            "sections": sections
        }

    # Save to JSON
    with open("parsed_sections.json", "w", encoding="utf-8") as f:
        json.dump(parsed_data, f, ensure_ascii=False, indent=2)

    print(f"✅ Parsed sections from {len(parsed_data)} acts and saved to parsed_sections.json")