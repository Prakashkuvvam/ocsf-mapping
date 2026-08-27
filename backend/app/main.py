import logging
import threading

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import schema, analyze, mapping
from app.services.ocsf_schema import OCSFSchemaService

logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(message)s")
logger = logging.getLogger("ocsf-mapper")
schema_service = OCSFSchemaService()

app = FastAPI(
    title="OCSF Mapper",
    description="Automated OCSF schema mapping tool",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(schema.router, prefix="/api", tags=["schema"])
app.include_router(analyze.router, prefix="/api", tags=["analyze"])
app.include_router(mapping.router, prefix="/api", tags=["mapping"])


@app.on_event("startup")
async def prewarm_cache():
    threading.Thread(target=_prefetch_classes, daemon=True).start()


def _prefetch_classes():
    try:
        versions = schema_service.fetch_versions()
        version = versions[0] if versions else "1.8.0"
        classes = schema_service.get_classes_list(version)
        logger.info(f"Pre-fetching {len(classes)} class details for version %s...", version)
        for i, cls in enumerate(classes):
            schema_service.get_class(version, cls["name"])
            if (i + 1) % 20 == 0:
                logger.info(f"Pre-fetched {i+1}/{len(classes)} classes")
        logger.info("Class cache pre-warmed successfully")
    except Exception as e:
        logger.warning("Class cache pre-warm failed (will lazy-load): %s", e)


@app.get("/api/health")
async def health():
    return {"status": "ok"}
