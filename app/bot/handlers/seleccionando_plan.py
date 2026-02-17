from app.core.states import UserState
from app.models.conversation import Conversation
from sqlalchemy.exc import SQLAlchemyError

def handle(db, user, conversation, message):
    # Lista de planes válidos
    planes_validos = ["internet 100mb", "tv básica", "paquete internet+tv"]
    msg_lower = (message or "").strip().lower()

    # Buscar coincidencia
    plan_elegido = None
    for plan in planes_validos:
        if plan in msg_lower or msg_lower == plan:
            plan_elegido = plan
            break

    if not plan_elegido:
        return "❌ Plan no reconocido. Las opciones son:\n- Internet 100Mb\n- TV Básica\n- Paquete Internet+TV"

    try:
        # Atomicidad + idempotencia: operar dentro de una transacción y bloquear la conversación
        with db.begin():
            # Re-cargar y bloquear la conversación activa del usuario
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
                # No hay conversación activa: degradación segura y cambio de estado
                user.state = UserState.MENU_PRINCIPAL
                db.add(user)
                return "⚠️ Error en la conversación. Vuelve a intentar desde el menú."

            # Contexto actual
            context = conv.context_json or {}
            existing_plan = (context.get("plan") or "").strip().lower()

            # Idempotencia: si el plan ya está guardado y el estado ya es CAPTURANDO_DIRECCION, no escribir
            if existing_plan == plan_elegido and getattr(user, "state", None) == UserState.CAPTURANDO_DIRECCION:
                return f"📦 Has elegido {plan_elegido}. Ahora, por favor ingresa tu dirección (sector, calle, número):"

            # Persistir cambios: establecer plan y avanzar estado del usuario
            context["plan"] = plan_elegido
            conv.context_json = context
            user.state = UserState.CAPTURANDO_DIRECCION

            db.add(conv)
            db.add(user)
            # al salir del with db.begin() la transacción se confirma

        return f"✅ Has elegido {plan_elegido}. Ahora, por favor ingresa tu dirección (sector, calle, número):"

    except SQLAlchemyError:
        try:
            db.rollback()
        except Exception:
            pass
        return "⚠️ Ocurrió un error guardando tu selección. Intenta nuevamente."
