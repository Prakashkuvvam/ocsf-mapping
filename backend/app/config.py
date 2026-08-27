import os

CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "cache")
OCSF_BASE_URL = "https://schema.ocsf.io"
SCHEMA_VERSIONS_URL = f"{OCSF_BASE_URL}/api/versions"
CACHE_TTL_HOURS = 24
