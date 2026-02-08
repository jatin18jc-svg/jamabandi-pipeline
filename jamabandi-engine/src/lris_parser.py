"""
Step 5 — Parsing & Structuring (LRIS-Compliant, Deterministic)

This module performs deterministic parsing of extracted Jamabandi data
to conform to the LRIS Excel schema.

NO AI/Vision API calls - purely rule-based parsing.

Responsibilities:
1. Parse owner_text into LRIS sub-fields:
   - Name, Parentage, Caste, Residence, Remarks
2. Explode khasra_text into individual rows per plot
3. Maintain khata-based farmer linkage
4. Output LRIS-aligned JSON for Step 6
"""

import os
import sys
import json
import re
from typing import List, Dict, Any, Optional, Tuple

# Add parent directory for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# =============================================================================
# LRIS Term Mappings (from LRIS Specification Document)
# =============================================================================

# Parentage markers (S/O, D/O, W/O patterns)
PARENTAGE_MARKERS = {
    # Urdu patterns
    "س/و": "S/O",      # son of
    "ولد": "S/O",      # son of (walad)
    "پسر": "S/O",      # son of (pisar)
    "پسران": "S/O",    # sons of (pisaran)
    "د/و": "D/O",      # daughter of
    "دختر": "D/O",     # daughter of (dukhtar)
    "دختران": "D/O",   # daughters of (dukhtaran)
    "ز/و": "W/O",      # wife of
    "زوجہ": "W/O",     # wife of (zoja)
    "بیوہ": "Widow/O", # widow of (byuh)
}

# Caste marker
CASTE_MARKERS = ["قوم", "کوم", "kaum"]  # qaum/kaum = caste

# Residence markers
RESIDENCE_MARKERS = {
    "ساکن": "Resident",           # sakin = resident
    "ساکنہ": "Resident",          # sakina = resident (female)
    "سکندہ": "Same Village",      # sakindeh = same village
    "ساکندہ": "Same Village",     # alternate spelling
}

# Transaction/Transfer markers (these go to Remarks)
TRANSFER_MARKERS = [
    "انتقال", "بذریعہ", "منتقل", "حصہ", "وارث", "بیع", "ہبہ", "مورخہ"
]

# Government entity patterns
GOVT_PATTERNS = ["حکومت", "سولدار", "رستہ"]


def parse_owner_text(owner_text: str) -> Dict[str, str]:
    """
    Parse owner_text into LRIS sub-fields.
    
    Args:
        owner_text: Raw Urdu text from Column 5
        
    Returns:
        dict with keys: name, parentage, caste, residence, remarks
    """
    
    result = {
        "name": "",
        "parentage": "",
        "caste": "",
        "residence": "",
        "remarks": ""
    }
    
    if not owner_text or not owner_text.strip():
        return result
    
    text = owner_text.strip()
    
    # Check if this is a government entity (simpler parsing)
    is_govt = any(marker in text for marker in GOVT_PATTERNS)
    if is_govt:
        result["name"] = text
        return result
    
    # Split by transfer markers - everything after is remarks
    remarks_parts = []
    main_text = text
    
    for marker in TRANSFER_MARKERS:
        if marker in main_text:
            idx = main_text.find(marker)
            remarks_parts.append(main_text[idx:])
            main_text = main_text[:idx].strip()
            break
    
    if remarks_parts:
        result["remarks"] = " ".join(remarks_parts).strip()
    
    # Parse main_text for name, parentage, caste, residence
    remaining = main_text
    
    # 1. Extract parentage
    parentage_found = False
    for marker, ptype in PARENTAGE_MARKERS.items():
        if marker in remaining:
            parts = remaining.split(marker, 1)
            if len(parts) == 2:
                result["name"] = parts[0].strip()
                after_marker = parts[1].strip()
                
                # Find where parentage ends (at caste or residence marker)
                parentage_end = len(after_marker)
                
                for cm in CASTE_MARKERS:
                    if cm in after_marker:
                        idx = after_marker.find(cm)
                        parentage_end = min(parentage_end, idx)
                
                for rm in RESIDENCE_MARKERS.keys():
                    if rm in after_marker:
                        idx = after_marker.find(rm)
                        parentage_end = min(parentage_end, idx)
                
                result["parentage"] = f"{ptype} {after_marker[:parentage_end].strip()}"
                remaining = after_marker[parentage_end:].strip()
                parentage_found = True
                break
    
    if not parentage_found:
        # No parentage marker found, first segment is name
        # Try to find caste or residence marker
        for cm in CASTE_MARKERS:
            if cm in remaining:
                idx = remaining.find(cm)
                result["name"] = remaining[:idx].strip()
                remaining = remaining[idx:].strip()
                break
        else:
            for rm in RESIDENCE_MARKERS.keys():
                if rm in remaining:
                    idx = remaining.find(rm)
                    result["name"] = remaining[:idx].strip()
                    remaining = remaining[idx:].strip()
                    break
            else:
                result["name"] = remaining
                remaining = ""
    
    # 2. Extract caste
    for cm in CASTE_MARKERS:
        if cm in remaining:
            parts = remaining.split(cm, 1)
            if len(parts) == 2:
                after_caste = parts[1].strip()
                # Caste ends at residence marker
                caste_end = len(after_caste)
                for rm in RESIDENCE_MARKERS.keys():
                    if rm in after_caste:
                        idx = after_caste.find(rm)
                        caste_end = min(caste_end, idx)
                
                result["caste"] = after_caste[:caste_end].strip()
                remaining = after_caste[caste_end:].strip()
                break
    
    # 3. Extract residence
    for rm, rtype in RESIDENCE_MARKERS.items():
        if rm in remaining:
            parts = remaining.split(rm, 1)
            if len(parts) == 2:
                result["residence"] = f"{rtype}: {parts[1].strip()}"
                remaining = ""
                break
    
    return result


