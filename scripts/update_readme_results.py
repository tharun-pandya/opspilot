"""Copy the generated evaluation report into the README result markers."""

from pathlib import Path

from opspilot.evaluation.run_all import update_readme


def main() -> None:
    """Insert the current report text into README.md."""
    report = Path("docs/evaluation_report.md").read_text(encoding="utf-8")
    update_readme(report.strip())
    print("Updated README.md results section")


if __name__ == "__main__":
    main()
