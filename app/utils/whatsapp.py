import hmac
import hashlib
from fastapi import Request

from app.core.config import settings

APP_SECRET = settings.WHATSAPP_APP_SECRET

def verify_signature(request: Request, body: bytes) -> bool:
    signature = request.headers.get("X-Hub-Signature-256")
    if not signature:
        return False
    expected = "sha256=" + hmac.new(APP_SECRET.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)
