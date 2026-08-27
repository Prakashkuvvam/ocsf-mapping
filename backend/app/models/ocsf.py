from pydantic import BaseModel
from typing import Optional, Any


class OCSFAttribute(BaseModel):
    name: str
    type: str
    caption: str
    description: str
    requirement: str
    group: Optional[str] = None
    is_array: bool = False
    object_type: Optional[str] = None
    sibling: Optional[str] = None
    enum: Optional[dict[str, str]] = None
    profiles: Optional[list[str]] = None


class OCSFClass(BaseModel):
    name: str
    caption: str
    description: str
    uid: int
    category_uid: int
    category_name: Optional[str] = None
    extends: Optional[str] = None
    attributes: dict[str, OCSFAttribute]
    profiles: list[str] = []


class OCSFObject(BaseModel):
    name: str
    caption: str
    description: str
    extends: Optional[str] = None
    attributes: dict[str, OCSFAttribute]


class OCSFDictionary(BaseModel):
    attributes: dict[str, Any]


class SchemaVersion(BaseModel):
    version: str
    url: str
