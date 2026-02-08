"""
Step 6 — LRIS Excel Export (Final Output Generation)

This module converts the parsed LRIS JSON into the final Excel file
that conforms EXACTLY to the LRIS specification.

NO AI / Vision / LLM calls - purely deterministic transformation.

Input: output/lris_parsed.json
Output: output/LRIS_output.xlsx

LRIS Column Order (EXACT):
1. Village_Code
2. Village_Name
3. Khewat_No
4. Khata_No
5. Owner_Name
6. Parentage
7. Caste
8. Residence
9. Ownership_Type
10. Khasra_No
11. Verification_Status
12. Remarks
"""

import os
import sys
import json
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, Alignment
from openpyxl.utils import get_column_letter

# Add parent directory for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# LRIS Column Names (EXACT ORDER - CASE SENSITIVE)
LRIS_COLUMNS = [
    "Village_Code",
    "Village_Name", 
    "Khewat_No",
    "Khata_No",
    "Owner_Name",
    "Parentage",
    "Caste",
    "Residence",
    "Ownership_Type",
    "Khasra_No",
    "Verification_Status",
    "Remarks"
]

# Government entity patterns for Ownership_Type derivation
GOVT_PATTERNS = ["حکومت", "سولدار", "رستہ", "govt", "sarkar", "road", "government"]


def derive_ownership_type(name: str) -> str:
    """
    Derive Ownership_Type from owner name using deterministic rules.
    
    Args:
        name: Owner name from parsed data
        
    Returns:
        "Government" or "Private"
    """
    if not name:
        return "Private"
    
    name_lower = name.lower()
    
    for pattern in GOVT_PATTERNS:
        if pattern in name or pattern in name_lower:
            return "Government"
    
    return "Private"


def transform_to_lris_format(parsed_data: dict) -> pd.DataFrame:
    """
    Transform parsed JSON to LRIS DataFrame format.
    
    Args:
        parsed_data: Data from lris_parsed.json
        
    Returns:
        DataFrame with exact LRIS columns
    """
    
    rows = parsed_data.get("lris_rows", [])
    
    lris_records = []
    
    for row in rows:
        # Map parsed fields to LRIS columns
        lris_record = {
            "Village_Code": "PLACEHOLDER",  # Static placeholder
            "Village_Name": "PLACEHOLDER",  # Static placeholder
            "Khewat_No": row.get("khewat", ""),
            "Khata_No": row.get("khata", ""),
            "Owner_Name": row.get("name", ""),
            "Parentage": row.get("parentage", ""),
            "Caste": row.get("caste", ""),
            "Residence": row.get("residence", ""),
            "Ownership_Type": derive_ownership_type(row.get("name", "")),
            "Khasra_No": row.get("khasra_number", ""),
            "Verification_Status": row.get("Verification_Status", "MANUAL"),
            "Remarks": row.get("remarks", "")
        }
        lris_records.append(lris_record)
    
    # Create DataFrame with exact column order
    df = pd.DataFrame(lris_records, columns=LRIS_COLUMNS)
    
    return df


def apply_excel_formatting(filepath: str):
    """
    Apply LRIS formatting to the Excel file.
    
    - Bold header row
    - Auto-adjust column widths
    """
    
    wb = load_workbook(filepath)
    ws = wb.active
    
    # Bold header row
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal='center')
    
    # Auto-adjust column widths (limited to reasonable max)
    for col_idx, column in enumerate(ws.columns, 1):
        max_length = 0
        column_letter = get_column_letter(col_idx)
        
        for cell in column:
            try:
                if cell.value:
                    cell_length = len(str(cell.value))
                    if cell_length > max_length:
                        max_length = min(cell_length, 50)  # Cap at 50 chars
            except:
                pass
        
        adjusted_width = max_length + 2
        ws.column_dimensions[column_letter].width = max(adjusted_width, 12)
    
    wb.save(filepath)


