# bot/handlers/confirmando_orden.py
from app.core.states import UserState
from app.services.orders import _persistir_orden, generar_numero_orden, OrderAlreadyExistsError
from app.models.order import Order
from sqlalchemy.exc import SQLAlchemyError

def handle(db, user, conversation, message):
    """
    Maneja el estado CONFIRMANDO_ORDEN con atomicidad e idempotencia.
    - Bloquea la conversación para evitar race conditions.
    - Comprueba si ya hay una orden registrada en el contexto (idempotencia).
    - Crea la orden y actualiza conversación/usuario en una sola transacción.
    """
    if not message:
        return "❌ Responde *Sí* para confirmar o *No* para cancelar."

    respuesta = message.strip().lower()

    # Confirmar
    if respuesta in ("sí", "si", "ok", "confirmar", "aceptar", "yes", "y"):
        try:
            with db.begin():
                # Re-cargar y bloquear conversación activa
                conv = None
                if conversation and getattr(conversation, "id", None):
                    conv = db.query(type(conversation)).with_for_update().filter(
                        type(conversation).id == conversation.id,
                        type(conversation).is_active == True
                    ).one_or_none()
                else:
                    # buscar por usuario si no se pasó la conversación
                    ConvModel = type(conversation) if conversation else None
                    if ConvModel:
                        conv = db.query(ConvModel).with_for_update().filter(
                            ConvModel.user_id == user.id,
                            ConvModel.is_active == True
                        ).one_or_none()

                if not conv:
                    user.state = UserState.MENU_PRINCIPAL
                    db.add(user)
                    return "No hay una conversación activa. Volvamos al menú principal."

                context = conv.context_json or {}

                # Idempotencia: si ya hay orden registrada en el contexto, devolvemos esa info
                existing_order_number = context.get("order_number") or context.get("orden_number") or None
                if context.get("orden_creada") or existing_order_number:
                    order_num = existing_order_number or context.get("order_number")
                    user.state = UserState.MENU_PRINCIPAL
                    db.add(user)
                    # marcar conversación inactiva si no lo está
                    conv.is_active = False
                    db.add(conv)
                    return (
                        f"⚠️ Ya tienes una orden activa: #{order_num}.\n\n"
                        "No se creó una nueva orden. Puedes escribir *consultar* para ver el estado."
                    )

                # Construir y persistir la orden dentro de la misma tx (idempotente)
                orden = Order(
                    user_id=user.id,
                    order_number=generar_numero_orden(),
                    plan=context.get("plan"),
                    address=context.get("direccion"),
                    status="CONFIRMADA",
                    is_active=True,
                )
                saved = _persistir_orden(db, orden, idempotent=True, commit=False)

                # Si _persistir_orden devolvió una orden distinta, significa que ya existía
                if saved and saved.order_number != orden.order_number:
                    # Actualizar contexto con la orden existente y responder idempotente
                    context["orden_creada"] = True
                    context["order_number"] = saved.order_number
                    conv.context_json = context
                    conv.is_active = False
                    user.state = UserState.MENU_PRINCIPAL
                    db.add(conv)
                    db.add(user)
                    return (
                        f"⚠️ Ya tienes una orden activa: #{saved.order_number}.\n\n"
                        "No se creó una nueva orden. Puedes escribir *consultar* para ver el estado."
                    )

                # Orden creada por primera vez: actualizar conversación y usuario
                context["orden_creada"] = True
                context["order_number"] = saved.order_number
                conv.context_json = context
                conv.is_active = False
                user.state = UserState.ORDEN_CREADA
                db.add(conv)
                db.add(user)

                return (
                    f"✅ ¡Orden #{saved.order_number} creada con éxito!\n\n"
                    "Tu pedido ha sido registrado. Pronto recibirás más información.\n"
                    "Puedes escribir *menú* para volver al inicio o *consultar* para ver el estado de tu orden."
                )

        except OrderAlreadyExistsError:
            # En teoría ya manejado arriba, pero por seguridad:
            db.rollback()
            user.state = UserState.MENU_PRINCIPAL
            db.add(user)
            return (
                "⚠️ Ya tienes una orden activa en nuestro sistema.\n\n"
                "No puedes crear una nueva orden hasta que completes o canceles la actual."
            )
        except SQLAlchemyError:
            try:
                db.rollback()
            except Exception:
                pass
            return "❌ Ocurrió un error al crear la orden. Por favor, intenta más tarde o contacta a soporte."

    # Cancelar
    elif respuesta in ("no", "cancelar", "cancel", "n"):
        try:
            with db.begin():
                # marcar conversación como inactiva y limpiar contexto
                if conversation and getattr(conversation, "id", None):
                    conv = db.query(type(conversation)).with_for_update().filter(
                        type(conversation).id == conversation.id,
                        type(conversation).is_active == True
                    ).one_or_none()
                else:
                    ConvModel = type(conversation) if conversation else None
                    conv = db.query(ConvModel).with_for_update().filter(
                        ConvModel.user_id == user.id,
                        ConvModel.is_active == True
                    ).one_or_none() if ConvModel else None

                if conv:
                    conv.is_active = False
                    conv.context_json = {}
                    db.add(conv)

                user.state = UserState.MENU_PRINCIPAL
                db.add(user)

                return "❌ Orden cancelada. Puedes elegir otra opción en el menú principal."
        except SQLAlchemyError:
            try:
                db.rollback()
            except Exception:
                pass
            return "❌ Ocurrió un error cancelando la orden. Intenta nuevamente."

    # Respuesta no reconocida
    else:
        return (
            "❌ No entendí tu respuesta. Por favor, responde *Sí* para confirmar la orden o *No* para cancelarla."
        )
