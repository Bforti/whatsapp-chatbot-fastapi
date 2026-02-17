# bot/handlers/inicio.py
from app.core.states import UserState
from sqlalchemy.exc import SQLAlchemyError

def handle(db, user, conversation, message):
    """Usuario en estado INICIO: cualquier mensaje va a MENU_PRINCIPAL (idempotente y atómico)."""
    menu_text = (
        "👋 ¡Hola! Bienvenido al bot de [Empresa].\n\n"
        "¿Qué deseas hacer?\n"
        "1️⃣ Contratar un plan\n"
        "2️⃣ Consultar estado de pedido\n"
        "3️⃣ Hablar con soporte\n\n"
        "Responde con el número de la opción."
    )

    # Idempotencia: si ya está en MENU_PRINCIPAL no hacemos escrituras
    if getattr(user, "state", None) == UserState.MENU_PRINCIPAL:
        return menu_text

    try:
        # Atomicidad: cambiar estado dentro de una transacción
        with db.begin():
            user.state = UserState.MENU_PRINCIPAL
            db.add(user)
        return menu_text
    except SQLAlchemyError:
        try:
            db.rollback()
        except Exception:
            pass
        # Degradación segura: devolver menú aun si hubo problema de BD
        return