def export_to_lris_excel(input_file: str, output_file: str) -> dict:
    """
    Main export function.
    
    Args:
        input_file: Path to lris_parsed.json
        output_file: Path to output LRIS_output.xlsx
        
    Returns:
        dict with export summary
    """
    
    # Load parsed data
    with open(input_file, "r", encoding="utf-8") as f:
        parsed_data = json.load(f)
    
    # Transform to LRIS format
    df = transform_to_lris_format(parsed_data)
    
    # Ensure output directory exists
    os.makedirs(os.path.dirname(output_file) if os.path.dirname(output_file) else ".", exist_ok=True)
    
    # Export to Excel
    df.to_excel(output_file, index=False, engine='openpyxl')
    
    # Apply formatting
    apply_excel_formatting(output_file)
    
    return {
        "total_rows": len(df),
        "columns": list(df.columns),
        "output_file": output_file,
        "sample_row": df.iloc[0].to_dict() if len(df) > 0 else {}
    }


def print_sample_row(sample: dict):
    """Print a sample row in readable format (ASCII-safe)."""
    print("\n[SAMPLE LRIS ROW]")
    print("-" * 50)
    for key, value in sample.items():
        # Truncate long values for display
        value_str = str(value)
        if len(value_str) > 40:
            value_str = value_str[:37] + "..."
        # Skip printing Urdu text to avoid console encode errors
        if key in ["Owner_Name", "Remarks", "Residence", "Parentage", "Caste"]:
            value_str = f"[{len(str(value))} chars]" if value else "[empty]"
        print(f"  {key}: {value_str}")
    print("-" * 50)


# =============================================================================
# CLI Entry Point
# =============================================================================

if __name__ == "__main__":
    input_file = "output/lris_parsed.json"
    output_file = "output/LRIS_output.xlsx"
    
    if len(sys.argv) >= 2:
        input_file = sys.argv[1]
    if len(sys.argv) >= 3:
        output_file = sys.argv[2]
    
    print("=" * 60)
    print("Step 6 - LRIS Excel Export (Final Output)")
    print("=" * 60)
    print("  Mode: DETERMINISTIC (No AI calls)")
    
    try:
        # Step 1: Load parsed data
        print(f"\n[1] Loading from: {input_file}")
        with open(input_file, "r", encoding="utf-8") as f:
            parsed_data = json.load(f)
        source_rows = len(parsed_data.get("lris_rows", []))
        print(f"    Loaded {source_rows} LRIS rows")
        
        # Step 2: Export to Excel
        print(f"\n[2] Exporting to LRIS Excel format...")
        print(f"    Columns: {', '.join(LRIS_COLUMNS)}")
        result = export_to_lris_excel(input_file, output_file)
        
        # Step 3: Verify
        print(f"\n[3] Export complete!")
        print(f"    Output file: {result['output_file']}")
        print(f"    Total rows: {result['total_rows']}")
        print(f"    Column count: {len(result['columns'])}")
        
        # Step 4: Validate columns
        print(f"\n[4] Validating LRIS columns...")
        if result['columns'] == LRIS_COLUMNS:
            print("    [OK] All 12 LRIS columns present in exact order")
        else:
            print("    [ERROR] Column mismatch!")
            sys.exit(1)
        
        # Step 5: Print sample
        print_sample_row(result['sample_row'])
        
        # Step 6: Final confirmation
        print("\n" + "=" * 60)
        print("[OK] STEP 6 COMPLETE: LRIS Excel file generated")
        print("=" * 60)
        print(f"\n  File: {os.path.abspath(output_file)}")
        print(f"  Rows: {result['total_rows']}")
        print(f"  Format: LRIS-compliant Excel (.xlsx)")
        print("=" * 60)
        
    except FileNotFoundError as e:
        print(f"[ERROR] {e}")
        sys.exit(1)
    except Exception as e:
        print(f"[ERROR] Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
