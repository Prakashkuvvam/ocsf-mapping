from fastapi import APIRouter, HTTPException

from app.models.mapping import (
    SuggestMappingsRequest,
    SuggestMappingsResponse,
    GenerateOutputRequest,
    GenerateOutputResponse,
    FieldMapping,
)
from app.services.ocsf_schema import get_schema_service
from app.services.mapping_engine import suggest_mappings
from app.services.output_generator import generate_output

router = APIRouter()


@router.post("/suggest-mappings", response_model=SuggestMappingsResponse)
async def get_suggested_mappings(req: SuggestMappingsRequest):
    svc = get_schema_service()
    try:
        cls = svc.get_class(req.version, req.class_name)
        if not cls:
            raise HTTPException(status_code=404, detail=f"Class {req.class_name} not found in version {req.version}")
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

    mappings, unmapped = suggest_mappings(
        svc, req.version, req.class_name, req.profiles, req.fields
    )

    return SuggestMappingsResponse(
        class_name=req.class_name,
        class_caption=cls.get("caption", req.class_name),
        mappings=mappings,
        unmapped_fields=unmapped,
    )


@router.post("/generate-output", response_model=GenerateOutputResponse)
async def generate_ocsf_output(req: GenerateOutputRequest):
    svc = get_schema_service()
    try:
        ocsf_json, sql_cases = generate_output(
            svc, req.version, req.class_name, req.mappings
        )
        return GenerateOutputResponse(
            ocsf_json=ocsf_json,
            sql_case_statements=sql_cases,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
