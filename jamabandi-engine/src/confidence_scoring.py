"""
Step 4 — Check Extraction Confidence (LRIS-Governed)

This module implements verification routing logic for LRIS ingestion.

LRIS Compliance Rules:
- LRIS does NOT consume raw confidence scores
- Requires explicit Verification_Status flag per record
- Threshold: confidence >= 0.80 → AUTO, else MANUAL

This step:
- Preserves all extracted fields unchanged
- Adds Verification_Status to each row
- Does NOT modify owner_text or khasra_text
- Does NOT merge or split rows

Output is consumed by Step 5 (Deterministic Parsing) and Step 6 (LRIS Excel Generation).
"""

import os
import sys
import json

# Add parent directory for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import CONFIDENCE_AUTO

# LRIS Verification Threshold
LRIS_AUTO_THRESHOLD = 0.80


def assign_verification_status(extraction: dict) -> dict:
    """
    Assign LRIS-compliant Verification_Status to each extracted row.
    
    LRIS Rules:
    - confidence >= 0.80 → Verification_Status = "AUTO"
    - confidence < 0.80 → Verification_Status = "MANUAL"
    
    Args:
        extraction: Result from extract_fields() with 'rows' array
        
    Returns:
        dict with same structure, each row now has Verification_Status
    """
    
    if "rows" not in extraction:
        raise ValueError("Extraction missing 'rows' field")
    
    verified_rows = []
    auto_count = 0
    manual_count = 0
    
    for row in extraction["rows"]:
        # Create copy to avoid mutation
        verified_row = dict(row)
        
        # Get confidence (default to 0 if missing)
        confidence = row.get("confidence", 0)
        
        # Apply LRIS verification threshold
        if confidence >= LRIS_AUTO_THRESHOLD:
            verified_row["Verification_Status"] = "AUTO"
            auto_count += 1
        else:
            verified_row["Verification_Status"] = "MANUAL"
            manual_count += 1
        
        verified_rows.append(verified_row)
    
    result = {
        "rows": verified_rows,
        "summary": {
            "total_rows": len(verified_rows),
            "auto_count": auto_count,
            "manual_count": manual_count,
            "threshold": LRIS_AUTO_THRESHOLD
        }
    }
    
    return result


def validate_verified_output(verified: dict) -> bool:
    """
    Validate that verification output is LRIS-compliant.
    
    Args:
        verified: Result from assign_verification_status()
        
    Returns:
        True if valid for LRIS ingestion
    """
    
    if "rows" not in verified:
        print("[ERROR] Missing 'rows' field")
        return False
    
    required_fields = ["row_index", "khewat", "khata", "owner_text", 
                       "khasra_text", "confidence", "Verification_Status"]
    
    for i, row in enumerate(verified["rows"]):
        for field in required_fields:
            if field not in row:
                print(f"[ERROR] Row {i+1} missing field: {field}")
                return False
        
        # Validate Verification_Status is valid
        status = row.get("Verification_Status")
        if status not in ["AUTO", "MANUAL"]:
            print(f"[ERROR] Row {i+1} has invalid Verification_Status: {status}")
            return False
    
    print("[OK] LRIS verification validation passed")
    return True


def print_verification_summary(verified: dict):
    """Print verification routing summary."""
    summary = verified.get("summary", {})
    
    print()
    print("=" * 60)
    print("LRIS VERIFICATION ROUTING RESULT")
    print("=" * 60)
    print(f"  Total Rows:    {summary.get('total_rows', 'N/A')}")
    print(f"  AUTO (>=0.80): {summary.get('auto_count', 'N/A')}")
    print(f"  MANUAL (<0.80):{summary.get('manual_count', 'N/A')}")
    print(f"  Threshold:     {summary.get('threshold', 'N/A')}")
    print()
    
    for row in verified.get("rows", []):
        print(f"  Row {row.get('row_index')}: confidence={row.get('confidence')} -> {row.get('Verification_Status')}")
    
    print("=" * 60)


# =============================================================================
# CLI Entry Point for Testing
# =============================================================================

if __name__ == "__main__":
    # Default to reading from Step 3 output
    input_file = "output/extraction_result.json"
    output_file = "output/verified_result.json"
    
    if len(sys.argv) >= 2:
        input_file = sys.argv[1]
    
    print("=" * 60)
    print("Step 4 - Check Extraction Confidence (LRIS-Governed)")
    print("=" * 60)
    
    try:
        # Step 1: Load extraction result from Step 3
        print(f"\n[1] Loading extraction from: {input_file}")
        with open(input_file, "r", encoding="utf-8") as f:
            extraction = json.load(f)
        print(f"    Loaded {len(extraction.get('rows', []))} rows")
        
        # Step 2: Assign verification status
        print("\n[2] Applying LRIS verification routing...")
        print(f"    Threshold: confidence >= {LRIS_AUTO_THRESHOLD} -> AUTO")
        verified = assign_verification_status(extraction)
        
        # Step 3: Validate
        print("\n[3] Validating output for LRIS compliance...")
        is_valid = validate_verified_output(verified)
        
        # Step 4: Print summary
        print_verification_summary(verified)
        
        # Step 5: Save to file
        print(f"\n[5] Saving to: {output_file}")
        os.makedirs("output", exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(verified, f, indent=2, ensure_ascii=False)
        
        if is_valid:
            print("\n" + "=" * 60)
            print("[OK] STEP 4 COMPLETE: Verification status assigned")
            print("=" * 60)
        else:
            print("\n[WARNING] Verification completed with warnings")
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
