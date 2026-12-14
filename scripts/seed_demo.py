"""Upload sample documents to a running API for a demo."""

import argparse
import os
from pathlib import Path

import requests

BASE_URL = os.getenv("OPSPILOT_API_URL", "http://localhost:8000")
IMAGE_DIR = Path("data/generated/light")


def main() -> None:
    """Upload the first 30 images and print the outcome counts."""
    parser = argparse.ArgumentParser(description="Seed the demo database")
    parser.add_argument("--run-schedule", action="store_true")
    parser.add_argument("--count", type=int, default=30)
    args = parser.parse_args()
    counts = {"accepted": 0, "needs_review": 0, "skipped": 0, "failed": 0}
    for path in sorted(IMAGE_DIR.glob("*.png"))[: args.count]:
        with path.open("rb") as handle:
            try:
                response = requests.post(
                    f"{BASE_URL}/documents", files={"file": (path.name, handle)},
                    timeout=30,
                )
            except requests.RequestException as error:
                print(f"{path.name}: failed ({error})")
                counts["failed"] += 1
                continue
        if response.status_code == 409:
            counts["skipped"] += 1
        elif response.ok:
            status = response.json().get("status", "failed")
            counts[status] = counts.get(status, 0) + 1
        else:
            counts["failed"] += 1
    print(f"accepted={counts['accepted']} needs_review={counts['needs_review']} "
          f"skipped={counts['skipped']} failed={counts['failed']}")
    if args.run_schedule:
        response = requests.post(
            f"{BASE_URL}/schedule/run",
            json={"strategy": "cpsat", "time_limit_seconds": 10},
            timeout=60,
        )
        print(f"schedule status={response.status_code}")
        if response.ok:
            metrics = response.json()["metrics"]
            print("metrics=" + str(metrics))


if __name__ == "__main__":
    main()