def parse_khasra_text(khasra_text: str) -> List[Dict[str, Any]]:
    """
    Parse khasra_text and explode into individual khasra entries.
    
    Args:
        khasra_text: Raw text from Column 7 (may contain multiple khasra numbers)
        
    Returns:
        List of dicts, each with: khasra_number, area (if present)
    """
    
    khasra_entries = []
    
    if not khasra_text or not khasra_text.strip():
        return khasra_entries
    
    # Split by newlines
    lines = khasra_text.strip().split('\n')
    
    # Pattern for area measurements
    area_pattern = re.compile(r'[\d.]+\s*(مر|بیل|کنال|مرلہ)')
    
    current_khasra = None
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # Check if this is an area measurement
        if area_pattern.search(line):
            # This is area info, associate with current khasra or skip
            continue
        
        # Check if this is a pure number
        try:
            num = int(line)
            # This is a khasra number
            khasra_entries.append({
                "khasra_number": str(num),
                "area": ""  # Area will be in adjacent lines if present
            })
            current_khasra = len(khasra_entries) - 1
        except ValueError:
            # Not a pure number, might be khasra with suffix or area
            # Try to extract leading number
            match = re.match(r'^(\d+)', line)
            if match:
                khasra_entries.append({
                    "khasra_number": match.group(1),
                    "area": line[match.end():].strip() if len(line) > match.end() else ""
                })
    
    return khasra_entries


