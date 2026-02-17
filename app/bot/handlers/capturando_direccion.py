# bot/handlers/capturando_direccion.py
from app.core.states import UserState
from app.models.conversation import Conversation
from sqlalchemy.exc import SQLAlchemyError

def handle(db, user, conversation, message):
    """
    Maneja el estado CAPTURANDO_DIRECCION.
    Ahora con atomicidad e idempotencia:
     - Usa una transacción (with db.begin()).
     - Bloquea la conversación con with_for_update para evitar race conditions.
     - Es idempotente: si la misma dirección ya está guardada, no la sobreescribe.
    """
    direccion = (message or "").strip()
    if not direccion:
        return "❌ La dirección no puede estar vacía. Por favor, ingresa tu dirección nuevamente."

    try:
        with db.begin():
            # Intentar recargar y bloquear la conversación activa del usuario
            conv = None
            if conversation and getattr(conversation, "id", None):
                conv = db.query(Conversation).with_for_update().filter(
                    Conversation.id == conversation.id,
                    Conversation.is_active == True
                ).one_or_none()
            else:
                conv = db.query(Conversation).with_for_update().filter(
                    Conversation.user_id == user.id,
                    Conversation.is_active == True
                ).one_or_none()

            if not conv:
                # No hay conversación activa: volver al menú y salimos (la tx confirmará el cambio de estado)
                user.state = UserState.MENU_PRINCIPAL
                db.add(user)
                return "⚠️ Hubo un error con tu sesión. Volvamos al menú principal."

            # Obtener contexto y dirección previa (si existe)
            context = conv.context_json or {}
            prev_direccion = context.get("direccion")

            # Idempotencia: si la dirección es la misma, no reescribimos; solo avanzamos de estado
            if prev_direccion and prev_direccion.strip() == direccion:
                user.state = UserState.CAPTURANDO_DATOS_PERSONALES
                db.add(user)
                return (
                    "✅ Dirección ya registrada. Ahora necesito tus datos personales.\n"
                    "Por favor, ingresa en este orden:\n"
                    "- Nombre y apellido\n"
                    "- Cédula de identidad\n"
                    "- Número de factura (si tienes una previa)\n\n"
                    "Ejemplo:\n"
                    "Juan Pérez\n12345678\nFAC-001"
                )

            # Validación adicional mínima (longitud)
            if len(direccion) < 5:
                return "❌ La dirección es demasiado corta. Por favor proporciona más detalles."

            # Guardar la nueva dirección en el contexto y avanzar estado
            context["direccion"] = direccion
            conv.context_json = context
            user.state = UserState.CAPTURANDO_DATOS_PERSONALES

            db.add(conv)
            db.add(user)

            # Al salir del with db.begin() la transacción se confirma
            return (
                "✅ Dirección guardada. Ahora necesito tus datos personales.\n"
                "Por favor, ingresa en este orden:\n"
                "- Nombre y apellido\n"
                "- Cédula de identidad\n"
                "- Número de factura (si tienes una previa)\n\n"
                "Ejemplo:\n"
                "Juan Pérez\n12345678\nFAC-001"
            )

    except SQLAlchemyError:
        try:
            db.rollback()
        except Exception:
            pass
        return "⚠️ Ocurrió un error guardando la dirección. Por favor, intenta nuevamente más tarde."
