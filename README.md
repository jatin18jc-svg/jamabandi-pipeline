**JAMABANDI LRIS PIPELINE**

**What this project does**
1. Extracts land record (Jamabandi) data from scanned images
2. Uses AI to read, structure, translate, and validate fields
3. Outputs structured data into an Excel (LRIS) format

**Project Structure**
1. jamabandi-engine/
Core AI pipeline (image → structured data → Excel)
2. jamabandi-api/
FastAPI wrapper to run the engine via HTTP endpoints

**How it works**
1. Image is uploaded (Jamabandi record)
2. Layout is analyzed
3. Fields are extracted and translated
4. Data is cleaned and verified
5. Final Excel file is generated

**Output**
1. Excel file in LRIS format
2. Structured JSON (intermediate)

**Tech Stack**
1. Python
2. FastAPI
3. OpenAI Vision
4. Pandas / Excel export
