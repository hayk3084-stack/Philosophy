from fastapi import APIRouter, HTTPException
from sqlalchemy.exc import IntegrityError

from database import SessionDep
from models import Argument, ArgumentsConnection
from schemas import ConnectionCreateSchema, ConnectionSchema


router = APIRouter(prefix="/connections", tags=["connections"])


@router.post("", response_model=ConnectionSchema, status_code=201)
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


@router.delete("/{connection_id}", status_code=204)
def delete_connection(connection_id: int, db: SessionDep):
    connection = db.get(ArgumentsConnection, connection_id)
    if connection is None:
        raise HTTPException(status_code=404, detail="Connection not found")

    db.delete(connection)
    db.commit()
