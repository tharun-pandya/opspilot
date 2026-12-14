"""Command line entry point that builds the whole synthetic dataset."""

import argparse
import logging
from pathlib import Path

from opspilot.data_gen import documents
from opspilot.data_gen.orders import generate_history, generate_orders, write_history_csv

logger = logging.getLogger(__name__)


def build_dataset(n_orders: int, seed: int, out_dir: str) -> None:
    """Write clean, light and heavy folders plus the history CSV."""
    root = Path(out_dir)
    folders = {level: root / level for level in documents.NOISE_LEVELS}
    for folder in folders.values():
        folder.mkdir(parents=True, exist_ok=True)
    orders = generate_orders(n_orders, seed)
    for index, order in enumerate(orders):
        template = documents.TEMPLATES_BY_INDEX[index % 3]
        for level in documents.NOISE_LEVELS:
            documents.save_document(
                order, template, level, folders[level], seed + index * 101
            )
    rows = generate_history(6000, seed + 5000)
    write_history_csv(rows, str(root / "history.csv"))
    logger.info("Wrote %s orders in three noise levels", n_orders)


def main() -> None:
    """Parse arguments and build the dataset."""
    parser = argparse.ArgumentParser(description="Generate the synthetic OpsPilot data")
    parser.add_argument("--n", type=int, default=300)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default="data/generated")
    args = parser.parse_args()
    build_dataset(args.n, args.seed, args.out)


if __name__ == "__main__":
    main()
