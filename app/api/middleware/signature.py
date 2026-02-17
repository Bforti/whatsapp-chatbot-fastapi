import hmac
import hashlib
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from app.core.config import get_settings

settings = get_settings()

class SignatureMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.url.path == "/webhook":
            signature = request.headers.get("X-Hub-Signature-256", "")
            body = await request.body()
            
            if not self.verify_signature(body, signature):
                raise HTTPException(status_code=403, detail="Invalid signature")
        
        return await call_next(request)
    
    def verify_signature(self, body: bytes, signature: str) -> bool:
        if not settings.WHATSAPP_APP_SECRET:
            return True  # Si no hay secret en desarrollo, permitir
        
        expected = hmac.new(
            settings.WHATSAPP_APP_SECRET.encode(),
            body,
            hashlib.sha256
        ).hexdigest()
        
        return hmac.compare_digest(f"sha256={expected}", signature)
