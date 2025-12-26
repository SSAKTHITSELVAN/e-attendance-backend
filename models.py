# backend/models.py
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from bson import ObjectId

class PyObjectId(ObjectId):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid objectid")
        return ObjectId(v)

    @classmethod
    def __modify_schema__(cls, field_schema):
        field_schema.update(type="string")

# Owner Models
class OwnerRegister(BaseModel):
    company_name: str
    owner_name: str
    phone_number: str
    address: str

class OwnerResponse(BaseModel):
    id: str
    company_name: str
    owner_name: str
    phone_number: str
    address: str
    created_at: datetime

# Employee Models
class EmployeeCreate(BaseModel):
    name: str
    phone_number: str
    address: str
    owner_id: str

class EmployeeResponse(BaseModel):
    id: str
    name: str
    phone_number: str
    address: str
    owner_id: str
    created_at: datetime

# Project Models
class ProjectCreate(BaseModel):
    project_name: str
    location: str
    latitude: float
    longitude: float
    radius: float = 100.0  # meters
    owner_id: str
    is_active: bool = True

class ProjectResponse(BaseModel):
    id: str
    project_name: str
    location: str
    latitude: float
    longitude: float
    radius: float
    owner_id: str
    is_active: bool
    created_at: datetime

# Attendance Models
class CheckIn(BaseModel):
    employee_id: str
    latitude: float
    longitude: float
    project_id: Optional[str] = None

class CheckOut(BaseModel):
    attendance_id: str
    latitude: float
    longitude: float

class AttendanceResponse(BaseModel):
    id: str
    employee_id: str
    employee_name: str
    project_id: str
    project_name: str
    check_in_time: datetime
    check_in_location: dict
    check_out_time: Optional[datetime] = None
    check_out_location: Optional[dict] = None
    total_hours: Optional[float] = None
    status: str  # checked_in, checked_out

# Work Image Models
class WorkImageUpload(BaseModel):
    attendance_id: str
    employee_id: str

class WorkImageResponse(BaseModel):
    id: str
    attendance_id: str
    employee_id: str
    image_url: str
    uploaded_at: datetime

# Login Model
class Login(BaseModel):
    phone_number: str
    user_type: str  # owner or employee