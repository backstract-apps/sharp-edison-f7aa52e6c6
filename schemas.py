from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class UserDetail(BaseModel):
    created_at: datetime.time


class ReadUserDetail(BaseModel):
    created_at: datetime.time
    class Config:
        from_attributes = True


class TestUser(BaseModel):
    created_at: datetime.time
    user_name: Optional[Union[int, float]]=None


class ReadTestUser(BaseModel):
    created_at: datetime.time
    user_name: Optional[Union[int, float]]=None
    class Config:
        from_attributes = True


class People(BaseModel):
    first_name: Optional[str]=None
    last_name: Optional[str]=None
    email: Optional[str]=None
    phone: Optional[str]=None


class ReadPeople(BaseModel):
    first_name: Optional[str]=None
    last_name: Optional[str]=None
    email: Optional[str]=None
    phone: Optional[str]=None
    class Config:
        from_attributes = True




class PutPeopleId(BaseModel):
    id: Union[int, float] = Field(...)
    first_name: Optional[str]=None
    last_name: Optional[str]=None
    email: Optional[str]=None
    phone: Optional[str]=None

    class Config:
        from_attributes = True



class PostPeople(BaseModel):
    first_name: Optional[str]=None
    last_name: Optional[str]=None
    email: str = Field(..., max_length=5)
    phone: Optional[str]=None

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetPeopleIdQueryParams(BaseModel):
    """Query parameter validation for get_people_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeletePeopleIdQueryParams(BaseModel):
    """Query parameter validation for delete_people_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
