# bot/router.py
from app.bot.handlers import (
    inicio,
    menu_principal,
    seleccionando_plan,
    capturando_direccion,
    capturando_datos,
    confirmando_orden,
    orden_creada,
    consultando_estado,
    soporte,
)
from app.core.states import UserState
from app.services import conversations, users
from app.utils import whatsapp
import logging

logger = logging.getLogger(__name__)

# Mapeo estado → función handler
_handler_map = {
    UserState.INICIO: inicio.handle,
    UserState.MENU_PRINCIPAL: menu_principal.handle,
    UserState.SELECCIONANDO_PLAN: seleccionando_plan.handle,
    UserState.CAPTURANDO_DIRECCION: capturando_direccion.handle,
    UserState.CAPTURANDO_DATOS_PERSONALES: capturando_datos.handle,
    UserState.CONFIRMANDO_ORDEN: confirmando_orden.handle,
    UserState.ORDEN_CREADA: orden_creada.handle,
    UserState.CONSULTANDO_ESTADO: consultando_estado.handle,
    UserState.SOPORTE: soporte.handle,
}

def _handle_global_commands(message: str, user, conversation, db):
    """Retorna (respuesta, handled) si es comando global."""
    msg_lower = message.strip().lower()
    if msg_lower in ("cancelar", "salir"):
        # Cancelar: limpiar contexto, ir a MENU_PRINCIPAL
        if conversation:
            conversation.is_active = False
        user.state = UserState.MENU_PRINCIPAL
        db.commit()
        return "❌ Flujo cancelado. ¿En qué puedo ayudarte?", True
    elif msg_lower in ("menu", "menú", "inicio"):
        if conversation:
            conversation.is_active = False
        user.state = UserState.MENU_PRINCIPAL
        db.commit()
        return "🔙 Volviendo al menú principal. Elige una opción:", True
    elif msg_lower in ("ayuda", "help"):
        # Mostrar ayuda genérica, no cambiar estado
        help_text = (
            "ℹ️ *Ayuda*\n"
            "Puedes escribir:\n"
            "- *cancelar* para terminar el flujo actual\n"
            "- *menú* para volver al menú principal\n"
            "- *ayuda* para ver este mensaje"
        )
        return help_text, True
    return None, False

def route_message(db, user, message: str):
    """
    Procesa un mensaje según el estado del usuario.
    Retorna el texto de respuesta.
    """
    # 1. Obtener conversación activa del usuario (si existe)
    conversation = conversations.get_active_conversation(db, user.id)

    # 2. Verificar comandos globales
    resp, handled = _handle_global_commands(message, user, conversation, db)
    if handled:
        return resp

    # 3. Obtener handler según estado
    handler = _handler_map.get(user.state)
    if not handler:
        logger.error(f"Estado desconocido: {user.state}")
        user.state = UserState.MENU_PRINCIPAL
        db.commit()
        return "⚠️ Hubo un error. Volvamos al menú principal."

    # 4. Ejecutar handler
    try:
        respuesta = handler(db, user, conversation, message)
        return respuesta
    except Exception as e:
        logger.exception(f"Error en handler para estado {user.state}")
        return "❌ Ocurrió un error interno. Intenta de nuevo más tarde."
