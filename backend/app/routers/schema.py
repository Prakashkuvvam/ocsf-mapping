from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.ocsf_schema import get_schema_service

router = APIRouter()


@router.get("/versions")
async def get_versions():
    svc = get_schema_service()
    versions = svc.fetch_versions()
    return {"versions": versions}


@router.get("/{version}/classes")
async def get_classes(version: str):
    svc = get_schema_service()
    try:
        classes = svc.get_classes_list(version)
        return {"classes": classes}
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Version {version} not found: {str(e)}")


@router.get("/{version}/dictionary")
async def get_dictionary(version: str):
    svc = get_schema_service()
    try:
        dictionary = svc.get_dictionary(version)
        return {"dictionary": list(dictionary.keys())}
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{version}/objects")
async def get_objects(version: str):
    svc = get_schema_service()
    try:
        objects = svc.get_all_object_names(version)
        return {"objects": objects}
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{version}/class/{class_name}")
async def get_class_detail(version: str, class_name: str):
    svc = get_schema_service()
    try:
        cls = svc.get_class(version, class_name)
        if not cls:
            raise HTTPException(status_code=404, detail=f"Class {class_name} not found")
        attrs = svc.resolve_class_attributes(version, class_name)
        attr_list = []
        for name, attr in attrs.items():
            if isinstance(attr, dict):
                dict_def = svc.get_attribute_definition(version, name)
                attr_list.append({
                    "name": name,
                    "type": attr.get("type"),
                    "requirement": attr.get("requirement", "optional"),
                    "is_array": attr.get("is_array", False),
                    "object_type": attr.get("object_type"),
                    "caption": dict_def.get("caption", ""),
                    "sibling": dict_def.get("sibling"),
                    "has_enum": dict_def.get("enum") is not None,
                })
        return {
            "class": cls,
            "attributes": attr_list,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
