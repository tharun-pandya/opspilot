"""Render synthetic work orders as images with ground truth files."""

import io
import json
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from opspilot.core.types import Order

COMPANY_HEADER = "OPSPILOT MACHINE SHOP"
FOOTER_LINE = "Please return this copy to the planning office"
DISTRACTORS = ["Notes: check surface finish", "Ref 88213", "Machine shop copy"]

TEMPLATES = {
    "A": {
        "order_id": "Order No",
        "customer": "Customer",
        "family": "Product",
        "quantity": "Qty",
        "issue_date": "Issue Date",
        "due_date": "Due Date",
        "priority": "Priority",
    },
    "B": {
        "order_id": "Work Order",
        "customer": "Client",
        "family": "Part Type",
        "quantity": "Quantity",
        "issue_date": "Date Issued",
        "due_date": "Deliver By",
        "priority": "Urgency",
    },
    "C": {
        "order_id": "WO #",
        "customer": "Customer Name",
        "family": "Item",
        "quantity": "Units",
        "issue_date": "Issued",
        "due_date": "Required Date",
        "priority": "Priority Level",
    },
}

PRIORITY_WORDS = {
    "A": {"low": "Low", "normal": "Normal", "high": "High", "urgent": "Urgent"},
    "B": {"low": "Low", "normal": "Standard", "high": "Rush", "urgent": "Critical"},
    "C": {"low": "L", "normal": "N", "high": "H", "urgent": "U"},
}

NOISE_LEVELS = ["clean", "light", "heavy"]
TEMPLATES_BY_INDEX = ["A", "B", "C"]

FIELD_ORDER = [
    "order_id",
    "customer",
    "family",
    "quantity",
    "issue_date",
    "due_date",
    "priority",
]


def load_font(size: int) -> ImageFont.FreeTypeFont:
    """Load DejaVuSans or fall back to the bundled default font."""
    candidates = [
        "DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()


def format_date(value: object, template: str) -> str:
    """Format a date using the wording of one template."""
    if template == "B":
        return value.strftime("%d/%m/%Y")
    if template == "C":
        return value.strftime("%d %b %Y")
    return value.strftime("%Y-%m-%d")


def clean_fields(order: Order, template: str) -> dict:
    """Return the clean values that belong in the ground truth file."""
    return {
        "order_id": order.order_id,
        "customer": order.customer,
        "family": order.family,
        "quantity": str(order.quantity),
        "issue_date": order.issue_date.isoformat(),
        "due_date": order.due_date.isoformat(),
        "priority": order.priority,
        "template": template,
    }


def field_lines(order: Order, template: str) -> list[str]:
    """Build the text lines for a template."""
    labels = TEMPLATES[template]
    values = {
        "order_id": order.order_id,
        "customer": order.customer,
        "family": order.family,
        "quantity": str(order.quantity),
        "issue_date": format_date(order.issue_date, template),
        "due_date": format_date(order.due_date, template),
        "priority": PRIORITY_WORDS[template][order.priority],
    }
    lines = []
    for name in FIELD_ORDER:
        label = labels[name]
        value = values[name]
        if template == "B":
            lines.append(f"{label}    {value}")
        elif template == "C":
            lines.append(label)
            lines.append(f"    {value}")
        else:
            lines.append(f"{label}: {value}")
    return lines


def render_text(lines: list[str], width: int, height: int) -> Image.Image:
    """Draw a white document with the given text lines."""
    image = Image.new("L", (width, height), 255)
    draw = ImageDraw.Draw(image)
    title_font = load_font(28)
    body_font = load_font(22)
    small_font = load_font(16)
    draw.text((40, 28), COMPANY_HEADER, fill=10, font=title_font)
    top = 90
    for index, line in enumerate(lines):
        font = small_font if line.startswith("    ") else body_font
        draw.text((50, top + index * 34), line, fill=20, font=font)
    return image


def add_distractors(image: Image.Image, count: int, rng: random.Random) -> None:
    """Add notes and reference numbers that are not order fields."""
    draw = ImageDraw.Draw(image)
    font = load_font(16)
    top = image.height - 95
    for index in range(count):
        text = DISTRACTORS[index % len(DISTRACTORS)]
        offset = 0 if index == 0 else rng.randint(10, 40)
        draw.text((50 + offset, top + index * 22), text, fill=90, font=font)
    draw.text((50, image.height - 25), FOOTER_LINE, fill=70, font=font)


def add_noise(image: Image.Image, level: str, rng: random.Random) -> Image.Image:
    """Apply the noise level for one document."""
    if level == "clean":
        return image
    angle = rng.uniform(-1.0, 1.0) if level == "light" else rng.uniform(-3.0, 3.0)
    image = image.rotate(angle, resample=Image.BICUBIC, fillcolor=255)
    radius = 0.5 if level == "light" else 1.2
    image = image.filter(ImageFilter.GaussianBlur(radius))
    if level == "heavy":
        noise_rng = np.random.default_rng(rng.randrange(1_000_000))
        array = np.asarray(image).astype(np.float32)
        array += noise_rng.normal(0, 12, array.shape)
        array = array * 0.65 + 90
        image = Image.fromarray(np.clip(array, 0, 255).astype(np.uint8))
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=45)
        buffer.seek(0)
        image = Image.open(buffer).convert("L")
    return image


def document_name(order: Order, template: str, noise: str) -> str:
    """Return the file stem for one document."""
    return f"{order.order_id}_{template}_{noise}"


def save_document(
    order: Order, template: str, noise: str, folder: Path, seed: int
) -> tuple[Path, Path]:
    """Save one image and its ground truth file."""
    rng = random.Random(seed)
    lines = field_lines(order, template)
    # Template C has 14 lines; a taller page keeps its last fields clear of the footer.
    height = max(560, 90 + len(lines) * 34 + 130)
    image = render_text(lines, 900, height)
    add_distractors(image, rng.choice([2, 3]), rng)
    image = add_noise(image, noise, rng)
    stem = document_name(order, template, noise)
    image_path = folder / f"{stem}.png"
    truth_path = folder / f"{stem}.json"
    image.save(image_path)
    truth = clean_fields(order, template)
    truth["noise"] = noise
    truth["image"] = image_path.name
    truth_path.write_text(json.dumps(truth, indent=2), encoding="utf-8")
    return image_path, truth_path
