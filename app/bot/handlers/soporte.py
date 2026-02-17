# bot/handlers/soporte.py
from app.core.states import UserState
from sqlalchemy.exc import SQLAlchemyError

def handle(db, user, conversation, message):
    """
    Maneja el estado SOPORTE.
    Muestra información de contacto y regresa al menú principal.
    Ahora con atomicidad e idempotencia:
     - Sólo escribe si hay cambio de estado.
     - Usa una transacción (with db.begin()).
     - Degradación segura: siempre devuelve el mensaje de contacto.
    """
    contacto = (
        "👨‍💻 *Atención al Cliente*\n\n"
        "📞 Teléfono: +58 123-4567890\n"
        "📧 Email: soporte@empresa.com\n"
        "🕒 Horario: Lunes a Viernes 8am a 6pm\n\n"
        "Si necesitas ayuda inmediata, llámanos o escribe a nuestro correo.\n"
        "Puedes volver al menú principal escribiendo *menú* o continuar con otra opción."
    )

    # Idempotencia: si ya está en MENU_PRINCIPAL no hacemos escrituras
    if getattr(user, "state", None) == UserState.MENU_PRINCIPAL:
        return contacto

    try:
        with db.begin():
            user.state = UserState.MENU_PRINCIPAL
            db.add(user)
        return contacto
    except SQLAlchemyError:
        try:
            db.rollback()
        except Exception:
            pass
        # Degradación segura: devolver contacto aun si hay fallo en BD
        return contacto
