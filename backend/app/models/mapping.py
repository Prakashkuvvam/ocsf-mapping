from pydantic import BaseModel
from typing import Optional, Any


class AnalyzeRequest(BaseModel):
    log_sample: str


class ParsedField(BaseModel):
    path: str
    name: str
    value: Any
    type: str
    sample: Optional[str] = None


class AnalyzeResponse(BaseModel):
    fields: list[ParsedField]
    is_valid_json: bool
    parse_error: Optional[str] = None


class ClassSuggestion(BaseModel):
    name: str
    caption: str
    confidence: float
    description: str
    uid: int
    category_uid: int
    category_name: str


class DetectResponse(BaseModel):
    suggestions: list[ClassSuggestion]


class CaseMapping(BaseModel):
    source_field: str
    target_field: str
    mappings: dict[str, int]
    default_unknown: int = 0
    default_other: int = 99


class FieldMapping(BaseModel):
    log_field: str
    ocsf_field: str
    ocsf_type: str
    requirement: str
    confidence: str
    is_array: bool
    object_type: Optional[str] = None
    case_statement: Optional[CaseMapping] = None
    static_value: Optional[Any] = None
    children: Optional[list["FieldMapping"]] = None
    enum_values: Optional[dict[str, Any]] = None
    sibling_field: Optional[str] = None
    profiles: Optional[list[str]] = None


class SuggestMappingsRequest(BaseModel):
    version: str
    class_name: str
    profiles: list[str] = []
    fields: list[ParsedField]


class SuggestMappingsResponse(BaseModel):
    class_name: str
    class_caption: str
    mappings: list[FieldMapping]
    unmapped_fields: list[str]


class GenerateOutputRequest(BaseModel):
    version: str
    class_name: str
    profiles: list[str] = []
    mappings: list[FieldMapping]


class GenerateOutputResponse(BaseModel):
    ocsf_json: dict[str, Any]
    sql_case_statements: dict[str, str]
