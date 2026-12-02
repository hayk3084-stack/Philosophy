from pydantic import BaseModel, ConfigDict

from models import RelationType


class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class PhilosopherSummarySchema(BaseSchema):
    id: int
    name: str


class PhilosopherSchema(PhilosopherSummarySchema):
    country: str
    school: str
    birth_year: int
    death_year: int
    catch_phrase: str | None


class ArgumentBaseSchema(BaseSchema):
    id: int
    name: str


class ArgumentSchema(ArgumentBaseSchema):
    description: str


class ArgumentSummarySchema(ArgumentBaseSchema):
    philosopher: PhilosopherSummarySchema


class IncomingConnectionSchema(BaseSchema):
    relation_type: RelationType
    source_arg: ArgumentSummarySchema


class OutgoingConnectionSchema(BaseSchema):
    relation_type: RelationType
    target_arg: ArgumentSummarySchema


class PhilosopherWithArgumentsSchema(PhilosopherSchema):
    arguments: list[ArgumentSchema]


class ArgumentWithConnectionsSchema(ArgumentSchema):
    incoming: list[IncomingConnectionSchema]
    outgoing: list[OutgoingConnectionSchema]


class WritingBaseSchema(BaseSchema):
    id: int
    title: str
    kind: str
    publish_year: int
    philosopher: PhilosopherSummarySchema


class WritingSchema(WritingBaseSchema):
    arguments: list[ArgumentBaseSchema]


class ArgumentCreateSchema(BaseModel):
    name: str
    description: str
    philosopher_id: int
    writing_id: int | None = None


class ConnectionCreateSchema(BaseModel):
    source_arg_id: int
    relation_type: RelationType
    target_arg_id: int


class ConnectionSchema(BaseSchema):
    id: int
    source_arg_id: int
    relation_type: RelationType
    target_arg_id: int


class ArgumentUpdateSchema(BaseModel):
    name: str | None = None
    description: str | None = None
    writing_id: int | None = None