def explode_to_lris_rows(verified_row: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Explode a single verified row into multiple LRIS-aligned rows.
    
    Each khasra number becomes a separate row, linked to the same farmer.
    
    Args:
        verified_row: Single row from verified_result.json
        
    Returns:
        List of LRIS-aligned rows (one per khasra)
    """
    
    lris_rows = []
    
    # Parse owner_text
    owner_fields = parse_owner_text(verified_row.get("owner_text", ""))
    
    # Parse khasra_text
    khasra_entries = parse_khasra_text(verified_row.get("khasra_text", ""))
    
    # If no khasra entries found, create single row with empty khasra
    if not khasra_entries:
        khasra_entries = [{"khasra_number": "", "area": ""}]
    
    # Create one LRIS row per khasra entry
    for khasra in khasra_entries:
        lris_row = {
            # Column 1-2: Khewat/Khata
            "khewat": verified_row.get("khewat", ""),
            "khata": verified_row.get("khata", ""),
            
            # Column 5 parsed sub-fields
            "name": owner_fields["name"],
            "parentage": owner_fields["parentage"],
            "caste": owner_fields["caste"],
            "residence": owner_fields["residence"],
            "remarks": owner_fields["remarks"],
            
            # Column 7: Individual khasra
            "khasra_number": khasra["khasra_number"],
            "khasra_area": khasra["area"],
            
            # Original fields preserved
            "owner_text_original": verified_row.get("owner_text", ""),
            "khasra_text_original": verified_row.get("khasra_text", ""),
            
            # Metadata
            "source_row_index": verified_row.get("row_index", 0),
            "confidence": verified_row.get("confidence", 0),
            "Verification_Status": verified_row.get("Verification_Status", "MANUAL")
        }
        lris_rows.append(lris_row)
    
    return lris_rows


def parse_verified_result(verified: Dict[str, Any]) -> Dict[str, Any]:
    """
    Parse all rows from verified_result.json into LRIS format.
    
    Args:
        verified: Full verified result from Step 4
        
    Returns:
        LRIS-aligned structure ready for Step 6
    """
    
    all_lris_rows = []
    
    for row in verified.get("rows", []):
        exploded = explode_to_lris_rows(row)
        all_lris_rows.extend(exploded)
    
    result = {
        "lris_rows": all_lris_rows,
        "summary": {
            "source_rows": len(verified.get("rows", [])),
            "exploded_rows": len(all_lris_rows),
            "schema_version": "LRIS_v1"
        }
    }
    
    return result


def validate_lris_output(parsed: Dict[str, Any]) -> bool:
    """
    Validate that parsed output conforms to LRIS schema.
    """
    
    if "lris_rows" not in parsed:
        print("[ERROR] Missing 'lris_rows' field")
        return False
    
    required_fields = [
        "khewat", "khata", "name", "parentage", "caste", 
        "residence", "remarks", "khasra_number", "Verification_Status"
    ]
    
    for i, row in enumerate(parsed["lris_rows"]):
        for field in required_fields:
            if field not in row:
                print(f"[ERROR] Row {i+1} missing LRIS field: {field}")
                return False
    
    print("[OK] LRIS schema validation passed")
    return True


def print_lris_summary(parsed: Dict[str, Any]):
    """Print LRIS parsing summary (ASCII-safe for Windows console)."""
    summary = parsed.get("summary", {})
    rows = parsed.get("lris_rows", [])
    
    print()
    print("=" * 60)
    print("LRIS PARSING RESULT")
    print("=" * 60)
    print(f"  Source Rows:    {summary.get('source_rows', 'N/A')}")
    print(f"  Exploded Rows:  {summary.get('exploded_rows', 'N/A')}")
    print(f"  Schema Version: {summary.get('schema_version', 'N/A')}")
    print()
    
    # Show first few rows (ASCII-safe fields only)
    for i, row in enumerate(rows[:5]):
        print(f"  [{i+1}] Khewat={row.get('khewat')}, Khata={row.get('khata')}, Khasra={row.get('khasra_number')}, Status={row.get('Verification_Status')}")
    
    if len(rows) > 5:
        print(f"  ... and {len(rows) - 5} more rows")
    
    print("=" * 60)


# =============================================================================
# CLI Entry Point for Testing
# =============================================================================

if __name__ == "__main__":
    input_file = "output/verified_result.json"
    output_file = "output/lris_parsed.json"
    
    if len(sys.argv) >= 2:
        input_file = sys.argv[1]
    
    print("=" * 60)
    print("Step 5 - Parsing & Structuring (LRIS-Compliant)")
    print("=" * 60)
    print("  Mode: DETERMINISTIC (No AI calls)")
    
    try:
        # Step 1: Load verified result from Step 4
        print(f"\n[1] Loading from: {input_file}")
        with open(input_file, "r", encoding="utf-8") as f:
            verified = json.load(f)
        print(f"    Loaded {len(verified.get('rows', []))} source rows")
        
        # Step 2: Parse to LRIS format
        print("\n[2] Parsing to LRIS format...")
        print("    - Splitting owner_text -> Name, Parentage, Caste, Residence, Remarks")
        print("    - Exploding khasra_text -> individual rows per plot")
        parsed = parse_verified_result(verified)
        print(f"    Exploded to {len(parsed.get('lris_rows', []))} LRIS rows")
        
        # Step 3: Validate
        print("\n[3] Validating LRIS schema...")
        is_valid = validate_lris_output(parsed)
        
        # Step 4: Summary
        print_lris_summary(parsed)
        
        # Step 5: Save to file
        print(f"\n[5] Saving to: {output_file}")
        os.makedirs("output", exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(parsed, f, indent=2, ensure_ascii=False)
        
        if is_valid:
            print("\n" + "=" * 60)
            print("[OK] STEP 5 COMPLETE: LRIS parsing done")
            print("=" * 60)
        else:
            print("\n[WARNING] Parsing completed with validation warnings")
            sys.exit(1)
            
    except FileNotFoundError as e:
        print(f"[ERROR] {e}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"[ERROR] Invalid JSON: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"[ERROR] Unexpected error: {e}")
        sys.exit(1)
