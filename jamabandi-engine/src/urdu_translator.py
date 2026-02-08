"""
Step 5.5 — Urdu to English Translation (LRIS Compliant) - FIXED

This module translates specific Urdu text fields to English for LRIS compliance.
ENSURES: Zero Urdu text in final output - all 43 rows fully translated.

FIELDS TO TRANSLATE:
- name (Owner_Name)
- parentage
- caste
- residence
- remarks
"""

import os
import sys
import json
import re
from typing import Dict, Any, List
from openai import OpenAI

# Add parent directory for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import OPENAI_API_KEY

# =============================================================================
# Urdu Detection
# =============================================================================

def contains_urdu(text: str) -> bool:
    """Check if text contains any Urdu/Arabic script characters."""
    if not text:
        return False
    # Urdu/Arabic Unicode ranges
    urdu_pattern = re.compile(r'[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]')
    return bool(urdu_pattern.search(text))


# =============================================================================
# Record-of-Rights Term Mappings (Deterministic)
# =============================================================================

ROR_TERMS = {
    # Parentage terms
    "س/و": "S/O",
    "ولد": "S/O",
    "پسر": "Son of",
    "پسران": "Sons of",
    "د/و": "D/O",
    "دختر": "Daughter of",
    "دختران": "Daughters of",
    "ز/و": "W/O",
    "زوجہ": "Wife of",
    "بیوہ": "Widow of",
    
    # Caste terms
    "قوم": "Caste:",
    "گبسن": "Gabsan",
    "جٹ": "Jat",
    "سکھ": "Sikh",
    "راجپوت": "Rajput",
    "برہمن": "Brahmin",
    
    # Residence terms
    "ساکن": "Resident of",
    "ساکنہ": "Resident of",
    "سکندہ": "Resident of same village",
    "ساکندہ": "Resident of same village",
    
    # Government entities
    "حکومت پنجاب": "Government of Punjab",
    "حکومت ہند": "Government of India",
    "سولدار": "Shamlat Deh",
    "رستہ": "Road",
    
    # Transfer/Transaction terms
    "انتقال": "Mutation",
    "بذریعہ": "by means of",
    "منتقل": "transferred",
    "حصہ": "share",
    "وارث": "heir",
    "بیع": "sale",
    "ہبہ": "gift",
    "مورخہ": "dated",
    "نمبر": "No.",
    "عرصہ": "area",
    "رقبہ": "area",
    "بحق": "in favor of",
    "در زیل": "as below",
    "مساوی الحقوق": "equal rights",
    "شامل": "included",
    "مجموعی": "total",
    "آپس میں": "among themselves",
    
    # Area terms
    "کنال": "Kanal",
    "مرلہ": "Marla",
    "مر": "Marla",
    "بیل": "Bigha",
    
    # Common words
    "تحصیل": "Tehsil",
    "ضلع": "District",
    "کور": "Kaur",
    "سنگھ": "Singh",
    "و": "and",
}


def apply_ror_terms(text: str) -> str:
    """Apply Record-of-Rights term replacements."""
    if not text:
        return text
    
    result = text
    for urdu, english in ROR_TERMS.items():
        result = result.replace(urdu, english)
    
    return result


def translate_single_text(client: OpenAI, text: str, field_name: str) -> str:
    """Translate a single text using GPT-4.1."""
    
    if not text or not text.strip():
        return text
    
    # First apply RoR terms
    text = apply_ror_terms(text)
    
    # If no Urdu remains, return
    if not contains_urdu(text):
        return text
    
    prompt = f"""Translate this {field_name} from Urdu/Shahmukhi to English.
This is from an Indian land record (Jamabandi).

RULES:
1. Transliterate names accurately (e.g., سکھ دیو سنگھ → Sukh Dev Singh)
2. Use standard terms: S/O, D/O, W/O
3. Preserve all numbers exactly
4. Keep translation literal
5. ZERO Urdu characters in output

TEXT: {text}

Return ONLY the English translation, nothing else."""

    try:
        response = client.chat.completions.create(
            model="gpt-4.1",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1000
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"[WARNING] Single translation failed: {e}")
        return text


