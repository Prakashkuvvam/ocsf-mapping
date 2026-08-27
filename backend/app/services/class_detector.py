from app.services.ocsf_schema import OCSFSchemaService
from app.models.mapping import ClassSuggestion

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
    "target": "dst_endpoint",
    "host": "device",
    "hostname": "device",
    "computer": "device",
    "endpoint": "device",
    "username": "user",
    "user_name": "user",
    "account_name": "user",
    "user_id": "user",
    "account_id": "user",
    "process_name": "process",
    "process_path": "process",
    "pid": "process",
    "parent_pid": "process",
    "file_name": "file",
    "file_path": "file",
    "file_hash": "file",
    "hash": "file",
    "md5": "file",
    "sha1": "file",
    "sha256": "file",
    "event_id": "metadata",
    "event_code": "metadata",
    "log_source": "metadata",
    "log_name": "metadata",
    "provider": "metadata",
    "product": "metadata",
    "vendor": "metadata",
    "category": "category_name",
    "type": "type_name",
    "protocol": "protocol_name",
    "proto": "protocol_name",
    "app_protocol": "app_protocol_name",
    "url": "http_request",
    "uri": "http_request",
    "method": "http_request",
    "user_agent": "http_request",
    "referer": "http_request",
    "referrer": "http_request",
    "status": "status",
    "status_code": "status_code",
    "error": "status_detail",
    "error_msg": "status_detail",
    "error_message": "status_detail",
    "reason": "status_detail",
}

COMMON_BASE_FIELDS = {
    "time", "type_uid", "class_uid", "category_uid", "severity_id",
    "activity_id", "metadata", "message", "severity", "action",
    "action_id", "status", "status_id", "status_code", "status_detail",
    "confidence", "confidence_id", "confidence_score",
    "count", "duration", "start_time", "end_time",
    "disposition", "disposition_id",
    "observables", "enrichments",
    "raw_data", "unmapped",
    "is_alert", "timezone_offset",
}

CLASS_KEYWORDS = {
    "network_activity": {"ip", "port", "protocol", "src", "dst", "connection", "traffic", "flow", "packet", "network", "firewall"},
    "dns_activity": {"dns", "domain", "query", "resolution", "hostname", "nameserver"},
    "http_activity": {"http", "url", "uri", "request", "response", "method", "user_agent", "referrer", "status_code"},
    "authentication": {"auth", "login", "password", "credential", "token", "session", "mfa", "sso", "ldap", "logon"},
    "process_activity": {"process", "pid", "command", "executable", "binary", "runtime", "proc"},
    "file_activity": {"file", "path", "directory", "folder", "extension", "size", "hash", "md5", "sha256"},
    "email_activity": {"email", "mail", "sender", "recipient", "subject", "attachment", "spam"},
    "security_finding": {"alert", "finding", "threat", "malware", "virus", "detection", "signature", "rule"},
    "vulnerability_finding": {"vulnerability", "cve", "cwe", "patch", "version", "software", "package"},
    "account_change": {"account", "user", "group", "permission", "role", "privilege"},
    "api_activity": {"api", "endpoint", "request", "response", "service", "cloud", "aws", "azure"},
    "database_activity": {"database", "db", "sql", "query", "table", "schema", "data"},
    "memory_activity": {"memory", "heap", "stack", "allocation"},
    "kernel_activity": {"kernel", "syscall", "module"},
    "network_file_activity": {"smb", "nfs", "cifs", "share", "file"},
    "rpc_activity": {"rpc", "opnum", "dce", "interface"},
    "scheduled_job_activity": {"schedule", "cron", "job", "task"},
    "driver_activity": {"driver", "kernel", "device"},
    "container_activity": {"container", "docker", "kube", "pod"},
    "cloud_activity": {"cloud", "aws", "gcp", "azure", "instance"},
    "registry_key_activity": {"registry", "reg_key"},
    "registry_value_activity": {"registry", "reg_value"},
    "service_activity": {"service", "daemon"},
    "windows_service_activity": {"service", "win"},
    "windows_resource_activity": {"resource", "win"},
    "keyboard_info": {"keyboard", "key"},
    "snapshot_activity": {"snapshot"},
    "data_security_finding": {"data", "security", "finding", "dlp"},
    "scan_activity": {"scan", "vulnerability"},
    "detection_finding": {"detection", "finding"},
    "compliance_finding": {"compliance", "finding"},
    "audit_activity": {"audit", "event"},
    "config_state": {"config", "state"},
    "entity_management": {"entity", "management"},
    "incident_finding": {"incident", "finding"},
    "databucket_activity": {"databucket", "bucket"},
    "module_activity": {"module", "library", "dll"},
    "event_log_actvity": {"event_log", "log", "eventlog", "windows_event"},
    "script_activity": {"script", "powershell", "python", "bash", "shell"},
    "kernel_extension_activity": {"kernel", "extension", "kext", "driver"},
    "user_access_audit": {"user", "access", "audit", "permission"},
    "group_management": {"group", "management", "membership"},
    "user_management": {"user", "management", "account"},
    "application_lifecycle": {"application", "app", "install", "uninstall", "lifecycle"},
    "inventory_info": {"inventory", "asset", "software", "hardware"},
    "patch_state": {"patch", "update", "fix"},
    "device_config_state": {"device", "config", "compliance"},
    "network_observation": {"observation", "netflow", "observation"},
    "ospf_activity": {"ospf", "route", "router"},
    "bgp_activity": {"bgp", "route", "router"},
    "dhcp_activity": {"dhcp", "lease", "ip"},
    "rdp_activity": {"rdp", "remote", "desktop"},
    "ssh_activity": {"ssh", "secure", "shell"},
    "sms_activity": {"sms", "text", "message"},
    "ftp_activity": {"ftp", "file", "transfer"},
    "proxy_activity": {"proxy", "forward", "gateway"},
    "NTP_activity": {"ntp", "time", "clock"},
    "smtp_activity": {"smtp", "mail", "email"},
}

