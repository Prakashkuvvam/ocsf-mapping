from app.services.ocsf_schema import OCSFSchemaService
from app.models.mapping import ParsedField, FieldMapping, CaseMapping


ALWAYS_CONSTANT = {"class_uid", "category_uid", "class_name", "category_name"}
COMPUTED = {"type_uid"}


def _get_req_order(req: str) -> int:
    order = {"required": 0, "recommended": 1, "optional": 2}
    return order.get(req, 3)


def suggest_mappings(
    schema: OCSFSchemaService,
    version: str,
    class_name: str,
    profiles: list[str],
    fields: list[ParsedField],
) -> tuple[list[FieldMapping], list[str]]:
    attrs = schema.resolve_class_attributes(version, class_name, profiles)
    dictionary = schema.get_dictionary(version)

    log_field_map = {}
    for f in fields:
        key = f.name.lower().replace("-", "_")
        log_field_map[key] = f
        key2 = f.path.lower().replace("-", "_").replace(".", "_")
        log_field_map[key2] = f

    mapped: list[FieldMapping] = []
    unmapped: list[str] = []
    mapped_log_fields = set()

    cls = schema.get_class(version, class_name)

    if cls:
        constant_values = {
            "class_uid": cls.get("uid"),
            "category_uid": cls.get("category_uid"),
            "class_name": cls.get("caption"),
            "category_name": cls.get("category_name"),
        }
        for field_name, value in constant_values.items():
            if field_name not in attrs or value is None:
                continue
            attr_def = attrs[field_name]
            a_type = attr_def.get("type", "integer_t") if isinstance(attr_def, dict) else "integer_t"
            a_req = attr_def.get("requirement", "optional") if isinstance(attr_def, dict) else "optional"
            a_enum = attr_def.get("enum") if isinstance(attr_def, dict) else None
            a_sibling = attr_def.get("sibling") if isinstance(attr_def, dict) else None
            mapped.append(FieldMapping(
                log_field="",
                ocsf_field=field_name,
                ocsf_type=a_type,
                requirement=a_req,
                confidence="high",
                is_array=False,
                static_value=value,
                enum_values=a_enum,
                sibling_field=a_sibling,
            ))

    sorted_attrs = sorted(
        attrs.items(),
        key=lambda x: (_get_req_order(x[1].get("requirement", "optional") if isinstance(x[1], dict) else "optional"), x[0])
    )

    for attr_name, attr_def in sorted_attrs:
        if not isinstance(attr_def, dict):
            continue
        if attr_name in ALWAYS_CONSTANT:
            continue

        req = attr_def.get("requirement", "optional")
        attr_type = attr_def.get("type", "string_t")
        is_array = attr_def.get("is_array", False)
        object_type = attr_def.get("object_type")
        attr_profiles = attr_def.get("profiles", [])

        if attr_profiles and not any(p in profiles for p in attr_profiles):
            if attr_name not in ("type_uid", "class_uid", "category_uid", "activity_id", "severity_id", "time", "metadata"):
                continue

        enum_def = schema.get_attribute_enum(version, attr_name)
        dict_def = schema.get_attribute_definition(version, attr_name)
        sibling = dict_def.get("sibling")

        is_object = object_type and attr_type == "object_t"
        children = None
        best_match = None
        alias_source = None

        if is_object:
            children = _resolve_object_mappings(
                schema, version, object_type, log_field_map, mapped_log_fields, profiles,
                parent_attr_name=attr_name
            )
            for log_key, log_field_obj in log_field_map.items():
                if log_key in mapped_log_fields:
                    continue
                ocsf_target = COMMON_ALIASES.get(log_key)
                if ocsf_target == attr_name:
                    alias_source = log_key
                    break

        if not is_object:
            best_match = _find_best_match(attr_name, log_field_map, mapped_log_fields)
            if not best_match:
                for log_key, log_field_obj in log_field_map.items():
                    if log_key in mapped_log_fields:
                        continue
                    ocsf_target = COMMON_ALIASES.get(log_key)
                    if ocsf_target == attr_name:
                        alias_source = log_key
                        break

        if alias_source:
            mapped_log_fields.add(alias_source)
            best_match = log_field_map[alias_source].name or log_field_map[alias_source].path

        case_stmt = None
        if enum_def:
            case_stmt = _build_case_mapping(attr_name, best_match, enum_def)

        static_val = None
        if attr_name in COMPUTED and cls:
            static_val = {"compute": "class_uid * 100 + activity_id", "class_uid": cls.get("uid")}

        has_children_match = children and any(c.confidence != "none" for c in children)
        if static_val is not None:
            confidence = "high"
        elif is_object and not best_match:
            confidence = "partial" if has_children_match else "none"
        else:
            confidence = "high" if best_match else ("partial" if has_children_match else "none")

        mapping = FieldMapping(
            log_field=best_match or "",
            ocsf_field=attr_name,
            ocsf_type=attr_type,
            requirement=req,
            confidence=confidence if (best_match or static_val is not None or (children and any(c.confidence != "none" for c in children))) else "none",
            is_array=is_array,
            object_type=object_type,
            case_statement=case_stmt,
            children=children,
            enum_values=enum_def,
            sibling_field=sibling,
            static_value=static_val,
            profiles=attr_profiles if attr_profiles else None,
        )
        mapped.append(mapping)

    mapped.sort(key=lambda m: (_get_req_order(m.requirement), m.ocsf_field))

    for f in fields:
        if f.name not in mapped_log_fields and f.path not in mapped_log_fields:
            unmapped.append(f.name if f.name else f.path)

    return mapped, unmapped


