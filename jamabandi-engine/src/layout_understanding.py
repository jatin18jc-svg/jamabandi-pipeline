"""
Step 2 — Understand Document Layout

This module analyzes Jamabandi document structure using OpenAI Vision API.

Responsibilities:
- Detect if document is a Jamabandi
- Count data rows in the table
- Identify column positions for key fields
- Return structured JSON layout

This step does NOT extract text - only understands structure.
"""

import os
import sys
import json
from openai import OpenAI

# Add parent directory for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import OPENAI_API_KEY, VISION_MODEL
from src.image_loader import load_image


# Load the layout prompt
PROMPT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "prompts",
    "layout_prompt.txt"
)

def load_prompt() -> str:
    """Load the layout analysis prompt from file."""
    with open(PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read()


def analyze_layout(image_data: dict) -> dict:
    """
    Analyze Jamabandi document layout using Vision API.
    
    This function makes a SINGLE call to OpenAI Vision API to understand
    the document structure without extracting any text content.
    
    Args:
        image_data: Result from load_image() containing 'base64' key
        
    Returns:
        dict containing:
            - is_jamabandi: bool
            - confidence: float (0-1)
            - total_rows: int
            - columns: dict with khewat, khata, owner, khasra indices
            - notes: str
            
    Raises:
        ValueError: If image_data is invalid
        Exception: If API call fails
    """
    
    # Validate input
    if not image_data or "base64" not in image_data:
        raise ValueError("Invalid image_data: must contain 'base64' key")
    
    # Check API key
    if not OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY not set. Please set the environment variable.")
    
    # Load prompt
    prompt = load_prompt()
    
    # Initialize OpenAI client
    client = OpenAI(api_key=OPENAI_API_KEY)
    
    print("[INFO] Sending image to OpenAI Vision API...")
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
            max_tokens=500
        )
    except Exception as e:
        print(f"[ERROR] API call failed: {e}")
        raise
    
    # Extract response content
    content = response.choices[0].message.content
    
    # Parse JSON
    try:
        layout = json.loads(content)
    except json.JSONDecodeError as e:
        print(f"[ERROR] Failed to parse JSON response: {e}")
        print(f"[DEBUG] Raw response: {content}")
        raise ValueError(f"Invalid JSON response from API: {e}")
    
    # Validate required fields
    required_fields = ["is_jamabandi", "total_rows", "columns"]
    for field in required_fields:
        if field not in layout:
            raise ValueError(f"Missing required field in response: {field}")
    
    print("[OK] Layout analysis complete")
    
    return layout


def validate_layout(layout: dict) -> bool:
    """
    Validate that a layout response is complete and usable.
    
    Args:
        layout: Result from analyze_layout()
        
    Returns:
        True if valid, False otherwise
    """
    
    # Check is_jamabandi
    if "is_jamabandi" not in layout:
        print("[ERROR] Missing 'is_jamabandi' field")
        return False
    
    # Check total_rows
    if "total_rows" not in layout or not isinstance(layout["total_rows"], int):
        print("[ERROR] Missing or invalid 'total_rows' field")
        return False
    
    # Check columns
    if "columns" not in layout or not isinstance(layout["columns"], dict):
        print("[ERROR] Missing or invalid 'columns' field")
        return False
    
    # Check at least some columns are identified
    columns = layout["columns"]
    identified = sum(1 for v in columns.values() if v is not None)
    if identified < 2:
        print(f"[WARNING] Only {identified} columns identified (minimum 2 expected)")
    
    print("[OK] Layout validation passed")
    return True


def print_layout(layout: dict):
    """Pretty-print the layout analysis result."""
    print()
    print("=" * 60)
    print("LAYOUT ANALYSIS RESULT")
    print("=" * 60)
    print(f"  Is Jamabandi:  {layout.get('is_jamabandi', 'N/A')}")
    print(f"  Confidence:    {layout.get('confidence', 'N/A')}")
    print(f"  Total Rows:    {layout.get('total_rows', 'N/A')}")
    print()
    print("  Column Mappings (1-indexed from right):")
    columns = layout.get("columns", {})
    print(f"    Khewat:  {columns.get('khewat', 'N/A')}")
    print(f"    Khata:   {columns.get('khata', 'N/A')}")
    print(f"    Owner:   {columns.get('owner', 'N/A')}")
    print(f"    Khasra:  {columns.get('khasra', 'N/A')}")
    print()
    if "notes" in layout:
        print(f"  Notes: {layout['notes']}")
    print("=" * 60)


# =============================================================================
# CLI Entry Point for Testing
# =============================================================================

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python layout_understanding.py <image_path>")
        print("Example: python layout_understanding.py samples/jamabandi_sample.jpg")
        sys.exit(1)
    
    image_path = sys.argv[1]
    
    print("=" * 60)
    print("Step 2 - Understand Document Layout")
    print("=" * 60)
    
    try:
        # Step 1: Load image
        print(f"\n[1] Loading image: {image_path}")
        image_data = load_image(image_path)
        
        # Step 2: Analyze layout
        print("\n[2] Analyzing document layout...")
        layout = analyze_layout(image_data)
        
        # Step 3: Validate
        print("\n[3] Validating layout...")
        is_valid = validate_layout(layout)
        
        # Step 4: Print result
        print_layout(layout)
        
        # Step 5: Output JSON for verification
        print("\n[RAW JSON OUTPUT]")
        print(json.dumps(layout, indent=2, ensure_ascii=False))
        
        if is_valid and layout.get("is_jamabandi"):
            print("\n" + "=" * 60)
            print("[OK] STEP 2 COMPLETE: Document layout understood")
            print("=" * 60)
        else:
            print("\n[WARNING] Layout analysis completed with warnings")
            
    except FileNotFoundError as e:
        print(f"[ERROR] {e}")
        sys.exit(1)
    except ValueError as e:
        print(f"[ERROR] {e}")
        sys.exit(1)
    except Exception as e:
        print(f"[ERROR] Unexpected error: {e}")
        sys.exit(1)
