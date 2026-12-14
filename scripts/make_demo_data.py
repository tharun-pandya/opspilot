"""Copy a small set of generated documents into a demo upload folder."""

import argparse
import shutil
from pathlib import Path

LEVELS = {
    "clean": range(100, 110),
    "light": range(110, 120),
    "heavy": range(120, 130),
}


def copy_level(level: str, orders: range, source: Path, target: Path) -> int:
    """Copy one noise level and return the number of images copied."""
    folder = target / level
    folder.mkdir(parents=True, exist_ok=True)
    wanted = {f"ORD-{number:05d}" for number in orders}
    count = 0
    for path in (source / level).glob("*"):
        if path.stem.split("_")[0] in wanted:
            shutil.copy2(path, folder / path.name)
            count += int(path.suffix == ".png")
    return count


def main() -> None:
    """Build the demo folder from an already generated dataset."""
    parser = argparse.ArgumentParser(description="Prepare the demo upload set")
    parser.add_argument("--source", default="data/generated")
    parser.add_argument("--out", default="data/demo")
    args = parser.parse_args()
    source = Path(args.source)
    target = Path(args.out)
    for level, orders in LEVELS.items():
        count = copy_level(level, orders, source, target)
        print(f"{level}: {count} images copied")
    (target / "README.txt").write_text(
        "Demo upload set for the OpsPilot website.\n\n"
        "Open http://localhost:5173/upload and drag images from one folder into the drop zone.\n"
        "Order ids do not clash with the first 30 images used by scripts/seed_demo.py.\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
