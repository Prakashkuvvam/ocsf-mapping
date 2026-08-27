import json
import os
import time
import httpx
from typing import Any, Optional

from app.config import CACHE_DIR, OCSF_BASE_URL, SCHEMA_VERSIONS_URL, CACHE_TTL_HOURS


class OCSFSchemaService:
    def __init__(self):
        os.makedirs(CACHE_DIR, exist_ok=True)
        self._versions: list[str] = []
        self._dict_cache: dict[str, dict] = {}
        self._classes_cache: dict[str, dict] = {}
        self._objects_cache: dict[str, dict] = {}

    @staticmethod
    def _normalize_attributes(attrs: Any) -> dict:
        if isinstance(attrs, dict):
            return attrs
        if isinstance(attrs, list):
            result = {}
            for item in attrs:
                if isinstance(item, dict):
                    name = item.get("name") or item.get("_name", "")
                    if isinstance(name, str) and name:
                        result[name] = item
                    else:
                        for key, val in item.items():
                            if isinstance(val, dict) and key != "_source":
                                if "type" in val or "requirement" in val:
                                    result[key] = val
            return result
        return {}

    def _cache_path(self, version: str, resource: str) -> str:
        safe_v = version.replace(".", "_").replace("-", "_")
        return os.path.join(CACHE_DIR, f"{resource}_{safe_v}.json")

    def _is_cache_valid(self, path: str) -> bool:
        if not os.path.exists(path):
            return False
        age = time.time() - os.path.getmtime(path)
        return age < CACHE_TTL_HOURS * 3600

    def _fetch_json(self, url: str) -> dict | list:
        resp = httpx.get(url, timeout=30)
        resp.raise_for_status()
        return resp.json()

    def _load_or_fetch(self, version: str, resource: str, url: str) -> dict | list:
        path = self._cache_path(version, resource)
        if self._is_cache_valid(path):
            with open(path) as f:
                return json.load(f)
        data = self._fetch_json(url)
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(path, "w") as f:
            json.dump(data, f, indent=2)
        return data

    def fetch_versions(self) -> list[str]:
        if self._versions:
            return self._versions
        try:
            data = self._fetch_json(SCHEMA_VERSIONS_URL)
            if isinstance(data, dict):
                versions_list = data.get("versions", [])
                if isinstance(versions_list, list):
                    self._versions = sorted(
                        [v["version"] for v in versions_list if isinstance(v, dict) and "version" in v],
                        reverse=True
                    )
                else:
                    self._versions = sorted(data.keys(), reverse=True)
            elif isinstance(data, list):
                self._versions = sorted(data, reverse=True)
            cache_file = os.path.join(CACHE_DIR, "versions.json")
            with open(cache_file, "w") as f:
                json.dump(self._versions, f)
        except Exception:
            cache_file = os.path.join(CACHE_DIR, "versions.json")
            if os.path.exists(cache_file):
                with open(cache_file) as f:
                    self._versions = json.load(f)
            else:
                self._versions = ["1.8.0", "1.7.0", "1.6.0"]
        return self._versions

    def get_dictionary(self, version: str) -> dict:
        if version in self._dict_cache:
            return self._dict_cache[version]
        url = f"{OCSF_BASE_URL}/api/{version}/dictionary"
        data = self._load_or_fetch(version, "dictionary", url)
        if isinstance(data, dict):
            attrs = data.get("attributes", data)
            self._dict_cache[version] = self._normalize_attributes(attrs)
        else:
            self._dict_cache[version] = {}
        return self._dict_cache[version]

    def get_classes_raw(self, version: str) -> dict:
        if version in self._classes_cache:
            return self._classes_cache[version]
        url = f"{OCSF_BASE_URL}/api/{version}/classes?objects=1"
        data = self._load_or_fetch(version, "classes", url)
        if isinstance(data, list):
            result = {}
            for cls in data:
                if isinstance(cls, dict) and "name" in cls:
                    result[cls["name"]] = cls
            self._classes_cache[version] = result
        else:
            self._classes_cache[version] = data if isinstance(data, dict) else {}
        return self._classes_cache[version]

    def get_class(self, version: str, class_name: str) -> Optional[dict]:
        classes = self.get_classes_raw(version)
        cls = classes.get(class_name)
        if cls and cls.get("attributes"):
            cls["attributes"] = self._normalize_attributes(cls["attributes"])
            return cls
        try:
            url = f"{OCSF_BASE_URL}/api/{version}/classes/{class_name}?objects=1"
            safe_v = version.replace(".", "_").replace("-", "_")
            safe_c = class_name.replace(".", "_").replace("-", "_")
            cache_file = os.path.join(CACHE_DIR, f"class_{safe_v}_{safe_c}.json")
            if self._is_cache_valid(cache_file):
                with open(cache_file) as f:
                    data = json.load(f)
            else:
                data = self._fetch_json(url)
                with open(cache_file, "w") as f:
                    json.dump(data, f, indent=2)
            if isinstance(data, dict):
                if data.get("attributes"):
                    data["attributes"] = self._normalize_attributes(data["attributes"])
                self._classes_cache[version][class_name] = data
                return data
        except Exception:
            pass
        if cls:
            cls["attributes"] = self._normalize_attributes(cls.get("attributes", {}))
        return cls if cls else None

    def get_objects_raw(self, version: str) -> dict:
        if version in self._objects_cache:
            return self._objects_cache[version]
        url = f"{OCSF_BASE_URL}/api/{version}/objects?objects=1"
        data = self._load_or_fetch(version, "objects", url)
        if isinstance(data, list):
            result = {}
            for obj in data:
                if isinstance(obj, dict) and "name" in obj:
                    result[obj["name"]] = obj
            self._objects_cache[version] = result
        else:
            self._objects_cache[version] = data if isinstance(data, dict) else {}
        return self._objects_cache[version]

    def get_object(self, version: str, object_name: str) -> Optional[dict]:
        objects = self.get_objects_raw(version)
        obj = objects.get(object_name)
        if obj and obj.get("attributes"):
            obj["attributes"] = self._normalize_attributes(obj["attributes"])
            return obj
        try:
            url = f"{OCSF_BASE_URL}/api/{version}/objects/{object_name}?objects=1"
            safe_v = version.replace(".", "_").replace("-", "_")
            safe_o = object_name.replace(".", "_").replace("-", "_")
            cache_file = os.path.join(CACHE_DIR, f"object_{safe_v}_{safe_o}.json")
            if self._is_cache_valid(cache_file):
                with open(cache_file) as f:
                    data = json.load(f)
            else:
                data = self._fetch_json(url)
                with open(cache_file, "w") as f:
                    json.dump(data, f, indent=2)
            if isinstance(data, dict):
                if data.get("attributes"):
                    data["attributes"] = self._normalize_attributes(data["attributes"])
                self._objects_cache[version][object_name] = data
                return data
        except Exception:
            pass
        if obj:
            obj["attributes"] = self._normalize_attributes(obj.get("attributes", {}))
        return obj if obj else None

    def resolve_class_attributes(self, version: str, class_name: str, profiles: list[str] = None) -> dict:
        cls = self.get_class(version, class_name)
        if not cls:
            return {}
        raw_attrs = self._normalize_attributes(cls.get("attributes", {}))
        extends = cls.get("extends")
        if extends and extends != "None":
            parent_attrs = self.resolve_class_attributes(version, extends, profiles)
        else:
            parent_attrs = {}

        merged = dict(parent_attrs)
        for name, attr in raw_attrs.items():
            if isinstance(attr, dict):
                merged[name] = attr

        if profiles:
            profile_attrs = self._get_profile_attributes(version, profiles)
            for name, attr in profile_attrs.items():
                if name not in merged:
                    merged[name] = attr

        return merged

    def _get_profile_attributes(self, version: str, profiles: list[str]) -> dict:
        result = {}
        for profile_name in profiles:
            try:
                url = f"{OCSF_BASE_URL}/api/{version}/profiles/{profile_name}"
                data = self._fetch_json(url)
                if isinstance(data, dict):
                    attrs = self._normalize_attributes(data.get("attributes", {}))
                    for name, attr in attrs.items():
                        if name not in result:
                            result[name] = attr
            except Exception:
                pass
        return result

    def resolve_object_attributes(self, version: str, object_name: str) -> dict:
        obj = self.get_object(version, object_name)
        if not obj:
            return {}
        raw_attrs = self._normalize_attributes(obj.get("attributes", {}))
        extends = obj.get("extends")
        if extends and extends != "object" and extends != "_entity":
            parent_attrs = self.resolve_object_attributes(version, extends)
        else:
            parent_attrs = {}

        merged = dict(parent_attrs)
        for name, attr in raw_attrs.items():
            if isinstance(attr, dict):
                merged[name] = attr
        return merged

    def get_attribute_enum(self, version: str, attr_name: str) -> Optional[dict[str, str]]:
        dictionary = self.get_dictionary(version)
        attr = dictionary.get(attr_name, {})
        return attr.get("enum")

    def get_attribute_definition(self, version: str, attr_name: str) -> dict:
        dictionary = self.get_dictionary(version)
        return dictionary.get(attr_name, {})

    def get_classes_list(self, version: str) -> list[dict]:
        classes = self.get_classes_raw(version)
        result = []
        for name, cls in classes.items():
            result.append({
                "name": name,
                "caption": cls.get("caption", name),
                "description": cls.get("description", ""),
                "uid": cls.get("uid"),
                "category_uid": cls.get("category_uid"),
                "category_name": cls.get("category_name", ""),
                "extends": cls.get("extends"),
                "profiles": cls.get("profiles", []),
            })
        return sorted(result, key=lambda x: x.get("uid", 0))

    def get_all_attribute_names(self, version: str) -> list[str]:
        dictionary = self.get_dictionary(version)
        return list(dictionary.keys())

    def get_all_object_names(self, version: str) -> list[str]:
        objects = self.get_objects_raw(version)
        return list(objects.keys())


_schema_service: Optional[OCSFSchemaService] = None


def get_schema_service() -> OCSFSchemaService:
    global _schema_service
    if _schema_service is None:
        _schema_service = OCSFSchemaService()
    return _schema_service
