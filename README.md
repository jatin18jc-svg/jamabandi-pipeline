**JAMABANDI LRIS PIPELINE**

**Overview**

This project builds a production-oriented pipeline to digitize handwritten land records (Jamabandi) and convert them into structured, LRIS-compatible data.

In regions like Jammu & Kashmir, millions of land records exist only as scanned handwritten documents, making them incompatible with modern systems like AgriStack and blocking access to government schemes.

This pipeline addresses that gap by combining vision-language models with structured validation and human-in-the-loop verification.


**What the system does**

Extracts structured land record data from scanned Jamabandi images
Interprets handwritten Urdu text using a vision-language model
Cleans, validates, and standardizes extracted fields
Converts outputs into LRIS-compatible formats (Excel / structured JSON)
Flags low-confidence entries for targeted human verification


**System Architecture**
The pipeline follows a multi-stage extraction and validation flow:

**Document Ingestion**
Jamabandi scans are uploaded as input images
**Layout Understanding**
The system identifies row and column structures within semi-structured handwritten tables
**Field Extraction (VLM-based)**
A vision-language model extracts key fields such as:
Khewat
Khata
Owner details (name, parentage, residence)
Khasra numbers

**Confidence Scoring & Validation**
Each row is evaluated for:

Completeness
Legibility
Structural consistency
Numeric validity

Rows are classified as:

AUTO → directly usable
MANUAL → routed for verification

**Data Structuring & Transformation**
Owner fields are decomposed
Khasra numbers are split into individual records
Land units are standardized
**Output Generation**
LRIS-compatible Excel output
Structured JSON for downstream integration


**Project Structure**
jamabandi-engine/
Core extraction and processing pipeline (image → structured data → validation → output)

jamabandi-api/
FastAPI service exposing the pipeline via HTTP endpoints


**Outputs**
Excel output structured for LRIS integration
Structured JSON (intermediate + audit-ready)
Confidence-based verification flags (AUTO / MANUAL)

**Tech Stack**
Python
FastAPI
Vision-Language Model (currently using OpenAI Vision API for prototype)
Pandas (data processing)
Excel export utilities


**Why this matters**

Digitizing land records is a foundational problem for building verified farmer and land registries.

This system is designed not as a demo, but as a deployable pipeline that can:

integrate with LRIS / AgriStack
scale across large document volumes
reduce manual data entry through targeted verification


**Status**

Prototype complete.
Currently being refined for pilot-scale deployment and benchmarking.

**Future Work**
Batch processing and parallel GPU inference
Improved accuracy through domain adaptation
Integration with government infrastructure (NIC / MeghRaj)
Verification interface for field-level human review

Note: This is a prototype system built to validate extraction accuracy and pipeline design. Production deployment would require further validation, optimization, and infrastructure hardening.
