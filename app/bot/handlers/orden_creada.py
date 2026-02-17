# bot/handlers/orden_creada.py
from app.core.states import UserState
from sqlalchemy.exc import SQLAlchemyError

def handle(db, user, conversation, message):
    """
    Idempotente y atómico:
    - Si ya está en MENU_PRINCIPAL no escribe nada.
    - Si hay cambio, lo hace dentro de una transacción (with db.begin()).
    - Degradación segura: devuelve el texto del menú aunque falle la BD.
    """
    menu_text = "🔙 Volviendo al menú principal. Elige una opción:"

    # Idempotencia: no escribir si ya está en el estado objetivo
    if getattr(user, "state", None) == UserState.MENU_PRINCIPAL:
        return menu_text

    try:
        with db.begin():
            user.state = UserState.MENU_PRINCIPAL
            db.add(user)
        return menu_text
    except SQLAlchemyError:
        try:
            db.rollback()
        except Exception:
            pass
        # Degradación segura: devolver menú aún si hubo problema con la BD
        return
