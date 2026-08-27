from fastapi import APIRouter, HTTPException

from app.models.mapping import AnalyzeRequest, AnalyzeResponse, ParsedField, DetectResponse, ClassSuggestion
from app.services.log_parser import parse_json_log
from app.services.class_detector import detect_class
from app.services.ocsf_schema import get_schema_service

router = APIRouter()


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_log(req: AnalyzeRequest):
    is_valid, fields, error = parse_json_log(req.log_sample)
    return AnalyzeResponse(
        fields=fields,
        is_valid_json=is_valid,
        parse_error=error,
    )


@router.post("/detect-class", response_model=DetectResponse)
async def detect_event_class(req: AnalyzeRequest):
    is_valid, fields, error = parse_json_log(req.log_sample)
    if not is_valid:
        raise HTTPException(status_code=400, detail=f"Invalid JSON: {error}")

    svc = get_schema_service()
    versions = svc.fetch_versions()
    default_version = versions[0] if versions else "1.8.0"

    field_names = [f.name for f in fields]
    field_types = {f.name: f.type for f in fields}

    suggestions = detect_class(svc, default_version, field_names, field_types)
    return DetectResponse(suggestions=suggestions)


@router.post("/detect-class/{version}")
async def detect_event_class_version(version: str, req: AnalyzeRequest):
    is_valid, fields, error = parse_json_log(req.log_sample)
    if not is_valid:
        raise HTTPException(status_code=400, detail=f"Invalid JSON: {error}")

    svc = get_schema_service()
    field_names = [f.name for f in fields]
    field_types = {f.name: f.type for f in fields}

    suggestions = detect_class(svc, version, field_names, field_types)
    return DetectResponse(suggestions=suggestions)
