from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select

from database import SessionDep
from models import Writing
from schemas import WritingBaseSchema, WritingSchema


router = APIRouter(prefix="/writings", tags=["writings"])


@router.get("", response_model=list[WritingBaseSchema])
def get_writings(
    db: SessionDep,
    title: str | None = None,
    kind: str | None = None,
    publish_year: int | None = None,
    philosopher_id: int | None = None,
):
    stmt = select(Writing)

    if title is not None:
        stmt = stmt.where(func.lower(Writing.title) == title.lower())
    if kind is not None:
        stmt = stmt.where(func.lower(Writing.kind) == kind.lower())
    if publish_year is not None:
        stmt = stmt.where(Writing.publish_year == publish_year)
    if philosopher_id is not None:
        stmt = stmt.where(Writing.philosopher_id == philosopher_id)

    return db.scalars(stmt.order_by(Writing.publish_year, Writing.title)).all()


@router.get("/{writing_id}", response_model=WritingSchema)
def get_writing(writing_id: int, db: SessionDep):
    writing = db.get(Writing, writing_id)
    if writing is None:
        raise HTTPException(status_code=404, detail="Writing not found")
    return writing
