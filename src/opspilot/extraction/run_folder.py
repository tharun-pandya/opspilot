"""Extract fields from a folder of generated documents."""

import argparse
import json
from pathlib import Path

from opspilot.extraction.parser import FieldValue, parse
from opspilot.extraction.validate import validate_batch
from opspilot.ocr.preprocess import preprocess
from opspilot.ocr.reader import read_lines


def run_folder(folder: str, out_path: str, limit: int | None = None) -> dict:
    """Read the documents in a folder (the first `limit` if given) and write extracted results."""
    root = Path(folder)
    entries = []
    for image_path in sorted(root.glob("*.png"))[:limit]:
        truth_path = image_path.with_suffix(".json")
        truth = json.loads(truth_path.read_text(encoding="utf-8"))
        lines = read_lines(preprocess(str(image_path)))
        extracted = parse(lines, image_path.name)
        entries.append((truth, extracted))
    results = validate_batch([item[1] for item in entries])
    records = []
    for (truth, extracted), result in zip(entries, results):
        records.append(
            {
                "file": extracted.source_file,
                "truth": truth,
                "fields": {
                    name: field_to_dict(value)
                    for name, value in extracted.fields().items()
                },
                "status": result.status,
                "reasons": result.reasons,
            }
        )
    accepted = sum(item["status"] == "accepted" for item in records)
    report = {
        "noise": root.name,
        "count": len(records),
        "accepted": accepted,
        "needs_review": len(records) - accepted,
        "orders": records,
    }
    output = Path(out_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def field_to_dict(value: FieldValue) -> dict:
    """Convert one field into a JSON friendly record."""
    return {
        "value": value.value,
        "raw_text": value.raw_text,
        "confidence": round(value.confidence, 2),
        "issues": value.issues,
    }


def main() -> None:
    """Parse arguments and extract one folder."""
    parser = argparse.ArgumentParser(description="Extract fields from a document folder")
    parser.add_argument("folder")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    report = run_folder(args.folder, args.out)
    print(f"{report['noise']}: {report['accepted']} accepted, "
          f"{report['needs_review']} needs_review")


if __name__ == "__main__":
    main()
