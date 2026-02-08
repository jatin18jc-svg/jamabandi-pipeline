"""
Step 3 — Extract Important Fields

This module extracts row-level data from Jamabandi documents using Vision API.

Responsibilities:
- Take image and layout JSON from Step 2
- Extract fields for each row (khewat, khata, owner_text, khasra_text)
- Assign confidence scores per row
- Return structured JSON

This step makes 1 Vision API call to extract ALL rows at once.
"""

import os
import sys
import json
from openai import OpenAI

# Add parent directory for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import OPENAI_API_KEY, VISION_MODEL
from src.image_loader import load_image
from src.layout_understanding import analyze_layout


# Load the extraction prompt template
PROMPT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "prompts",
    "extraction_prompt.txt"
)


def load_prompt_template() -> str:
    """Load the extraction prompt template from file."""
    with open(PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read()


def build_extraction_prompt(layout: dict) -> str:
    """
    Build the extraction prompt with layout context.
    
    Args:
        layout: Layout JSON from Step 2
        
    Returns:
        Formatted prompt string with layout values inserted
    """
    template = load_prompt_template()
    
    columns = layout.get("columns", {})
    
    # Format the prompt with layout values
    prompt = template.format(
        total_rows=layout.get("total_rows", "unknown"),
        khewat_col=columns.get("khewat", "unknown"),
        khata_col=columns.get("khata", "unknown"),
        owner_col=columns.get("owner", "unknown"),
        khasra_col=columns.get("khasra", "unknown")
    )
    
    return prompt


def extract_fields(image_data: dict, layout: dict) -> dict:
    """
    Extract row-level fields from Jamabandi image using Vision API.
    
    This function makes a SINGLE call to extract ALL rows at once,
    which is more efficient and maintains row context.
    
    Args:
        image_data: Result from load_image() containing 'base64' key
        layout: Layout JSON from analyze_layout() with column mappings
        
    Returns:
        dict containing:
            - rows: list of row objects with khewat, khata, owner_text, khasra_text, confidence
            
    Raises:
        ValueError: If inputs are invalid
        Exception: If API call fails
    """
    
    # Validate inputs
    if not image_data or "base64" not in image_data:
        raise ValueError("Invalid image_data: must contain 'base64' key")
    
    if not layout or "columns" not in layout:
        raise ValueError("Invalid layout: must contain 'columns' key")
    
    # Check API key
    if not OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY not set. Please set the environment variable or .env file.")
    
    # Build prompt with layout context
    prompt = build_extraction_prompt(layout)
    
    # Initialize OpenAI client
    client = OpenAI(api_key=OPENAI_API_KEY)
    
    total_rows = layout.get("total_rows", "?")
    print(f"[INFO] Extracting fields from {total_rows} rows...")
    print(f"[INFO] Model: {VISION_MODEL}")
    
    # Make Vision API call
    try:
        response = client.chat.completions.create(
            model=VISION_MODEL,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": image_data["base64"]}
                        }
                    ]
                }
            ],
            response_format={"type": "json_object"},
            max_tokens=2000
        )
    except Exception as e:
        print(f"[ERROR] API call failed: {e}")
        raise
    
    # Extract response content
    content = response.choices[0].message.content
    
    # Parse JSON
    try:
        extraction = json.loads(content)
    except json.JSONDecodeError as e:
        print(f"[ERROR] Failed to parse JSON response: {e}")
        print(f"[DEBUG] Raw response: {content}")
        raise ValueError(f"Invalid JSON response from API: {e}")
    
    # Validate structure
    if "rows" not in extraction:
        raise ValueError("Response missing 'rows' field")
    
    rows = extraction["rows"]
    print(f"[OK] Extracted {len(rows)} rows")
    
    return extraction


def validate_extraction(extraction: dict) -> bool:
    """
    Validate that extraction result is complete and usable.
    
    Args:
        extraction: Result from extract_fields()
        
    Returns:
        True if valid, False otherwise
    """
    
    if "rows" not in extraction:
        print("[ERROR] Missing 'rows' field")
        return False
    
    rows = extraction["rows"]
    if not isinstance(rows, list):
        print("[ERROR] 'rows' is not a list")
        return False
    
    if len(rows) == 0:
        print("[WARNING] No rows extracted")
        return False
    
    # Check each row has required fields
    required = ["row_index", "khewat", "khata", "owner_text", "khasra_text", "confidence"]
    
    for i, row in enumerate(rows):
        for field in required:
            if field not in row:
                print(f"[ERROR] Row {i+1} missing field: {field}")
                return False
        
        # Validate confidence is numeric
        conf = row.get("confidence")
        if not isinstance(conf, (int, float)) or conf < 0 or conf > 1:
            print(f"[WARNING] Row {i+1} has invalid confidence: {conf}")
    
    print("[OK] Extraction validation passed")
    return True


def print_extraction(extraction: dict):
    """Pretty-print the extraction result."""
    print()
    print("=" * 70)
    print("FIELD EXTRACTION RESULT")
    print("=" * 70)
    
    rows = extraction.get("rows", [])
    
    for row in rows:
        print(f"\n--- Row {row.get('row_index', '?')} (confidence: {row.get('confidence', '?')}) ---")
        print(f"  Khewat:     {row.get('khewat', 'N/A')}")
        print(f"  Khata:      {row.get('khata', 'N/A')}")
        print(f"  Owner:      {row.get('owner_text', 'N/A')[:60]}...")
        print(f"  Khasra:     {row.get('khasra_text', 'N/A')}")
    
    print()
    print("=" * 70)


# =============================================================================
# CLI Entry Point for Testing
# =============================================================================

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python field_extraction.py <image_path>")
        print("Example: python field_extraction.py samples/jamabandi_sample.jpg")
        sys.exit(1)
    
    image_path = sys.argv[1]
    
    print("=" * 70)
    print("Step 3 - Extract Important Fields")
    print("=" * 70)
    
    try:
        # Step 1: Load image
        print(f"\n[1] Loading image: {image_path}")
        image_data = load_image(image_path)
        
        # Step 2: Get layout (from Step 2)
        print("\n[2] Analyzing document layout...")
        layout = analyze_layout(image_data)
        print(f"    Layout: {layout.get('total_rows')} rows, columns mapped")
        
        # Step 3: Extract fields
        print("\n[3] Extracting fields from rows...")
        extraction = extract_fields(image_data, layout)
        
        # Step 4: Validate
        print("\n[4] Validating extraction...")
        is_valid = validate_extraction(extraction)
        
        # Step 5: Summary (avoid printing Urdu to Windows console)
        rows = extraction.get("rows", [])
        print(f"\n[5] Extraction Summary:")
        for row in rows:
            print(f"    Row {row.get('row_index')}: khewat={row.get('khewat')}, khata={row.get('khata')}, confidence={row.get('confidence')}")
        
        # Step 6: Save to file (handles Unicode properly)
        output_file = "output/extraction_result.json"
        os.makedirs("output", exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(extraction, f, indent=2, ensure_ascii=False)
        print(f"\n[6] Full JSON saved to: {output_file}")
        
        if is_valid:
            print("\n" + "=" * 70)
            print("[OK] STEP 3 COMPLETE: Fields extracted successfully")
            print("=" * 70)
        else:
            print("\n[WARNING] Extraction completed with validation warnings")
            
    except FileNotFoundError as e:
        print(f"[ERROR] {e}")
        sys.exit(1)
    except ValueError as e:
        print(f"[ERROR] {e}")
        sys.exit(1)
    except Exception as e:
        print(f"[ERROR] Unexpected error: {e}")
        sys.exit(1)

