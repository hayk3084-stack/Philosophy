from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select

from database import SessionDep
from models import Philosopher
from schemas import PhilosopherSchema, PhilosopherWithArgumentsSchema


router = APIRouter(prefix="/philosophers", tags=["philosophers"])


@router.get("", response_model=list[PhilosopherSchema])
def get_philosophers(
    db: SessionDep,
    school: str | None = None,
    country: str | None = None,
    born_after: int | None = None,
    died_before: int | None = None,
):
    stmt = select(Philosopher)

    if school is not None:
        stmt = stmt.where(func.lower(Philosopher.school) == school.lower())
    if country is not None:
        stmt = stmt.where(func.lower(Philosopher.country) == country.lower())
    if born_after is not None:
        stmt = stmt.where(Philosopher.birth_year >= born_after)
    if died_before is not None:
        stmt = stmt.where(Philosopher.death_year <= died_before)

    return db.scalars(stmt.order_by(Philosopher.birth_year, Philosopher.name)).all()


@router.get("/{philosopher_id}", response_model=PhilosopherWithArgumentsSchema)
def get_philosopher_by_id(philosopher_id: int, db: SessionDep):
    philosopher = db.get(Philosopher, philosopher_id)
    if philosopher is None:
        raise HTTPException(status_code=404, detail="Philosopher not found")
    return philosopher
