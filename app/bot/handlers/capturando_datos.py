# bot/handlers/capturando_datos.py
from app.core.states import UserState
from app.models.conversation import Conversation
from sqlalchemy.exc import SQLAlchemyError

def handle(db, user, conversation, message):
    """
    Maneja el estado CAPTURANDO_DATOS_PERSONALES.
    Recibe el mensaje del usuario y lo asigna al campo correspondiente según el contexto.
    Ahora con atomicidad e idempotencia:
     - Usa una transacción (with db.begin()).
     - Bloquea la conversación con for_update para evitar race conditions.
     - Es idempotente: si el mismo dato ya está guardado, no lo sobreescribe y responde adecuadamente.
    """

    mensaje_limpio = (message or "").strip()
    # Operar dentro de transacción para atomicidad
    try:
        with db.begin():
            # Intentar recargar y bloquear la conversación para evitar concurrent updates
            conv = None
            if conversation and getattr(conversation, "id", None):
                conv = db.query(Conversation).with_for_update().filter(
                    Conversation.id == conversation.id,
                    Conversation.is_active == True
                ).one_or_none()

            if not conv:
                # Si no hay conversación activa, volver al menú (estado en DB dentro de la tx)
                user.state = UserState.MENU_PRINCIPAL
                db.add(user)
                return "⚠️ Hubo un error con tu sesión. Volvamos al menú principal."

            # Obtener/normalizar contexto
            context = conv.context_json or {}
            datos = context.get("datos_personales", {})
            campo = context.get("campo_actual", "nombre")

            # Asegurar estructuras
            if "datos_personales" not in context:
                context["datos_personales"] = datos
            if "campo_actual" not in context:
                context["campo_actual"] = campo

            respuesta = None

            # Procesar cada campo con checks idempotentes (si ya estaba guardado y es igual, no volver a setear)
            if campo == "nombre":
                if not mensaje_limpio or len(mensaje_limpio) < 2:
                    return "❌ El nombre debe tener al menos 2 caracteres. Por favor, ingrésalo nuevamente."
                if not all(x.isalpha() or x.isspace() for x in mensaje_limpio):
                    return "❌ El nombre solo debe contener letras y espacios. Intenta de nuevo."
                # Idempotencia: si ya existe y es igual, avanzamos sin cambios
                if datos.get("nombre") == mensaje_limpio:
                    respuesta = "✅ Nombre ya registrado. Por favor ingresa tu cédula:"
                    context["campo_actual"] = "cedula"
                else:
                    datos["nombre"] = mensaje_limpio
                    context["campo_actual"] = "cedula"
                    respuesta = "✅ Nombre guardado. Ahora ingresa tu cédula (solo números, sin puntos ni guiones):"

            elif campo == "cedula":
                if not mensaje_limpio.isdigit():
                    return "❌ La cédula debe contener solo números. Intenta de nuevo."
                if len(mensaje_limpio) < 5 or len(mensaje_limpio) > 12:
                    return "❌ La cédula debe tener entre 5 y 12 dígitos. Verifica e ingresa nuevamente."
                if datos.get("cedula") == mensaje_limpio:
                    respuesta = "✅ Cédula ya registrada. Por favor ingresa tu número de factura (o 'no'):"
                    context["campo_actual"] = "factura"
                else:
                    datos["cedula"] = mensaje_limpio
                    context["campo_actual"] = "factura"
                    respuesta = "✅ Cédula guardada. Por último, ingresa tu número de factura (si tienes una previa). Si no tienes, escribe 'no'."

            elif campo == "factura":
                if mensaje_limpio.lower() in ("no", "ninguna", "no tengo", "-"):
                    new_factura = None
                else:
                    if len(mensaje_limpio) > 20:
                        return "❌ El número de factura es demasiado largo. Máximo 20 caracteres."
                    new_factura = mensaje_limpio

                if datos.get("factura") == new_factura:
                    # Ya estaba guardado — idempotente
                    pass
                else:
                    datos["factura"] = new_factura

                # Finalizo captura y paso a confirmar orden
                user.state = UserState.CONFIRMANDO_ORDEN
                context.pop("campo_actual", None)

                plan = context.get("plan", "No especificado")
                direccion = context.get("direccion", "No especificada")
                nombre = datos.get("nombre", "")
                cedula = datos.get("cedula", "")
                factura = datos.get("factura", "No proporcionada")

                respuesta = (
                    "✅ ¡Datos personales guardados! Ahora revisemos tu pedido:\n\n"
                    f"📦 *Plan*: {plan}\n"
                    f"📍 *Dirección*: {direccion}\n"
                    f"👤 *Nombre*: {nombre}\n"
                    f"🆔 *Cédula*: {cedula}\n"
                    f"🧾 *Factura*: {factura if factura else 'No'}\n\n"
                    "¿Confirmas que todos los datos son correctos?\n"
                    "Responde *Sí* para crear la orden o *No* para cancelar."
                )
            else:
                context["campo_actual"] = "nombre"
                respuesta = "⚠️ Hubo un problema. Empecemos de nuevo. Ingresa tu nombre:"

            # Persistir cambios en la conversación y usuario dentro de la tx
            conv.context_json = context
            db.add(conv)
            db.add(user)
            # Salir del with db.begin() confirma la tx
            return respuesta

    except SQLAlchemyError:
        # En caso de error asegurar que la sesión quede limpia y dejar que capa superior maneje el fallo
        try:
            db.rollback()
        except Exception:
            pass
        # Mensaje genérico al usuario
        return "⚠️ Ocurrió un error procesando tus datos. Intenta nuevamente."

