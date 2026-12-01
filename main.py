from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Argument, ArgumentsConnection, Philosopher, Writing
from schemas import ArgumentCreateSchema, ArgumentSchema, ArgumentUpdateSchema, ArgumentWithConnectionsSchema, ConnectionCreateSchema, ConnectionSchema, PhilosopherSchema, PhilosopherWithArgumentsSchema, WritingBaseSchema, WritingSchema

app = FastAPI()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


SessionDep = Annotated[Session, Depends(get_db)]


@app.get("/philosophers", response_model=list[PhilosopherSchema])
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


@app.get("/philosophers/{philosopher_id}", response_model=PhilosopherWithArgumentsSchema)
def get_philosopher_by_id(philosopher_id: int, db: SessionDep):
    philosopher = db.get(Philosopher, philosopher_id)
    if philosopher is None:
        raise HTTPException(status_code=404, detail="Philosopher not found")
    return philosopher


@app.get("/arguments/{argument_id}", response_model=ArgumentWithConnectionsSchema)
def get_argument_relations(argument_id: int, db: SessionDep):
    argument = db.get(Argument, argument_id)
    if argument is None:
        raise HTTPException(status_code=404, detail="Argument not found")
    return argument


@app.get("/writings", response_model=list[WritingBaseSchema])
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


@app.get("/writings/{writing_id}", response_model=WritingSchema)
def get_writing(writing_id: int, db: SessionDep):
    writing = db.get(Writing, writing_id)
    if writing is None:
        raise HTTPException(status_code=404, detail="Writing not found")
    return writing


@app.post("/arguments", response_model=ArgumentSchema, status_code=201)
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


@app.post("/connections", response_model=ConnectionSchema, status_code=201)
def create_connection(db: SessionDep, connection: ConnectionCreateSchema):
    if connection.source_arg_id == connection.target_arg_id:
        raise HTTPException(status_code=422, detail="An argument can't be connected to itself")

    if db.get(Argument, connection.source_arg_id) is None:
        raise HTTPException(status_code=404, detail="Source argument not found")
    if db.get(Argument, connection.target_arg_id) is None:
        raise HTTPException(status_code=404, detail="Target argument not found")

    db_connection = ArgumentsConnection(**connection.model_dump())
    db.add(db_connection)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="This connection already exists")

    db.refresh(db_connection)

    return db_connection


@app.patch("/arguments/{argument_id}", response_model=ArgumentSchema)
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


@app.delete("/arguments/{argument_id}", status_code=204)
def delete_argument(argument_id: int, db: SessionDep):
    argument = db.get(Argument, argument_id)
    if argument is None:
        raise HTTPException(status_code=404, detail="Argument not found")

    db.delete(argument)
    db.commit()


@app.delete("/connections/{connection_id}", status_code=204)
def delete_connection(connection_id: int, db: SessionDep):
    connection = db.get(ArgumentsConnection, connection_id)
    if connection is None:
        raise HTTPException(status_code=404, detail="Connection not found")

    db.delete(connection)
    db.commit()
