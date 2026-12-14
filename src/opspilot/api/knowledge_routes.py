"""Explanation and knowledge routes kept separate from the main module."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from opspilot.api import db, schemas, service
from opspilot.api.plan_helpers import jobs_for_explain
from opspilot.core.types import Downtime, ScheduledOp
from opspilot.explain import knowledge, llm
from opspilot.explain.explain import explain_job

router = APIRouter()


def get_session() -> Session:
    """Return a database session."""
    yield from db.get_db()


@router.get("/explain/{order_id}")
def explain_order(order_id: str, session: Session = Depends(get_session)) -> dict:
    """Explain one job in the latest schedule."""
    run = session.query(db.ScheduleRunRow).order_by(db.ScheduleRunRow.id.desc()).first()
    if run is None:
        raise HTTPException(404, "No schedule yet. Run one first.")
    if session.query(db.OrderRow).filter(db.OrderRow.order_id == order_id).first() is None:
        raise HTTPException(404, f"Order not found: {order_id}")
    payload = run.schedule or {}
    ops = [
        ScheduledOp(
            item["order_id"], item["op_index"], item["op_type"], item["machine_id"],
            item["start_min"], item["end_min"],
        )
        for item in payload.get("ops", [])
    ]
    orders = [service.order_from_row(item) for item in session.query(db.OrderRow).all()]
    downtimes = [Downtime(item["machine_id"], item["start_min"], item["end_min"],
                          item["reason"], item["id"])
                 for item in payload.get("downtimes", [])]
    return explain_job(order_id, ops, jobs_for_explain(orders), downtimes)


@router.post("/ask", response_model=schemas.AskResponse)
def ask(question: schemas.AskRequest) -> schemas.AskResponse:
    """Answer a question from the local knowledge documents."""
    passages = knowledge.retrieve(question.question)
    answer = llm.rewrite(question.question, passages)
    used_llm = answer is not None
    if answer is None:
        best = passages[0] if passages else None
        answer = (
            f"{best['text']}\n\nSource: {best['file']}" if best
            else "I do not know."
        )
    return schemas.AskResponse(
        answer=answer,
        passages=[schemas.PassageOut(**item) for item in passages],
        used_llm=used_llm,
    )
