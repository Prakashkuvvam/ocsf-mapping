from typing import Any

from app.models.mapping import FieldMapping, CaseMapping
from app.services.ocsf_schema import OCSFSchemaService


def generate_output(
    schema: OCSFSchemaService,
    version: str,
    class_name: str,
    mappings: list[FieldMapping],
) -> tuple[dict[str, Any], dict[str, str]]:
    required_attrs = [m for m in mappings if m.requirement == "required" and m.confidence != "none"]
    recommended_attrs = [m for m in mappings if m.requirement == "recommended" and m.confidence != "none"]
    optional_attrs = [m for m in mappings if m.requirement == "optional" and m.confidence != "none"]
    unmapped_required = [m for m in mappings if m.requirement == "required" and m.confidence == "none"]

    result = {}
    sql_cases = {}
    sibling_map: dict[str, FieldMapping] = {}

    def build_path(ocsf_field: str, parent: str = "") -> str:
        return f"{parent}.{ocsf_field}" if parent else ocsf_field

    def process_mapping(m: FieldMapping, parent_key: str = "") -> tuple[Any, str | None]:
        field_path = build_path(m.ocsf_field, parent_key)
        sql = None

        if m.static_value is not None:
            if isinstance(m.static_value, dict) and m.static_value.get("compute"):
                return f"<COMPUTED: {m.static_value['compute']}>", None
            return m.static_value, None

        if m.case_statement and m.enum_values:
            val = _build_case_sql(m.case_statement, m.enum_values, m.ocsf_field, m.sibling_field)
            sql = val
            if m.sibling_field:
                sibling_path = build_path(m.sibling_field, parent_key)
                name_val = _build_sibling_sql(m.case_statement, m.enum_values, m.ocsf_field, m.sibling_field)
                sql = f"{val}\n\n{name_val}"
            return f"<CASE: {m.ocsf_field}>", sql

        if m.children:
            child_obj = {}
            for child in m.children:
                child_val, child_sql = process_mapping(child, field_path)
                if child_val is not None:
                    child_obj[child.ocsf_field] = child_val
                if child_sql:
                    sql = f"{sql or ''}\n{child_sql}".strip()
            if m.is_array:
                return [child_obj], sql
            return child_obj, sql

        if m.log_field:
            return f"${{{m.log_field}}}", None

        return None, None

    def collect_siblings(m: FieldMapping):
        if m.sibling_field:
            if m.sibling_field not in sibling_map:
                sibling_map[m.sibling_field] = m
            else:
                existing = sibling_map[m.sibling_field]
                existing_has = bool(existing.static_value or existing.enum_values)
                new_has = bool(m.static_value or m.enum_values)
                if not existing_has and new_has:
                    sibling_map[m.sibling_field] = m
        if m.children:
            for c in m.children:
                collect_siblings(c)

    for m in mappings:
        collect_siblings(m)

    for m in required_attrs:
        val, sql = process_mapping(m)
        if val is not None:
            result[m.ocsf_field] = val
        if sql:
            sql_cases[m.ocsf_field] = sql

    for m in unmapped_required:
        result[m.ocsf_field] = None

    result["#required"] = "--- required fields above ---"

    for m in recommended_attrs:
        val, sql = process_mapping(m)
        if val is not None:
            result[m.ocsf_field] = val
        if sql:
            sql_cases[m.ocsf_field] = sql

    result["#recommended"] = "--- recommended fields above ---"

    for m in optional_attrs:
        val, sql = process_mapping(m)
        if val is not None:
            result[m.ocsf_field] = val
        if sql:
            sql_cases[m.ocsf_field] = sql

    for sibling_name, parent in sibling_map.items():
        if sibling_name not in result and sibling_name not in [m.ocsf_field for m in unmapped_required]:
            _populate_sibling_json(result, sql_cases, sibling_name, parent, build_path(""))

    result["#unmapped_required"] = [m.ocsf_field for m in unmapped_required]

    return result, sql_cases


def _populate_sibling_json(
    result: dict,
    sql_cases: dict,
    sibling_name: str,
    parent: FieldMapping,
    parent_path: str,
):
    if sibling_name in result:
        return
    enum_def = parent.enum_values or {}
    is_int = all(k.isdigit() for k in enum_def.keys()) if enum_def else False
    _sv = parent.static_value
    _has_sv = bool(_sv and isinstance(_sv, dict) and _sv.get("compute"))
    if not is_int and not _has_sv:
        return
    val = f"<DERIVED: from {parent.ocsf_field}>"
    result[sibling_name] = val


def _extract_caption(val: Any) -> str:
    if isinstance(val, dict):
        return val.get("caption", val.get("description", str(val)))
    return str(val) if val else ""


def _build_case_sql(
    case: CaseMapping,
    enum_def: dict[str, Any],
    field_name: str,
    sibling: str | None,
) -> str:
    is_int_enum = all(k.isdigit() for k in enum_def.keys()) if enum_def else True
    lines = ["CASE"]
    lines.append(f"    WHEN {case.source_field} IS NULL THEN {case.default_unknown}")

    if is_int_enum:
        for caption_lower, key in sorted(case.mappings.items(), key=lambda x: x[1]):
            lines.append(f"    WHEN LOWER({case.source_field}) = '{caption_lower}' THEN {key}")
        lines.append(f"    ELSE {case.default_other}")
    else:
        for source_val in sorted(case.mappings.keys()):
            for k, v in enum_def.items():
                ec = _extract_caption(v)
                if k.lower() == source_val or ec.lower() == source_val:
                    lines.append(f"    WHEN LOWER({case.source_field}) = '{source_val}' THEN '{ec}'")
                    break
        lines.append(f"    ELSE {case.source_field}")

    lines.append(f"END AS {field_name}")
    return "\n".join(lines)


def _build_sibling_sql(
    case: CaseMapping,
    enum_def: dict[str, Any],
    field_name: str,
    sibling: str,
) -> str:
    is_int_enum = all(k.isdigit() for k in enum_def.keys()) if enum_def else True
    if not is_int_enum:
        return ""
    lines = ["CASE"]
    lines.append(f"    WHEN {case.source_field} IS NULL THEN 'Unknown'")

    for caption_lower in sorted(case.mappings.keys()):
        for k, v in enum_def.items():
            ec = _extract_caption(v)
            if ec.lower() == caption_lower:
                lines.append(f"    WHEN LOWER({case.source_field}) = '{caption_lower}' THEN '{ec}'")
                break

    lines.append(f"    ELSE {case.source_field}")
    lines.append(f"END AS {sibling}")
    return "\n".join(lines)
