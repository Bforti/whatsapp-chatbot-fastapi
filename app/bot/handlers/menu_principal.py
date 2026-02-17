# bot/handlers/menu_principal.py
from app.core.states import UserState
from app.services import conversations
from app.models.conversation import Conversation
from sqlalchemy.exc import SQLAlchemyError

def handle(db, user, conversation, message):
    # Limpiar mensaje
    opcion = (message or "").strip()

    try:
        # Opción 1: Contratar => crear/usar conversación y cambiar estado (atómico + idempotente)
        if opcion == "1" or "contratar" in opcion.lower():
            # Idempotencia: si ya estamos en SELECCIONANDO_PLAN y existe conversación activa, no hacemos escrituras
            active_conv = db.query(Conversation).filter(
                Conversation.user_id == user.id,
                Conversation.is_active == True
            ).one_or_none()

            if getattr(user, "state", None) == UserState.SELECCIONANDO_PLAN and active_conv:
                return (
                    "📦 Has elegido contratar. ¿Qué plan te interesa?\n"
                    "- Internet 100Mb\n- TV Básica\n- Paquete Internet+TV"
                )

            # Atomicidad: desactivar anteriores y crear nueva conversación en una transacción
            with db.begin():
                db.query(Conversation).filter(
                    Conversation.user_id == user.id,
                    Conversation.is_active == True
                ).update({"is_active": False}, synchronize_session=False)

                nueva_conv = Conversation(
                    user_id=user.id,
                    context_json={},
                    is_active=True
                )
                db.add(nueva_conv)

                user.state = UserState.SELECCIONANDO_PLAN
                db.add(user)

                # flush para que la nueva conversación tenga id si se necesita más adelante
                db.flush()
                try:
                    db.refresh(nueva_conv)
                except Exception:
                    pass

            return (
                "📦 Has elegido contratar. ¿Qué plan te interesa?\n"
                "- Internet 100Mb\n- TV Básica\n- Paquete Internet+TV"
            )

        # Opción 2: Consultar estado (idempotente: sólo escribir si hay cambio)
        elif opcion == "2" or "consultar" in opcion.lower():
            if getattr(user, "state", None) == UserState.CONSULTANDO_ESTADO:
                return "🔍 Por favor, ingresa el número de tu orden:"

            try:
                with db.begin():
                    user.state = UserState.CONSULTANDO_ESTADO
                    db.add(user)
                return "🔍 Por favor, ingresa el número de tu orden:"
            except SQLAlchemyError:
                try:
                    db.rollback()
                except Exception:
                    pass
                return "⚠️ Ocurrió un error. Intenta nuevamente."

        # Opción 3: Soporte (idempotente)
        elif opcion == "3" or "soporte" in opcion.lower():
            if getattr(user, "state", None) == UserState.SOPORTE:
                return "👨‍💻 Te comunicamos con soporte. Por favor, describe tu problema."

            try:
                with db.begin():
                    user.state = UserState.SOPORTE
                    db.add(user)
                return "👨‍💻 Te comunicamos con soporte. Por favor, describe tu problema."
            except SQLAlchemyError:
                try:
                    db.rollback()
                except Exception:
                    pass
                return "⚠️ Ocurrió un error. Intenta nuevamente."

        # Opción no válida, repetir menú (lectura, no escrituras)
        else:
            return (
                "❌ Opción no válida. Por favor elige:\n"
                "1️⃣ Contratar un plan\n"
                "2️⃣ Consultar estado de pedido\n"
                "3️⃣ Hablar con soporte"
            )

    except SQLAlchemyError:
        try:
            db.rollback()
        except Exception:
            pass
        return "⚠️ Ocurrió un error procesando tu solicitud. Intenta nuevamente."
