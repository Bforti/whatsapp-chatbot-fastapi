from fastapi import FastAPI
from app.api.routes import webhook, health

app = FastAPI(title="WhatsApp Chatbot")

app.include_router(health.router)
app.include_router(webhook.router)
