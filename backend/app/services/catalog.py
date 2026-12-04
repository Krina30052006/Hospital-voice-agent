from typing import Any
from pydantic import BaseModel, Field


class Department(BaseModel):
    id: str = Field(alias="_id")
    name: str
    aliases: list[str] = Field(default_factory=list)
    bookable: bool
    is_24x7: bool = False

    model_config = {"populate_by_name": True}


class Doctor(BaseModel):
    id: str = Field(alias="_id")
    name: str
    department_id: str
    specialization: str
    slot_minutes: int

    model_config = {"populate_by_name": True}


class Slot(BaseModel):
    id: str = Field(alias="_id")
    doctor_id: str
    department_id: str
    start: str
    end: str
    status: str
    appointment_id: str | None = None

    model_config = {"populate_by_name": True}


async def list_departments(db: Any) -> list[Department]:
    cursor = db.departments.find({})
    docs = await cursor.to_list(length=100)
    return [Department.model_validate(d) for d in docs]


async def list_doctors(db: Any, department_id: str | None = None) -> list[Doctor]:
    query: dict[str, Any] = {}
    if department_id:
        query["department_id"] = department_id
    cursor = db.doctors.find(query)
    docs = await cursor.to_list(length=100)
    return [Doctor.model_validate(d) for d in docs]
