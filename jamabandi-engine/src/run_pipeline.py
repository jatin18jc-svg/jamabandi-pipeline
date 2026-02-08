import sys
import json

from src.image_loader import load_image
from src.layout_understanding import analyze_layout
from src.field_extraction import extract_fields
from src.lris_parser import parse_owner_text, parse_khasra_text
from src.urdu_translator import translate_lris_data
from src.lris_excel_export import export_to_lris_excel


def run_pipeline(image_path):
    print("Starting Jamabandi pipeline...")

    # 1. Load image
    image = load_image(image_path)

    # 2. Layout understanding
    layout = analyze_layout(image)

    # 3. Extract raw fields
    raw_rows = extract_fields(image, layout)

    # 4. Parse LRIS rows (ENGINE EXPECTS LIST → LIST)
    parsed_rows = []
    for row in raw_rows:
        owner = parse_owner_text(row)
        khasra = parse_khasra_text(row)
        parsed_rows.append({
            "owner": owner,
            "khasra": khasra,
            "raw_text": row
        })

    # 🔴 IMPORTANT: translator expects a DICT, not a list
    lris_payload = {
        "lris_rows": parsed_rows
    }

    # 5. Translate Urdu → English
    translated_payload = translate_lris_data(lris_payload)

    # 6. Save JSON (ENGINE EXPECTS FILE PATH NEXT)
    json_path = "output/lris_translated.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(translated_payload, f, ensure_ascii=False, indent=2)

    # 7. Export to Excel (ENGINE EXPECTS JSON FILE PATH)
    output_excel = "output/LRIS_final.xlsx"
    export_to_lris_excel(json_path, output_excel)

    print(f"Pipeline complete. Output saved to {output_excel}")
    return output_excel


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python src/run_pipeline.py <image_path>")
        sys.exit(1)

    run_pipeline(sys.argv[1])
