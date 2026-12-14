"""FastAPI application for OpsPilot."""

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from opspilot.api import db, schemas, service
from opspilot.api.knowledge_routes import router as knowledge_router
from opspilot.config import (
    MACHINE_TYPES,
    PRIORITIES,
    PRODUCT_FAMILIES,
    REVIEW_THRESHOLD,
    WORK_MINUTES_PER_DAY,
)
from opspilot.extraction.parser import parse
from opspilot.extraction.validate import validate
from opspilot.ocr.preprocess import preprocess
from opspilot.ocr.reader import read_lines
from opspilot.prediction.model import Predictor

logger = logging.getLogger(__name__)
UPLOAD_DIR = Path("uploads")
app_state = {"predictor": None}


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Load the trained predictor once when the server starts."""
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    db.init_db()
    path = Path("models/predictor.joblib")
    if path.exists():
        app_state["predictor"] = Predictor.load(str(path))
    else:
        logger.warning("No trained predictor found at %s", path)
    yield


allowed_origins = [
    item.strip()
    for item in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://localhost:8080"
    ).split(",")
    if item.strip()
]
app = FastAPI(title="OpsPilot", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_session() -> Session:
    """Return a database session."""
    yield from db.get_db()


def find_order(session: Session, order_id: str) -> db.OrderRow:
    """Return one order row or raise a 404."""
    row = session.query(db.OrderRow).filter(db.OrderRow.order_id == order_id).first()
    if row is None:
        raise HTTPException(404, f"Order not found: {order_id}")
    return row


@app.get("/health")
def health() -> dict:
    """Report that the server is running."""
    return {"status": "ok"}


@app.get("/config")
def config() -> dict:
    """Return the configuration the frontend needs."""
    return {
        "review_threshold": REVIEW_THRESHOLD,
        "families": PRODUCT_FAMILIES,
        "priorities": PRIORITIES,
        "machine_types": MACHINE_TYPES,
        "work_minutes_per_day": WORK_MINUTES_PER_DAY,
    }


@app.get("/machines")
def machines() -> list[dict]:
    """Return the machine park."""
    return service.machine_config()


@app.post("/documents", response_model=schemas.DocumentResponse)
async def upload_document(
    file: UploadFile = File(...), session: Session = Depends(get_session)
) -> schemas.DocumentResponse:
    """Upload one work order image and extract its fields."""
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    path = UPLOAD_DIR / Path(file.filename).name
    path.write_bytes(await file.read())
    extracted = parse(read_lines(preprocess(str(path))), path.name)
    result = validate(extracted)
    order_id = extracted.order_id.value
    if order_id and session.query(db.OrderRow).filter(
        db.OrderRow.order_id == order_id
    ).first():
        raise HTTPException(409, f"Duplicate order_id: {order_id}")
    row = db.OrderRow(source_file=path.name)
    service.write_fields(row, extracted.fields())
    row.status = result.status
    row.issues = result.reasons
    session.add(row)
    session.commit()
    logger.info("Stored %s as %s", order_id, result.status)
    return schemas.DocumentResponse(
        order_id=order_id,
        status=result.status,
        reasons=result.reasons,
        fields={
            name: schemas.FieldOut(**value.__dict__)
            for name, value in extracted.fields().items()
        },
    )


@app.get("/orders", response_model=list[schemas.OrderOut])
def list_orders(status: str | None = None, session: Session = Depends(get_session)):
    """List orders, optionally filtered by status."""
    query = session.query(db.OrderRow)
    if status:
        query = query.filter(db.OrderRow.status == status)
    return [service.order_out(item) for item in query.order_by(db.OrderRow.id).all()]


@app.get("/orders/{order_id}", response_model=schemas.OrderOut)
def get_order(order_id: str, session: Session = Depends(get_session)):
    """Return one order."""
    return service.order_out(find_order(session, order_id))


@app.patch("/orders/{order_id}", response_model=schemas.OrderOut)
def update_order(
    order_id: str,
    update: schemas.OrderUpdate,
    session: Session = Depends(get_session),
) -> schemas.OrderOut:
    """Apply a human correction and validate it again."""
    row = find_order(session, order_id)
    changes = update.model_dump(exclude_none=True)
    for name, value in changes.items():
        setattr(row, name, str(value) if name in ("issue_date", "due_date") else value)
    # A human edit is trusted, so the whole order no longer needs low-confidence review.
    row.field_confidences = {
        name: 100.0
        for name in ("order_id", "customer", "family", "quantity",
                     "issue_date", "due_date", "priority")
    }
    result = validate(service.extracted_from_row(row))
    row.status = result.status
    row.issues = result.reasons
    session.commit()
    logger.info("Updated %s to %s", order_id, row.status)
    return service.order_out(row)


@app.get("/orders/{order_id}/document")
def order_document(order_id: str, session: Session = Depends(get_session)):
    """Return the saved work order image."""
    row = find_order(session, order_id)
    path = UPLOAD_DIR / (row.source_file or "")
    if not path.is_file():
        raise HTTPException(404, f"Document not found for {order_id}")
    return FileResponse(str(path))


@app.post("/machines/{machine_id}/downtime", response_model=schemas.DowntimeOut)
def add_downtime(
    machine_id: str,
    body: schemas.DowntimeCreate,
    session: Session = Depends(get_session),
) -> schemas.DowntimeOut:
    """Add a downtime window to a machine."""
    if body.end_min <= body.start_min:
        raise HTTPException(400, "Downtime end must be after its start")
    row = db.DowntimeRow(
        machine_id=machine_id,
        start_min=body.start_min,
        end_min=body.end_min,
        reason=body.reason,
    )
    session.add(row)
    session.commit()
    session.refresh(row)
    return service.downtime_out(row)


@app.get("/downtimes", response_model=list[schemas.DowntimeOut])
def list_downtimes(session: Session = Depends(get_session)):
    """Return every downtime window."""
    return [service.downtime_out(item)
            for item in session.query(db.DowntimeRow).order_by(db.DowntimeRow.id).all()]


@app.delete("/downtimes/{downtime_id}")
def delete_downtime(downtime_id: int, session: Session = Depends(get_session)) -> dict:
    """Delete one downtime window."""
    row = session.query(db.DowntimeRow).filter(db.DowntimeRow.id == downtime_id).first()
    if row is None:
        raise HTTPException(404, f"Downtime not found: {downtime_id}")
    session.delete(row)
    session.commit()
    return {"deleted": downtime_id}


@app.post("/schedule/run", response_model=schemas.ScheduleResponse)
def run_schedule(
    body: schemas.ScheduleRequest, session: Session = Depends(get_session)
) -> schemas.ScheduleResponse:
    """Build, check and store a schedule."""
    if body.strategy not in ("cpsat", "edd", "fifo"):
        raise HTTPException(400, f"Unknown strategy: {body.strategy}")
    try:
        run = service.create_run(
            session, body.strategy, body.time_limit_seconds, app_state["predictor"]
        )
    except ValueError as error:
        raise HTTPException(500, str(error)) from error
    return service.build_response(run)


@app.get("/schedule/latest", response_model=schemas.ScheduleResponse)
def latest_schedule(session: Session = Depends(get_session)):
    """Return the newest schedule run."""
    run = session.query(db.ScheduleRunRow).order_by(db.ScheduleRunRow.id.desc()).first()
    if run is None:
        raise HTTPException(404, "No schedule yet. Run one first.")
    return service.build_response(run)


@app.get("/schedule/runs", response_model=list[schemas.RunSummary])
def list_runs(limit: int = 10, session: Session = Depends(get_session)):
    """Return short summaries of recent runs."""
    rows = session.query(db.ScheduleRunRow).order_by(db.ScheduleRunRow.id.desc()).limit(limit)
    return [service.summarise_run(item) for item in rows.all()]


app.include_router(knowledge_router)