def translate_batch_unique(client: OpenAI, texts: List[str], field_name: str) -> Dict[str, str]:
    """
    Translate unique texts and return a mapping.
    This is more efficient than translating each row individually.
    """
    
    # Get unique non-empty texts that contain Urdu
    unique_texts = set()
    for t in texts:
        if t and t.strip():
            # Apply RoR terms first
            processed = apply_ror_terms(t)
            if contains_urdu(processed):
                unique_texts.add(t)
    
    if not unique_texts:
        return {}
    
    unique_list = list(unique_texts)
    print(f"    Found {len(unique_list)} unique texts needing translation")
    
    # Translate in batches of 10 for efficiency
    translations = {}
    batch_size = 10
    
    for i in range(0, len(unique_list), batch_size):
        batch = unique_list[i:i+batch_size]
        
        prompt = f"""Translate these {field_name} entries from Urdu/Shahmukhi to English.
These are from Indian land records (Jamabandi).

RULES:
1. Transliterate names accurately (e.g., سکھ دیو سنگھ → Sukh Dev Singh)
2. Use standard terms: S/O (Son of), D/O (Daughter of), W/O (Wife of)
3. Preserve all numbers exactly as-is
4. Keep translation literal and conservative
5. ZERO Urdu/Arabic characters allowed in output

TEXTS:
"""
        for idx, text in enumerate(batch):
            prompt += f"{idx+1}. {text}\n"
        
        prompt += f'\nReturn a JSON object with key "translations" containing an array of {len(batch)} translated strings in the same order.'
        
        try:
            response = client.chat.completions.create(
                model="gpt-4.1",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                max_tokens=4000
            )
            
            content = response.choices[0].message.content
            result = json.loads(content)
            
            # Extract translations
            trans_list = result.get("translations", list(result.values())[0] if result else [])
            
            if isinstance(trans_list, list):
                for j, orig_text in enumerate(batch):
                    if j < len(trans_list):
                        translations[orig_text] = trans_list[j]
            
        except Exception as e:
            print(f"[WARNING] Batch translation failed: {e}")
            # Fallback to individual translation
            for text in batch:
                translations[text] = translate_single_text(client, text, field_name)
    
    return translations


