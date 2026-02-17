# api/routes/webhook.py
from fastapi import APIRouter, Request, BackgroundTasks, HTTPException, Response
from app.db.session import get_db
from app.services.users import get_or_create_user_by_phone
from app.services.messages import register_message_if_new
from app.bot.router import route_message
from app.utils.whatsapp import verify_signature
import logging
import json
import os

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/webhook")
async def webhook_verify(request: Request):
    params = request.query_params
    mode = params.get("hub.mode")
    challenge = params.get("hub.challenge")
    token = params.get("hub.verify_token")

    # Token esperado desde env (ajusta según tu config/module)
    expected = os.getenv("WHATSAPP_VERIFY_TOKEN", "test")

    if mode == "subscribe" and token == expected and challenge:
        logger.info("Webhook verification succeeded (mode=%s)", mode)
        return Response(content=challenge, media_type="text/plain")
    logger.warning("Webhook verification failed (mode=%s token=%s)", mode, token)
    raise HTTPException(status_code=403, detail="Verification failed")

@router.post("/webhook")
async def webhook(request: Request, background_tasks: BackgroundTasks):
    # leer body como bytes para verificación y para pasar al background task
    body = await request.body()
    headers = dict(request.headers)
    logger.info("Webhook received: %s", body.decode("utf-8", errors="replace"))
    if not body or len(body) == 0:
        logger.error("Empty webhook payload received")
        raise HTTPException(status_code=400, detail="Empty payload")
    # LOG: registrar payload recibido (decodificar de forma segura)
    logger.info("Webhook received: %s", body.decode("utf-8", errors="replace"))

    # Verificar firma antes de ACK (verify_signature debe existir e implementarse)
    try:
        if not verify_signature(request, body):
            logger.warning("Invalid signature on webhook")
            raise HTTPException(status_code=403, detail="Invalid signature")
    except HTTPException:
        raise
    except Exception:
        logger.exception("Signature verification error")
        raise HTTPException(status_code=403, detail="Invalid signature")

    # ACK rápido: procesar en background usando su propia sesión DB
    background_tasks.add_task(_process_webhook, body, headers)
    return {"status": "ok"}


def _process_webhook(body: bytes, headers: dict):
    """Procesamiento en background; abre su propia sesión DB vía get_db() generator.
    Parsing real de WhatsApp: entry -> changes -> value -> messages -> msg
    Cada mensaje se procesa en su propia transacción para garantizar atomicidad por mensaje.
    """
    try:
        # Log del body crudo para debug
        body_str = body.decode('utf-8', errors='replace')
        logger.info(f"RAW BODY: {body_str}")
        logger.info(f"HEADERS: {headers}")
        
        if not body or len(body) == 0:
            logger.error("Empty body received")
            return
            
        data = json.loads(body_str)
        logger.info(f"PARSED JSON: {json.dumps(data, indent=2)[:500]}")
        
    except json.JSONDecodeError as e:
        logger.error(f"JSON decode error: {e}")
        logger.error(f"Problematic body (first 500 chars): {body_str[:500]}")
        return
    except Exception as e:
        logger.exception(f"Unexpected error parsing webhook: {e}")
        return

    try:
        data = json.loads(body)
    except Exception:
        logger.exception("Invalid webhook payload")
        return

    try:
        if not body or len(body) == 0:
            logger.error("Empty body in background task")
            return
            
        data = json.loads(body.decode('utf-8'))
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON payload: {e}")
        logger.debug(f"Raw body: {body[:200]}")  # Log primeros 200 chars
        return
    except Exception as e:
        logger.exception(f"Unexpected error parsing webhook: {e}")
        return
    
    gen = None
    db = None
    try:
        # obtener nueva sesión DB desde el generator get_db
        gen = get_db()
        db = next(gen)  # obtiene la sesión (y permite gen.close() para cerrar)
    except Exception:
        logger.exception("Unable to create DB session for background task")
        try:
            if gen is not None:
                gen.close()
        except Exception:
            pass
        return

    try:
        entries = data.get("entry", []) or []
        for entry in entries:
            changes = entry.get("changes", []) or []
            for change in changes:
                value = change.get("value", {}) or {}
                messages = value.get("messages") or value.get("msgs") or []
                if isinstance(messages, dict):
                    messages = [messages]

                for msg_item in messages:
                    msg = msg_item.get("msg") if isinstance(msg_item, dict) and "msg" in msg_item else (msg_item or {})

                    message_id = msg.get("id") or msg.get("msg_id") or msg.get("mid")
                    phone = msg.get("from") or value.get("sender") or value.get("from")

                    # extraer texto robustamente
                    text = None
                    if "text" in msg:
                        t = msg.get("text")
                        text = t.get("body") if isinstance(t, dict) else t
                    if not text:
                        text = msg.get("body") or msg.get("msg_body") or ""

                    if not phone:
                        logger.warning("Skipping message without phone: %s", msg)
                        continue
                    if not message_id:
                        logger.warning("Skipping message without id (can't ensure idempotency): %s", msg)
                        continue

                    logger.info("Processing message %s from %s", message_id, phone)

                    # Procesar cada mensaje en su propia transacción (atomicidad por mensaje)
                    try:
                        with db.begin():
                            user = get_or_create_user_by_phone(db, phone)
                            logger.info("Loaded/created user %s for phone %s", getattr(user, "id", None), phone)

                            is_new = register_message_if_new(db, message_id, user.id)
                            if not is_new:
                                logger.info("Duplicate message ignored: %s", message_id)
                                # no hay cambios que guardar; salir de la transacción y continuar
                                continue

                            # route_message debe usar la misma sesión 'db' y NO hacer commit()
                            route_message(db, user, text)
                            logger.info("Routed message %s for user %s", message_id, getattr(user, "id", None))
                            # al salir del with db.begin() se hace commit automático si no hubo excepciones
                    except Exception:
                        logger.exception("Error processing message %s for phone %s", message_id, phone)
                        # continuar con siguientes mensajes

    except Exception:
        logger.exception("Unhandled error processing webhook")
    finally:
        # cerrar la sesión DB correctamente (cierrar el generator para ejecutar finally del get_db)
        try:
            if gen is not None:
                gen.close()
        except Exception:
            try:
                if db is not None:
                    db.close()
            except Exception:
                pass
