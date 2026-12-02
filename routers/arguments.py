from fastapi import APIRouter, HTTPException
from sqlalchemy.exc import IntegrityError

from database import SessionDep
from models import Argument, Philosopher, Writing
from schemas import ArgumentCreateSchema, ArgumentSchema, ArgumentUpdateSchema, ArgumentWithConnectionsSchema


router = APIRouter(prefix="/arguments", tags=["arguments"])


@router.get("/{argument_id}", response_model=ArgumentWithConnectionsSchema)
def get_argument_relations(argument_id: int, db: SessionDep):
    argument = db.get(Argument, argument_id)
    if argument is None:
        raise HTTPException(status_code=404, detail="Argument not found")
    return argument


@router.post("", response_model=ArgumentSchema, status_code=201)
def create_argument(argument: ArgumentCreateSchema, db: SessionDep):
    philosopher = db.get(Philosopher, argument.philosopher_id)
    if philosopher is None:
        raise HTTPException(status_code=404, detail="Philosopher not found")

    if argument.writing_id is not None:
        writing = db.get(Writing, argument.writing_id)
        if writing is None:
            raise HTTPException(status_code=404, detail="Writing not found")
        if writing.philosopher_id != argument.philosopher_id:
            raise HTTPException(status_code=422, detail="Writing belongs to a different philosopher")

    db_argument = Argument(**argument.model_dump())
    db.add(db_argument)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Philosopher can't have two arguments with the same name")

    db.refresh(db_argument)

    return db_argument


@router.patch("/{argument_id}", response_model=ArgumentSchema)
def update_argument(argument_id: int, update: ArgumentUpdateSchema, db: SessionDep):
    argument = db.get(Argument, argument_id)
    if argument is None:
        raise HTTPException(status_code=404, detail="Argument not found")

    data = update.model_dump(exclude_unset=True)
    for field in ("name", "description"):
        if field in data and data[field] is None:
            raise HTTPException(status_code=422, detail=f"The {field} can't be empty")

    if update.writing_id is not None:
        writing = db.get(Writing, update.writing_id)
        if writing is None:
            raise HTTPException(status_code=404, detail="Writing not found")
        if writing.philosopher_id != argument.philosopher_id:
            raise HTTPException(status_code=422, detail="Writing belongs to a different philosopher")

    for field, value in data.items():
        setattr(argument, field, value)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="This philosopher already has an argument with this name")

    db.refresh(argument)

    return argument


@router.delete("/{argument_id}", status_code=204)
def delete_argument(argument_id: int, db: SessionDep):
    argument = db.get(Argument, argument_id)
    if argument is None:
        raise HTTPException(status_code=404, detail="Argument not found")

    db.delete(argument)
    db.commit()
