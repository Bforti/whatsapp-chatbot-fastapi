from app.core.states import UserState
from app.models.order import Order
from sqlalchemy.exc import SQLAlchemyError

def handle(db, user, conversation, message):
    """
    Maneja el estado CONSULTANDO_ESTADO con atomicidad e idempotencia.
    - Usa una transacción (with db.begin()) para asegurar atomicidad al actualizar el estado del usuario.
    - Busca la orden dentro de la transacción; si no existe devuelve mensaje claro.
    """
    if not message or not message.strip():
        return "❌ Debes ingresar un número de orden. Por favor, inténtalo de nuevo."

    order_input = message.strip()

    try:
        with db.begin():
            # Buscar la orden dentro de la transacción
            orden = db.query(Order).filter(Order.order_number == order_input).one_or_none()

            if not orden:
                # No se encontró la orden; la tx sale normalmente sin cambios
                return (
                    f"❌ No encontré ninguna orden con el número '{order_input}'.\n"
                    "Verifica el número e inténtalo de nuevo, o escribe *menú* para volver."
                )

            # Preparar respuesta (lectura no destructiva)
            estado = orden.status
            fecha = orden.created_at.strftime("%d/%m/%Y %H:%M") if getattr(orden, "created_at", None) else "desconocida"
            plan = orden.plan or "No especificado"
            direccion = orden.address or "No especificada"

            respuesta = (
                f"📦 *Orden #{orden.order_number}*\n"
                f"📅 Fecha: {fecha}\n"
                f"📋 Plan: {plan}\n"
                f"📍 Dirección: {direccion}\n"
                f"🔹 Estado: {estado}\n\n"
                "¿Qué deseas hacer ahora?\n"
                "• *Menú* para volver al inicio\n"
                "• *Consultar* otra orden\n"
                "• *Soporte* para hablar con un agente"
            )

            # Actualizar estado del usuario de forma atómica e idempotente
            user.state = UserState.MENU_PRINCIPAL
            db.add(user)

        # La transacción se confirma al salir del with; devolvemos la respuesta
        return respuesta

    except SQLAlchemyError:
        try:
            db.rollback()
        except Exception:
            pass
        return "⚠️ Ocurrió un error consultando la orden. Intenta nuevamente más tarde."
