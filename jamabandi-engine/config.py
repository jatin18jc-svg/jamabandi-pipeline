"""
Jamabandi Digitisation Engine - Configuration

This file contains configuration settings for the pipeline.
API keys should be set via environment variables or .env file.
"""

import os

# =============================================================================
# Load .env file if present (fallback for environment variables)
# =============================================================================
def load_env_file():
    """Load variables from .env file if it exists."""
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(env_path):
        with open(env_path, "r") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    if key.strip() and value.strip():
                        os.environ.setdefault(key.strip(), value.strip())

load_env_file()

# =============================================================================
# OpenAI Configuration
# =============================================================================

# API Key - set via environment variable or .env file
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")

# Vision model to use (for Steps 2-3)
VISION_MODEL = "gpt-4.1"

# =============================================================================
# Image Configuration
# =============================================================================

# Supported image formats for ingestion
SUPPORTED_FORMATS = ["JPEG", "PNG", "JPG", "WEBP", "GIF"]

# Maximum image size (in bytes) - 20MB limit for OpenAI
MAX_IMAGE_SIZE = 20 * 1024 * 1024

# =============================================================================
# Confidence Thresholds (Step 4)
# =============================================================================

CONFIDENCE_AUTO = 0.8      # >= this: AUTO (accept automatically)
CONFIDENCE_VERIFY = 0.5    # >= this: VERIFY (human review)
# Below VERIFY: MANUAL (unreliable)

# =============================================================================
# Output Configuration
# =============================================================================

OUTPUT_DIR = "output"
