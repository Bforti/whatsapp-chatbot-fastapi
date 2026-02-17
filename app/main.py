from fastapi import FastAPI
from app.api.routes import webhook, health
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
)

logging.getLogger("uvicorn").setLevel(logging.INFO)
logging.getLogger("uvicorn.access").setLevel(logging.INFO)
logging.getLogger("uvicorn.error").setLevel(logging.INFO)

logger = logging.getLogger("app.main")
logger.info("Starting application")

app = FastAPI(title="WhatsApp Chatbot")

app.include_router(health.router)
app.include_router(webhook.router)
