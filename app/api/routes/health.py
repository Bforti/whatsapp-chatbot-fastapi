from fastapi import APIRouter, Depends
from sqlalchemy import text
from app.db.session import get_db
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

@router.get("/health")
async def health(db=Depends(get_db)):
    health_status = {
        "status": "healthy",
        "database": "connected",
        "version": "1.0.0"
    }
    
    try:
        # Verificar conexión a DB
        db.execute(text("SELECT 1"))
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        health_status["status"] = "unhealthy"
        health_status["database"] = "disconnected"
        # HTTP 200 pero con status unhealthy (para orquestadores)
    
    return health_status

@router.get("/health/ready")
async def readiness(db=Depends(get_db)):
    """Readiness probe para Kubernetes"""
    db.execute(text("SELECT 1"))
    return {"status": "ready"}

@router.get("/health/live")
async def liveness():
    """Liveness probe para Kubernetes"""
    return {"status": "alive"}