def _find_best_match(attr_name: str, log_field_map: dict, mapped_log_fields: set) -> str | None:
    if attr_name in log_field_map:
        mapped_log_fields.add(attr_name)
        return attr_name

    attr_clean = attr_name.lower().replace("_", "").replace("-", "")
    for log_key, log_field in log_field_map.items():
        log_clean = log_key.lower().replace("_", "").replace("-", "")
        if log_clean == attr_clean and log_key not in mapped_log_fields:
            mapped_log_fields.add(log_key)
            return log_field.name or log_field.path

    attr_parts = set(attr_name.lower().split("_"))
    for log_key, log_field in log_field_map.items():
        log_parts = set(log_key.lower().split("_"))
        common = attr_parts & log_parts
        if len(common) >= min(len(attr_parts), len(log_parts)) * 0.7 and log_key not in mapped_log_fields:
            if len(common) >= 2:
                mapped_log_fields.add(log_key)
                return log_field.name or log_field.path

    return None


COMMON_ALIASES = {
    "src_ip": "src_endpoint",
    "src_port": "src_endpoint",
    "dst_ip": "dst_endpoint",
    "dst_port": "dst_endpoint",
    "source_ip": "src_endpoint",
    "destination_ip": "dst_endpoint",
    "dest_ip": "dst_endpoint",
    "dest_port": "dst_endpoint",
    "source_port": "src_endpoint",
    "protocol": "protocol_name",
    "proto": "protocol_name",
    "user": "user",
    "username": "user",
    "host": "device",
    "hostname": "device",
}


def _derive_prefix(parent_attr_name: str, object_name: str) -> str:
    """Derive prefix from parent attribute name (e.g. src_endpoint -> src_)."""
    parts = parent_attr_name.lower().split("_")
    if len(parts) > 1:
        return "_".join(parts[:-1]) + "_"
    return parent_attr_name.lower() + "_"