def _auto_keywords(cls_name: str) -> set[str]:
    parts = cls_name.replace("-", "_").split("_")
    result = set(parts)
    result.discard("activity")
    result.discard("finding")
    result.discard("info")
    result.discard("management")
    return result

def _score_field_against_attr(log_field: str, ocsf_attr: str) -> float:
    if log_field == ocsf_attr:
        return 1.0
    log_clean = log_field.replace("_", "").replace("-", "")
    ocsf_clean = ocsf_attr.replace("_", "").replace("-", "")
    if log_clean == ocsf_clean:
        return 0.95
    if log_clean in ocsf_clean or ocsf_clean in log_clean:
        overlap = len(set(log_clean) & set(ocsf_clean)) / max(len(set(ocsf_clean)), 1)
        if overlap > 0.6:
            return 0.5 * overlap
    return 0.0


def detect_class(
    schema: OCSFSchemaService,
    version: str,
    field_names: list[str],
    field_types: dict[str, str],
) -> list[ClassSuggestion]:
    classes = schema.get_classes_list(version)
    dictionary = schema.get_dictionary(version)

    field_lower = {f.lower().replace("-", "_"): f for f in field_names}
    all_attr_names = set(dictionary.keys())

    scored = []
    for cls in classes:
        cls_name = cls["name"]

        exact_matches = 0
        alias_matches = 0
        partial_matches = 0
        matched_attrs = set()

        for log_field, orig_field in field_lower.items():
            best_score = 0
            best_match = None

            for ocsf_attr in all_attr_names:
                score = _score_field_against_attr(log_field, ocsf_attr)
                if score > best_score:
                    best_score = score
                    best_match = ocsf_attr

            alias = COMMON_ALIASES.get(log_field)
            if alias and alias in all_attr_names:
                if 0.7 > best_score:
                    best_score = 0.7
                    best_match = alias

            if best_match:
                if best_score >= 0.9:
                    exact_matches += 1
                elif best_score >= 0.5:
                    alias_matches += 1
                else:
                    partial_matches += 1
                matched_attrs.add(best_match)

        if exact_matches == 0 and alias_matches == 0 and partial_matches == 0:
            continue

        keywords = CLASS_KEYWORDS.get(cls_name) or _auto_keywords(cls_name)

        field_text = " ".join(field_lower.keys())
        keyword_hits = sum(1 for kw in keywords if kw in field_text)

        field_ratio = (exact_matches + alias_matches * 0.5) / max(len(field_names), 1)

        keyword_score = min(keyword_hits * 0.25, 0.7)
        match_score = min(field_ratio * 0.3, 0.3)

        if cls_name == "base_event":
            confidence = 0.0
        else:
            confidence = match_score + keyword_score
            confidence = min(confidence, 1.0)

        if keyword_hits > 0 or (field_ratio > 0.5 and exact_matches >= 2) or (field_ratio > 0 and keyword_hits > 0):
            scored.append(ClassSuggestion(
                name=cls_name,
                caption=cls["caption"],
                confidence=round(confidence, 3),
                description=cls["description"],
                uid=cls.get("uid", 0),
                category_uid=cls.get("category_uid", 0),
                category_name=cls.get("category_name", ""),
            ))

    if not scored:
        fallback = _get_fallback_classes(classes, field_names)
        scored.extend(fallback)

    scored.sort(key=lambda x: x.confidence, reverse=True)
    return scored[:10]


