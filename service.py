from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse
import models, schemas
import boto3
import jwt
from datetime import datetime
import requests
import math
import os
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from resources import ResourceManager

import httpx


load_dotenv()


def convert_to_datetime(date_string):
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


async def get_people_id(
    request: Request, db: Session, resources: ResourceManager, id: Union[int, float]
):

    query = db.query(models.People)
    query = query.filter(and_(models.People.id == id))

    people_one = query.first()

    people_one = (
        (people_one.to_dict() if hasattr(people_one, "to_dict") else vars(people_one))
        if people_one
        else people_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"people_one": people_one},
    }
    return res


async def get_people(request: Request, db: Session, resources: ResourceManager):

    query = db.query(models.People)

    people_all = query.all()
    people_all = (
        [new_data.to_dict() for new_data in people_all] if people_all else people_all
    )

    res = {"status": 200, "message": "success", "data": {"people_all": people_all}}
    return res


async def put_people_id(
    request: Request,
    db: Session,
    resources: ResourceManager,
    raw_data: schemas.PutPeopleId,
):
    id: Union[int, float] = raw_data.id
    first_name: str = raw_data.first_name
    last_name: str = raw_data.last_name
    email: str = raw_data.email
    phone: str = raw_data.phone

    query = db.query(models.People)
    query = query.filter(and_(models.People.id == id))
    people_edited_record = query.first()

    if people_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "phone": phone,
            "last_name": last_name,
            "first_name": first_name,
        }.items():
            setattr(people_edited_record, key, value)

        db.commit()

        db.refresh(people_edited_record)

        people_edited_record = (
            people_edited_record.to_dict()
            if hasattr(people_edited_record, "to_dict")
            else vars(people_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"people_edited_record": people_edited_record},
    }
    return res


async def delete_people_id(
    request: Request, db: Session, resources: ResourceManager, id: Union[int, float]
):

    query = db.query(models.People)
    query = query.filter(and_(models.People.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        people_deleted = record_to_delete.to_dict()
    else:
        people_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"people_deleted": people_deleted},
    }
    return res


async def post_people(
    request: Request,
    db: Session,
    resources: ResourceManager,
    raw_data: schemas.PostPeople,
    images: UploadFile,
):
    first_name: str = raw_data.first_name
    last_name: str = raw_data.last_name
    email: str = raw_data.email
    phone: str = raw_data.phone

    record_to_be_added = {
        "email": email,
        "phone": phone,
        "last_name": last_name,
        "first_name": first_name,
    }
    new_people = models.People(**record_to_be_added)
    db.add(new_people)
    db.commit()
    db.refresh(new_people)
    people_inserted_record = new_people.to_dict()

    # S3 Upload Operation - Platform Provisioned
    resource_id, resource_type = resources.get_resource_info(
        "resource_storage_e7ab61fb500b4f7f94245483212d0b0d"
    )
    api_base_path = resources.get_api_base_path(resource_type)

    # Stream file without loading into memory
    await images.seek(0)  # Reset file pointer
    async with httpx.AsyncClient() as client:
        upload_params = {}
        upload_params["object_key"] = images.filename

        upload_response = await client.post(
            f"{resources.platform_base_url}{api_base_path}/{resource_id}/files",
            headers=await resources.get_platform_auth_headers(),
            files={
                "file": (
                    upload_params.get("object_key", images.filename),
                    images.file,
                    images.content_type,
                )
            },
            params=upload_params,
        )
        response_data = upload_response.json()
    test_images = response_data.get("value", response_data)

    # testing
    # S3 Download Operation - Platform Provisioned
    resource_id, resource_type = resources.get_resource_info(
        "resource_storage_e7ab61fb500b4f7f94245483212d0b0d"
    )
    api_base_path = resources.get_api_base_path(resource_type)

    try:
        async with httpx.AsyncClient() as client:

            # Generate presigned URL with expiration
            download_response = await client.get(
                f"{resources.platform_base_url}{api_base_path}/{resource_id}/files/{phone}?expiration_minutes=1",
                headers=await resources.get_platform_auth_headers(),
            )

        if download_response.status_code == 200:
            response_data = download_response.json()
            file_data = response_data.get("value", {})
            test_images_time = {
                "success": True,
                "file_url": file_data.get("file_url"),
                "file_key": file_data.get("file_key"),
                "content_type": file_data.get("content_type"),
                "size": file_data.get("size"),
                "last_modified": file_data.get("last_modified"),
                "etag": file_data.get("etag"),
                "expires_in": file_data.get("expires_in", 1 * 60),
                "error": None,
            }
        else:
            test_images_time = {
                "success": False,
                "file_url": None,
                "error": download_response.text,
            }
    except Exception as e:
        test_images_time = {
            "success": False,
            "file_url": None,
            "error": f"Failed to download file: {str(e)}",
        }

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"people_inserted_record": people_inserted_record},
    }
    return res