def _resolve_object_mappings(
    schema: OCSFSchemaService,
    version: str,
    object_name: str,
    log_field_map: dict,
    mapped_log_fields: set,
    profiles: list[str],
    parent_attr_name: str = "",
    _visited: set[str] | None = None,
    _depth: int = 0,
) -> list[FieldMapping]:
    if _visited is None:
        _visited = set()
    resolve_key = f"{object_name}:{parent_attr_name}"
    if resolve_key in _visited:
        return []
    _visited.add(resolve_key)

    obj_attrs = schema.resolve_object_attributes(version, object_name)
    if not obj_attrs:
        return []

    prefix = _derive_prefix(parent_attr_name, object_name) if parent_attr_name else ""
    child_prefixes = set()
    for log_key in log_field_map:
        lk = log_key.lower()
        if prefix and lk.startswith(prefix):
            child_prefixes.add(log_key)

    children = []
    for attr_name, attr_def in obj_attrs.items():
        if not isinstance(attr_def, dict):
            continue
        attr_type = attr_def.get("type", "string_t")
        is_array = attr_def.get("is_array", False)
        object_type = attr_def.get("object_type")

        best = _find_best_match(attr_name, log_field_map, mapped_log_fields)

        if not best and child_prefixes:
            attr_clean = attr_name.lower().replace("_", "")
            for prefix_key in sorted(child_prefixes):
                suffix = prefix_key.lower().replace(prefix, "", 1)
                suffix_clean = suffix.replace("_", "")
                if suffix_clean == attr_clean or (len(suffix_clean) > 2 and (suffix_clean in attr_clean or attr_clean in suffix_clean)):
                    if prefix_key not in mapped_log_fields:
                        mapped_log_fields.add(prefix_key)
                        best = log_field_map[prefix_key].name or log_field_map[prefix_key].path
                        break

        if not best:
            for log_key, log_field_obj in log_field_map.items():
                if log_key in mapped_log_fields:
                    continue
                lc = log_key.lower().replace("-", "_")
                ac = attr_name.lower().replace("-", "_")
                if lc == ac:
                    mapped_log_fields.add(log_key)
                    best = log_field_obj.name or log_field_obj.path
                    break

        if not best and _depth <= 1:
            alias_target = COMMON_ALIASES.get(attr_name)
            if alias_target and alias_target in log_field_map and log_field_map[alias_target].name not in mapped_log_fields:
                lf = log_field_map[alias_target]
                if alias_target not in mapped_log_fields:
                    mapped_log_fields.add(alias_target)
                    best = lf.name or lf.path

        if not best and _depth <= 1:
            for log_key, ocsf_target in COMMON_ALIASES.items():
                if ocsf_target == attr_name and log_key in log_field_map and log_key not in mapped_log_fields:
                    mapped_log_fields.add(log_key)
                    best = log_field_map[log_key].name or log_field_map[log_key].path
                    break

        enum_def = schema.get_attribute_enum(version, attr_name)
        dict_def = schema.get_attribute_definition(version, attr_name)
        sibling = dict_def.get("sibling")

        case_stmt = None
        if enum_def:
            case_stmt = _build_case_mapping(attr_name, best, enum_def)

        sub_children = None
        if object_type and attr_type == "object_t":
            sub_children = _resolve_object_mappings(
                schema, version, object_type, log_field_map, mapped_log_fields, profiles,
                parent_attr_name=attr_name, _visited=_visited, _depth=_depth + 1
            )

        children.append(FieldMapping(
            log_field=best or "",
            ocsf_field=attr_name,
            ocsf_type=attr_type,
            requirement=attr_def.get("requirement", "optional"),
            confidence="high" if best else "none",
            is_array=is_array,
            object_type=object_type,
            case_statement=case_stmt,
            children=sub_children,
            enum_values=enum_def,
            sibling_field=sibling,
        ))

    return children


def _extract_enum_caption(key: str, val: dict | str | None) -> str:
    if isinstance(val, dict):
        return val.get("caption", val.get("description", str(key)))
    return str(val) if val else str(key)


def _build_case_mapping(attr_name: str, log_field: str | None, enum_def: dict) -> CaseMapping | None:
    all_int_keys = all(k.isdigit() for k in enum_def.keys()) if enum_def else False

    if all_int_keys:
        mappings = {}
        for key, val in enum_def.items():
            ik = int(key)
            if ik not in (0, 99):
                caption = _extract_enum_caption(key, val)
                mappings[caption.lower()] = ik
        return CaseMapping(
            source_field=log_field or attr_name,
            target_field=attr_name,
            mappings=mappings,
            default_unknown=0,
            default_other=99,
        )
    else:
        mappings = {}
        for key, val in enum_def.items():
            caption = _extract_enum_caption(key, val)
            mappings[key.lower()] = 0
        return CaseMapping(
            source_field=log_field or attr_name,
            target_field=attr_name,
            mappings=mappings,
            default_unknown=0,
            default_other=0,
        )
