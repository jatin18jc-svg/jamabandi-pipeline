"""
Step 1 — Accept Jamabandi Image

This module handles image ingestion for the Jamabandi Digitisation Engine.

Responsibilities:
- Load image from disk
- Validate file exists and format is supported
- Convert to base64 for Vision API compatibility
- Return structured image object

NO AI/Vision API calls are made in this step.
"""

import os
import base64
from io import BytesIO
from PIL import Image
from typing import Dict, Any

# Import configuration
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import SUPPORTED_FORMATS, MAX_IMAGE_SIZE


def load_image(image_path: str) -> Dict[str, Any]:
    """
    Load a Jamabandi image from disk and prepare for Vision API.
    
    This function:
    1. Validates the file exists
    2. Validates the format is supported
    3. Reads image dimensions
    4. Converts to base64 data URI
    
    Args:
        image_path: Path to the image file (absolute or relative)
        
    Returns:
        dict containing:
            - path: Original file path
            - format: Image format (JPEG, PNG, etc.)
            - size: (width, height) tuple
            - base64: Base64-encoded data URI string
            - file_size: File size in bytes
            
    Raises:
        FileNotFoundError: If image file doesn't exist
        ValueError: If image format not supported
        ValueError: If image exceeds maximum size
    """
    
    # Step 1: Validate file exists
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")
    
    # Step 2: Check file size
    file_size = os.path.getsize(image_path)
    if file_size > MAX_IMAGE_SIZE:
        raise ValueError(
            f"Image too large: {file_size / (1024*1024):.2f}MB "
            f"(max: {MAX_IMAGE_SIZE / (1024*1024):.0f}MB)"
        )
    
    # Step 3: Open and validate image
    try:
        img = Image.open(image_path)
    except Exception as e:
        raise ValueError(f"Failed to open image: {e}")
    
    # Step 4: Validate format
    img_format = img.format
    if img_format not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported format: {img_format}. "
            f"Supported: {', '.join(SUPPORTED_FORMATS)}"
        )
    
    # Step 5: Get dimensions
    width, height = img.size
    
    # Step 6: Convert to base64
    # Determine MIME type
    mime_type = f"image/{img_format.lower()}"
    if img_format == "JPG":
        mime_type = "image/jpeg"
    
    # Read raw bytes and encode
    buffer = BytesIO()
    img.save(buffer, format=img_format)
    buffer.seek(0)
    base64_data = base64.b64encode(buffer.read()).decode('utf-8')
    
    # Create data URI
    data_uri = f"data:{mime_type};base64,{base64_data}"
    
    # Step 7: Build result object
    result = {
        "path": image_path,
        "format": img_format,
        "size": (width, height),
        "base64": data_uri,
        "file_size": file_size
    }
    
    # Print confirmation
    print(f"[OK] Image loaded successfully: {image_path}")
    print(f"  Format: {img_format}, Size: {width}x{height}, File: {file_size/1024:.1f}KB")
    print(f"  Base64 length: {len(data_uri)} characters")
    
    return result


def validate_image(image_data: Dict[str, Any]) -> bool:
    """
    Validate that an image data object is complete and usable.
    
    Args:
        image_data: Result from load_image()
        
    Returns:
        True if valid, False otherwise
    """
    required_keys = ["path", "format", "size", "base64", "file_size"]
    
    for key in required_keys:
        if key not in image_data:
            print(f"[ERROR] Missing key: {key}")
            return False
    
    # Check base64 is non-empty
    if not image_data["base64"] or len(image_data["base64"]) < 100:
        print("[ERROR] Base64 data is empty or too short")
        return False
    
    # Check size tuple
    if not isinstance(image_data["size"], tuple) or len(image_data["size"]) != 2:
        print("[ERROR] Invalid size tuple")
        return False
    
    print("[OK] Image data validated successfully")
    return True


# =============================================================================
# CLI Entry Point for Testing
# =============================================================================

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python image_loader.py <image_path>")
        print("Example: python image_loader.py samples/jamabandi_sample.jpg")
        sys.exit(1)
    
    image_path = sys.argv[1]
    
    print("=" * 60)
    print("Step 1 — Accept Jamabandi Image")
    print("=" * 60)
    
    try:
        result = load_image(image_path)
        
        print()
        print("Validation:")
        is_valid = validate_image(result)
        
        print()
        if is_valid:
            print("=" * 60)
            print("[OK] STEP 1 COMPLETE: Image ready for pipeline")
            print("=" * 60)
        else:
            print("[FAILED] STEP 1 FAILED: Image validation failed")
            sys.exit(1)
            
    except FileNotFoundError as e:
        print(f"[ERROR] {e}")
        sys.exit(1)
    except ValueError as e:
        print(f"[ERROR] {e}")
        sys.exit(1)