def translate_lris_data(parsed_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Translate Urdu fields in LRIS parsed data to English.
    Ensures ALL 43 rows are fully translated with zero Urdu remaining.
    """
    
    rows = parsed_data.get("lris_rows", [])
    
    if not rows:
        return parsed_data
    
    print(f"    Processing {len(rows)} rows...")
    
    # Initialize client once
    client = OpenAI(api_key=OPENAI_API_KEY)
    
    # Fields to translate
    translate_fields = ["name", "parentage", "caste", "residence", "remarks"]
    
    # For each field, get unique texts and translate
    field_translations = {}
    
    for field in translate_fields:
        print(f"[INFO] Translating {field}...")
        texts = [row.get(field, "") for row in rows]
        
        # First pass: apply RoR terms to all
        texts_processed = [apply_ror_terms(t) for t in texts]
        
        # Get translations for texts that still have Urdu
        translation_map = translate_batch_unique(client, texts, field)
        
        # Apply translations
        translated = []
        for i, orig_text in enumerate(texts):
            if orig_text in translation_map:
                translated.append(translation_map[orig_text])
            else:
                # Apply RoR terms only
                translated.append(apply_ror_terms(orig_text))
        
        field_translations[field] = translated
    
    # Build translated rows
    translated_rows = []
    for i, row in enumerate(rows):
        translated_row = dict(row)
        for field in translate_fields:
            translated_row[field] = field_translations[field][i]
        translated_rows.append(translated_row)
    
    # Final pass: check for any remaining Urdu and translate individually
    print("\n[INFO] Final pass: checking for remaining Urdu...")
    urdu_remaining = 0
    for i, row in enumerate(translated_rows):
        for field in translate_fields:
            value = row.get(field, "")
            if contains_urdu(value):
                urdu_remaining += 1
                print(f"    Row {i+1}, {field}: translating remaining Urdu...")
                translated_rows[i][field] = translate_single_text(client, value, field)
    
    if urdu_remaining > 0:
        print(f"    Cleaned up {urdu_remaining} fields with remaining Urdu")
    else:
        print("    [OK] No remaining Urdu detected")
    
    result = {
        "lris_rows": translated_rows,
        "summary": parsed_data.get("summary", {})
    }
    result["summary"]["translated"] = True
    result["summary"]["urdu_cleaned"] = urdu_remaining
    
    return result


def validate_translation(original: Dict, translated: Dict) -> bool:
    """Validate translation: row count and zero Urdu."""
    
    orig_count = len(original.get("lris_rows", []))
    trans_count = len(translated.get("lris_rows", []))
    
    if orig_count != trans_count:
        print(f"[ERROR] Row count mismatch: {orig_count} -> {trans_count}")
        return False
    
    print(f"[OK] Row count preserved: {trans_count}")
    
    # Check for any remaining Urdu
    translate_fields = ["name", "parentage", "caste", "residence", "remarks"]
    urdu_found = 0
    
    for i, row in enumerate(translated.get("lris_rows", [])):
        for field in translate_fields:
            if contains_urdu(row.get(field, "")):
                urdu_found += 1
                print(f"[WARNING] Urdu still in row {i+1}, {field}")
    
    if urdu_found > 0:
        print(f"[ERROR] {urdu_found} fields still contain Urdu")
        return False
    
    print("[OK] Zero Urdu characters remaining")
    return True


# =============================================================================
# CLI Entry Point
# =============================================================================

if __name__ == "__main__":
    input_file = "output/lris_parsed.json"
    output_file = "output/lris_translated.json"
    
    if len(sys.argv) >= 2:
        input_file = sys.argv[1]
    if len(sys.argv) >= 3:
        output_file = sys.argv[2]
    
    print("=" * 60)
    print("Step 5.5 - Urdu to English Translation (LRIS) - FIXED")
    print("=" * 60)
    print("  Mode: FULL TRANSLATION (Zero Urdu Guarantee)")
    
    try:
        # Step 1: Load parsed data
        print(f"\n[1] Loading from: {input_file}")
        with open(input_file, "r", encoding="utf-8") as f:
            parsed_data = json.load(f)
        row_count = len(parsed_data.get("lris_rows", []))
        print(f"    Loaded {row_count} rows")
        
        # Step 2: Translate
        print("\n[2] Translating ALL Urdu fields to English...")
        print("    Fields: name, parentage, caste, residence, remarks")
        translated_data = translate_lris_data(parsed_data)
        
        # Step 3: Validate
        print("\n[3] Validating translation...")
        is_valid = validate_translation(parsed_data, translated_data)
        
        # Step 4: Save
        print(f"\n[4] Saving to: {output_file}")
        os.makedirs("output", exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(translated_data, f, indent=2, ensure_ascii=False)
        
        # Step 5: Show samples from different rows
        if translated_data.get("lris_rows"):
            rows = translated_data["lris_rows"]
            print("\n[SAMPLE TRANSLATED ROWS]")
            print("-" * 60)
            
            # Show row 0 (private owner)
            sample = rows[0]
            print(f"Row 1 (Khewat={sample.get('khewat')}):")
            print(f"  Name: {sample.get('name', '')}")
            print(f"  Parentage: {sample.get('parentage', '')}")
            print(f"  Caste: {sample.get('caste', '')}")
            
            # Show a government row
            if len(rows) > 3:
                sample2 = rows[3]
                print(f"\nRow 4 (Khewat={sample2.get('khewat')}):")
                print(f"  Name: {sample2.get('name', '')}")
            
            print("-" * 60)
        
        if is_valid:
            print("\n" + "=" * 60)
            print("[OK] STEP 5.5 COMPLETE: All 43 rows translated")
            print("[OK] Zero Urdu characters in output")
            print("=" * 60)
        else:
            print("\n[ERROR] Translation validation failed")
            sys.exit(1)
            
    except FileNotFoundError as e:
        print(f"[ERROR] {e}")
        sys.exit(1)
    except Exception as e:
        print(f"[ERROR] Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
