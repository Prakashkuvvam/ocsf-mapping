import json
from typing import Any

from app.models.mapping import ParsedField


def parse_json_log(log_sample: str) -> tuple[bool, list[ParsedField], str | None]:
    try:
        data = json.loads(log_sample)
    except json.JSONDecodeError as e:
        return False, [], str(e)

    if not isinstance(data, dict):
        if isinstance(data, list):
            if data:
                data = data[0]
            else:
                return False, [], "JSON array is empty"
        else:
            return False, [], "JSON must be an object or array of objects"

    fields = _extract_fields(data)
    return True, fields, None


def _extract_fields(data: dict, prefix: str = "") -> list[ParsedField]:
    fields = []
    for key, value in data.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            nested = _extract_fields(value, path)
            fields.extend(nested)
            fields.append(ParsedField(
                path=path,
                name=key,
                value=value,
                type="object",
                sample=json.dumps(value)[:200],
            ))
        elif isinstance(value, list):
            if value and isinstance(value[0], dict):
                if len(value) > 0:
                    nested = _extract_fields(value[0], path)
                    for f in nested:
                        f.is_array = True
                    fields.extend(nested)
            fields.append(ParsedField(
                path=path,
                name=key,
                value=value,
                type="array",
                sample=str(value)[:200],
            ))
        else:
            fields.append(ParsedField(
                path=path,
                name=key,
                value=value,
                type=_infer_type(value),
                sample=str(value)[:200],
            ))
    return fields


def _infer_type(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean_t"
    if isinstance(value, int):
        return "integer_t"
    if isinstance(value, float):
        return "float_t"
    if isinstance(value, str):
        v = value.strip()
        if _is_timestamp(v):
            return "timestamp_t"
        if _is_ip(v):
            return "ip_t"
        if _is_email(v):
            return "email_t"
        if _is_url(v):
            return "url_t"
        return "string_t"
    return "string_t"


def _is_timestamp(v: str) -> bool:
    if v.isdigit() and len(v) in (10, 13):
        return True
    try:
        from datetime import datetime
        datetime.fromisoformat(v.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


def _is_ip(v: str) -> bool:
    import re
    ipv4 = re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", v)
    if ipv4:
        return True
    if ":" in v and len(v) <= 45:
        return True
    return False


def _is_email(v: str) -> bool:
    return "@" in v and "." in v.split("@")[-1]


def _is_url(v: str) -> bool:
    return v.startswith(("http://", "https://", "ftp://"))
