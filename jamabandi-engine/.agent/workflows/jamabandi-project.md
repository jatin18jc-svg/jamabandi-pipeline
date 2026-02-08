---
description: Jamabandi Digitisation Engine - Master Instruction Sheet for AgriStack Integration
---

# Jamabandi Digitisation Engine — Master Instruction Sheet

> **CRITICAL**: This instruction sheet MUST be followed in every step and prompt when working on this project.

---

## 🎯 Project Mission

Convert handwritten Jamabandi images (cursive Urdu land records) into AgriStack/LRIS-ready structured data using a **vision-based approach** — NOT traditional OCR.

---

## 🚫 Hard Constraints (Never Violate)

| Constraint | Reason |
|------------|--------|
| **NO OCR-based digitisation** | Handwritten cursive Urdu fails with traditional OCR |
| **NO UI or production infrastructure** | Prototype scope only |
| **NO claims of full automation** | Human-in-the-loop is mandatory by design |
| **NO model training** | Use pre-trained vision models only |
| **NO silent data corruption** | Uncertainty must be surfaced explicitly |

---

## 🏗️ Architecture Principles

1. **Separation of Concerns**
   - AI handles: Document understanding + field extraction
   - Deterministic code handles: Parsing + record generation
   - Never mix these responsibilities

2. **Confidence-Aware Validation**
   - Every extraction must have a confidence score
   - Low-confidence rows require human verification
   - System surfaces uncertainty, never hides it

3. **Auditability**
   - All transformations must be traceable
   - Legally sensitive operations use deterministic logic only
   - Output must be manually inspectable

---

## 📋 6-Step Execution Pipeline

### Step 1 — Accept Jamabandi Image
```
INPUT:  Raw image file (scan/photograph)
OUTPUT: Validated image object
RULES:
  - Load image from disk
  - Convert to API-compatible format (base64)
  - NO interpretation or processing
  - Validate file exists and is readable
```

### Step 2 — Understand Document Layout
```
INPUT:  Validated image object
OUTPUT: Structured layout JSON
RULES:
  - Single vision API call on full image
  - Identify: Is it a Jamabandi table?
  - Count: Number of data rows
  - Map: Column indices for Khewat, Khata, Owner, Khasra
  - Output MUST be structured JSON
  - Layout understanding is SEPARATE from text extraction
```

### Step 3 — Extract Important Fields
```
INPUT:  Image + Layout information
OUTPUT: List of row-level extracted fields (JSON)
RULES:
  - Iterate row-by-row using layout from Step 2
  - Extract per row:
    • Khewat number
    • Khata number
    • Owner/Cultivator details (raw text)
    • Khasra numbers
  - One API call per row (for reliability)
  - Strict JSON output format
  - Fields remain unprocessed/unstandardized
```

### Step 4 — Check Extraction Confidence
```
INPUT:  Extracted row data
OUTPUT: Rows annotated with confidence + status
RULES:
  - Rule-based checks (NO AI):
    • Empty/missing values → low confidence
    • Invalid numeric formats → low confidence
    • Abnormally short text → low confidence
  - Assign confidence score: 0.0 to 1.0
  - Classify rows:
    • AUTO (≥0.8): Safe to accept
    • VERIFY (0.5-0.8): Human check required
    • MANUAL (<0.5): Unreliable extraction
```

### Step 5 — Parsing & Structuring (Deterministic)
```
INPUT:  Validated extracted rows
OUTPUT: Farmer-parcel structured records
RULES:
  - NO AI in this step
  - Deterministic parsing only:
    • Split owner details → name, parentage, caste, residence
    • Identify ownership vs cultivator status
    • Split Khasra numbers → parcel-level records
    • Generate Farmer IDs and Farm IDs
  - All transformations must be auditable
```

### Step 6 — Output Generation
```
INPUT:  Structured records
OUTPUT: CSV file (AgriStack/LRIS schema)
RULES:
  - Export to CSV format
  - Column order matches LRIS/AgriStack schema
  - Output must be human-readable and audit-ready
  - Include metadata: processing timestamp, confidence scores
```

---

## 🛠️ Technology Requirements

| Component | Specification |
|-----------|--------------|
| **Vision Model** | OpenAI GPT-4.1 Vision (or GPT-4o) |
| **Language** | Python 3.10+ |
| **API Cost Budget** | ~$10-15 for prototype |
| **Dependencies** | openai, pillow, pandas |

---

## 📁 Expected Project Structure

```
jamabandi-engine/
├── .agent/
│   └── workflows/
│       └── jamabandi-project.md    # This instruction sheet
├── src/
│   ├── __init__.py
│   ├── step1_image_loader.py       # Image ingestion
│   ├── step2_layout_analyzer.py    # Document layout understanding
│   ├── step3_field_extractor.py    # Field extraction
│   ├── step4_confidence_checker.py # Confidence scoring
│   ├── step5_parser.py             # Deterministic parsing
│   ├── step6_output_generator.py   # CSV generation
│   └── pipeline.py                 # Orchestrator
├── prompts/
│   ├── layout_prompt.txt           # GPT prompt for layout analysis
│   └── extraction_prompt.txt       # GPT prompt for field extraction
├── samples/
│   └── (sample Jamabandi images)
├── output/
│   └── (generated CSV files)
├── config.py                       # API keys, settings
├── requirements.txt
└── README.md
```

---

## 📝 Output Schema (AgriStack-Compatible)

| Field | Type | Description |
|-------|------|-------------|
| `farmer_id` | string | Unique farmer identifier |
| `farm_id` | string | Unique parcel identifier |
| `khewat_no` | string | Khewat number |
| `khata_no` | string | Khata number |
| `owner_name` | string | Extracted owner name |
| `parentage` | string | Father's/Husband's name |
| `caste` | string | Caste information |
| `residence` | string | Village/residence |
| `ownership_type` | string | Owner/Cultivator |
| `khasra_no` | string | Individual Khasra number |
| `confidence_score` | float | 0.0-1.0 extraction confidence |
| `verification_status` | string | AUTO/VERIFY/MANUAL |

---

## ✅ Quality Checklist (Every Implementation Step)

Before completing any step, verify:

- [ ] Does this follow the 6-step pipeline strictly?
- [ ] Is AI only used for understanding/extraction (Steps 2-3)?
- [ ] Is parsing logic deterministic (Step 5)?
- [ ] Are confidence scores assigned (Step 4)?
- [ ] Is output auditable and traceable?
- [ ] Are low-confidence cases surfaced for human review?
- [ ] Is the code modular and matches the project structure?

---

## 🔄 When Resuming Work

1. Always re-read this instruction sheet
2. Check which pipeline step is being implemented
3. Verify constraints are being followed
4. Ensure separation of AI vs deterministic logic

---

> **Remember**: The goal is a **reliable, auditable prototype** — not a fully automated production system.
