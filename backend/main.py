import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import APP_TITLE, APP_VERSION, APP_DESCRIPTION, CORS_ORIGINS
from models.database import init_db
from routes.chat import router as chat_router
from routes.properties import router as properties_router
from routes.clients import router as clients_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing database and seeding data...")
    init_db()
    logger.info("Database ready.")
    yield


app = FastAPI(
    title=APP_TITLE,
    version=APP_VERSION,
    description=APP_DESCRIPTION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)
app.include_router(properties_router)
app.include_router(clients_router)


@app.get("/")
async def root():
    return {
        "app": APP_TITLE,
        "version": APP_VERSION,
        "docs": "/docs",
        "endpoints": {
            "chat": "/api/chat",
            "conversations": "/api/conversations",
            "properties": "/api/properties",
            "clients": "/api/clients",
        },
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}