def _get_fallback_classes(
    classes: list[dict], field_names: list[str]
) -> list[ClassSuggestion]:
    field_lower = {f.lower() for f in field_names}
    known_ocsf = {v.lower(): k for k, v in COMMON_ALIASES.items()}
    known_ocsf.update({f: f for f in COMMON_BASE_FIELDS})

    matched_terms = set()
    for f in field_lower:
        for ocsf_term in known_ocsf:
            if ocsf_term in f or f in ocsf_term:
                matched_terms.add(known_ocsf[ocsf_term])

    keyword_class_map = {
        "network_activity": {"ip", "port", "protocol", "src", "dst", "connection", "traffic", "flow", "packet"},
        "dns_activity": {"dns", "domain", "query", "resolution", "hostname"},
        "http_activity": {"http", "url", "uri", "request", "response", "method", "user_agent", "referrer", "status_code"},
        "authentication": {"auth", "login", "password", "credential", "token", "session", "mfa", "sso", "ldap"},
        "process_activity": {"process", "pid", "command", "executable", "binary", "runtime"},
        "file_activity": {"file", "path", "directory", "folder", "extension", "size", "hash", "md5", "sha256"},
        "email_activity": {"email", "mail", "sender", "recipient", "subject", "attachment"},
        "security_finding": {"alert", "finding", "threat", "malware", "virus", "detection", "signature", "rule"},
        "vulnerability_finding": {"vulnerability", "cve", "cwe", "patch", "version", "software", "package"},
        "account_change": {"account", "user", "group", "permission", "role", "privilege"},
        "api_activity": {"api", "endpoint", "request", "response", "service", "cloud", "aws", "azure"},
    }

    scored = []
    for cls in classes:
        name = cls["name"]
        keywords = keyword_class_map.get(name)
        if not keywords:
            continue
        match_count = sum(1 for k in keywords for f in field_lower if k in f)
        if match_count > 0:
            confidence = min(match_count / max(len(keywords) / 2, 1), 0.5)
            scored.append(ClassSuggestion(
                name=name,
                caption=cls["caption"],
                confidence=round(confidence, 3),
                description=cls["description"],
                uid=cls.get("uid", 0),
                category_uid=cls.get("category_uid", 0),
                category_name=cls.get("category_name", ""),
            ))

    if not scored:
        for cls in classes:
            if cls["name"] == "network_activity":
                scored.append(ClassSuggestion(
                    name="network_activity",
                    caption=cls["caption"],
                    confidence=0.1,
                    description=cls["description"],
                    uid=cls.get("uid", 0),
                    category_uid=cls.get("category_uid", 0),
                    category_name=cls.get("category_name", ""),
                ))
                break

    return scored
