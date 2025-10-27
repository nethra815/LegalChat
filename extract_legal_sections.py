import pdfplumber
import os
import json
import re
from pathlib import Path

# === Configuration ===
DATA_FOLDER = "data"  
OUTPUT_FILE = "extracted_laws.json"

# === Helper Functions ===

def clean_text(text):
    """Remove headers, footers, page numbers and clean whitespace"""
    if not text:
        return ""
    
    # Remove common headers/footers patterns
    # Pattern 1: Page numbers (standalone numbers)
    text = re.sub(r'^\s*\d{1,4}\s*$', '', text, flags=re.MULTILINE)
    
    # Pattern 2: Common footer text
    text = re.sub(r'(?i)page \d+ of \d+', '', text)
    
    # Pattern 3: Repeated dashes or underscores (separator lines)
    text = re.sub(r'^[\-_]{3,}$', '', text, flags=re.MULTILINE)
    
    # Fix hyphenated words split across lines
    # "exam-\nple" -> "example"
    text = re.sub(r'(\w+)-\s*\n\s*(\w+)', r'\1\2', text)
    
    # Normalize whitespace
    text = re.sub(r'\s+', ' ', text)  # Multiple spaces to single space
    text = re.sub(r'\n{3,}', '\n\n', text)  # Max 2 newlines
    
    return text.strip()

def extract_from_pdf(pdf_path):
    """Extract text from PDF using pdfplumber with proper handling"""
    print(f"   Processing: {os.path.basename(pdf_path)}")
    
    extracted_text = ""
    page_count = 0
    
    try:
        with pdfplumber.open(pdf_path) as pdf:
            total_pages = len(pdf.pages)
            print(f"     Total pages: {total_pages}")
            
            for page_num, page in enumerate(pdf.pages, 1):
                # Extract text with layout preservation
                page_text = page.extract_text(layout=True, x_tolerance=2, y_tolerance=2)
                
                if page_text:
                    # Clean the page text
                    cleaned_page = clean_text(page_text)
                    extracted_text += cleaned_page + "\n\n"
                    page_count += 1
                
                # Progress indicator every 50 pages
                if page_num % 50 == 0:
                    print(f"     Progress: {page_num}/{total_pages} pages")
            
            print(f"     Extracted {page_count} pages successfully")
    
    except Exception as e:
        print(f"      Error: {str(e)}")
        return None
    
    return extracted_text

def identify_act_name(filename, text_preview):
    """Try to identify which act this is from filename and content"""
    filename_lower = filename.lower()
    
    # Common act identifiers
    act_mapping = {
        'ipc': 'Indian Penal Code, 1860',
        'penal': 'Indian Penal Code, 1860',
        'crpc': 'Code of Criminal Procedure, 1973',
        'criminal procedure': 'Code of Criminal Procedure, 1973',
        'evidence': 'Indian Evidence Act, 1872',
        'contract': 'Indian Contract Act, 1872',
        'companies': 'Companies Act, 2013',
        'gst': 'Goods and Services Tax Act, 2017',
        'income tax': 'Income Tax Act, 1961',
        'constitution': 'Constitution of India, 1950'
    }
    
    # Check filename
    for key, act_name in act_mapping.items():
        if key in filename_lower:
            return act_name
    
    # Check text preview
    text_lower = text_preview[:500].lower()
    for key, act_name in act_mapping.items():
        if key in text_lower:
            return act_name
    
    # Default: use filename
    return filename.replace('.pdf', '').replace('_', ' ').title()

# === Main Extraction Process ===

def main():
    print("=" * 60)
    print("  LEGAL DOCUMENT TEXT EXTRACTION")
    print("=" * 60)
    
    # Check if data folder exists
    if not os.path.exists(DATA_FOLDER):
        print(f"\n Error: '{DATA_FOLDER}' folder not found!")
        print(f" Create a '{DATA_FOLDER}' folder and add your PDF files there.")
        return
    
    # Find all PDF files
    pdf_files = [f for f in os.listdir(DATA_FOLDER) if f.endswith('.pdf')]
    
    if not pdf_files:
        print(f"\n No PDF files found in '{DATA_FOLDER}' folder!")
        print(" Add some PDF files and run again.")
        return
    
    print(f"\n Found {len(pdf_files)} PDF file(s) to process:\n")
    for idx, pdf in enumerate(pdf_files, 1):
        print(f"   {idx}. {pdf}")
    
    print("\n" + "-" * 60)
    print("Starting extraction...\n")
    
    # Dictionary to store all extracted data
    extracted_data = {}
    successful = 0
    failed = 0
    
    # Process each PDF
    for idx, filename in enumerate(pdf_files, 1):
        print(f"\n[{idx}/{len(pdf_files)}]")
        file_path = os.path.join(DATA_FOLDER, filename)
        
        # Extract text
        text = extract_from_pdf(file_path)
        
        if text and len(text.strip()) > 100:  # At least 100 characters
            # Identify act name
            act_name = identify_act_name(filename, text)
            
            extracted_data[filename] = {
                "act_name": act_name,
                "text": text.strip(),
                "filename": filename,
                "char_count": len(text),
                "word_count": len(text.split())
            }
            successful += 1
            print(f"     Saved as: {act_name}")
        else:
            failed += 1
            print(f"      Extraction failed or text too short")
    
    # Save to JSON
    print("\n" + "-" * 60)
    print(" Saving extracted data to JSON\n")
    
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(extracted_data, f, indent=2, ensure_ascii=False)
    
    # Summary
    print("=" * 60)
    print("EXTRACTION COMPLETE")
    print("=" * 60)
    print(f"\n Summary:")
    print(f"  Successfully extracted: {successful} file(s)")
    print(f"  Failed: {failed} file(s)")
    print(f"  Output file: {OUTPUT_FILE}")
    
    if successful > 0:
        print(f"\n Statistics:")
        total_chars = sum(d["char_count"] for d in extracted_data.values())
        total_words = sum(d["word_count"] for d in extracted_data.values())
        print(f"   • Total characters: {total_chars:,}")
        print(f"   • Total words: {total_words:,}")
        print(f"   • Average words per document: {total_words//successful:,}")
    
    print("-" * 60)

if __name__ == "__main__":
    main()