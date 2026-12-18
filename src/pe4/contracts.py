"""Versioned business contract; all fields and outputs are explicit."""
from typing import Literal, Protocol
from pydantic import BaseModel, ConfigDict, Field

State=Literal["pendiente","en_revision","cerrado"]

class Case(BaseModel):
    model_config=ConfigDict(extra="forbid")
    contract_version: Literal["1.0"]="1.0"
    caso: str=Field(pattern=r"^MC-[0-9]{3}$")
    estado: State
    version: int=Field(ge=0)

class Receipt(Case):
    operacion: str
    resultado: Literal["executed","duplicate","noop"]

class CasePort(Protocol):
    def leer(self, caso: str, sesion: str) -> dict: ...
    def escribir(self, operacion: str, caso: str, estado: State,
                 version_esperada: int, sesion: str) -> dict: ...

class LegacyMappingAdapter:
    """Maps a versioned legacy gateway while retaining command IDs and revisions."""
    def __init__(self, gateway): self.gateway=gateway
    def leer(self, caso, sesion):
        row=self.gateway.read(caso,sesion)
        return Case(caso=row["CASE_NO"],estado={"P":"pendiente","R":"en_revision","C":"cerrado"}[row["STATUS"]],
                    version=row["REV"]).model_dump()
    def escribir(self, operacion, caso, estado, version_esperada, sesion):
        row=self.gateway.change({"COMMAND_ID":operacion,"CASE_NO":caso,
            "STATUS":{"pendiente":"P","en_revision":"R","cerrado":"C"}[estado],
            "EXPECTED_REV":version_esperada},sesion)
        return Receipt(caso=row["CASE_NO"],estado={"P":"pendiente","R":"en_revision","C":"cerrado"}[row["STATUS"]],
            version=row["REV"],operacion=operacion,resultado=row["RESULT"]).model_dump()
