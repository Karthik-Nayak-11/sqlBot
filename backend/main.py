"""
SQL Bot - FastAPI Application Entry Point
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from data_store import data_store
from ingest import ingest_all
from routes import router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: ingest data and load into memory."""
    logger.info("Starting SQL Bot backend...")

    # Check if data already ingested
    import os
    manifest_path = os.path.join(settings.data_dir, "_manifest.json")
    if not os.path.exists(manifest_path):
        logger.info("No data found. Running ingestion...")
        ingest_all()
    else:
        logger.info("Data manifest found, skipping ingestion.")

    # Load data into memory
    data_store.load()
    logger.info(f"Data store ready: {len(data_store.table_names)} tables loaded")

    yield

    logger.info("Shutting down SQL Bot backend.")


app = FastAPI(
    title="SQL Bot API",
    description="Natural language SQL chatbot for SAP P2P data",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=settings.host, port=settings.port, reload=True)
