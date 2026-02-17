# services/orders.py
from app.models import user
from app.models.order import Order
from sqlalchemy.exc import IntegrityError
from app.core.states import UserState
import random
import string
import uuid

class OrderAlreadyExistsError(Exception):
    """Excepción lanzada cuando ya existe una orden activa para el usuario."""
    pass

def _persistir_orden(db, orden, idempotent = False, commit = True):
    """
    Persiste la orden y maneja IntegrityError.
    - Si commit=True hace commit/refresh.
    - Si commit=False hace flush/refresh (útil dentro de with db.begin() para atomicidad).
    - Si idempotent=True y hay conflicto devuelve la orden activa existente.
    """
    
    db.add(orden)
    try:
        if commit:
            db.commit()
            db.refresh(orden)
        else:
            db.flush()
        
        db.refresh(orden)
        return orden
    except IntegrityError:
        try:
            db.rollback()
        except Exception:
            pass
        if idempotent:
            return db.query(Order).filter(
                Order.user_id == orden.user_id,
                Order.is_active == True
            ).first()
        raise Exception("No se pudo crear la orden por conflicto de integridad.")

def generar_numero_orden() -> str:
    """Genera un order_number único tipo ORD-XXXXXXXXXXXX"""
    # Podrías usar un contador en BD o algo más sofisticado.
    # Por simplicidad, generamos un número aleatorio.
    return f"ORD-{uuid.uuid4().hex[:12].upper()}"

def create_order(db, user_id, *, order_number=None, plan=None, address=None, status="CREADA", datos_personales=None, idempotent=False):
    """
    Helper para crear una Order y hacer flush() sin commit.
    - Si order_number no se pasa, se genera uno.
    - Si idempotent=True y ocurre conflicto de unicidad devuelve la orden activa existente.
    """
    if not order_number:
        order_number = generar_numero_orden()

    orden = Order(
        order_number=order_number,
        user_id=user_id,
        plan=plan,
        address=address,
        status=status,
        is_active=True,
        datos_personales=datos_personales or {}
    )
    db.add(orden)
    try:
        db.flush()       # validar constraints y obtener id sin commit
        try:
            db.refresh(orden)
        except Exception:
            pass
        return orden
    except IntegrityError:
        # dejar la sesión en estado consistente y devolver existente si idempotent
        try:
            db.rollback()
        except Exception:
            pass
        if idempotent:
            return db.query(Order).filter(
                Order.user_id == user_id,
                Order.is_active == True
            ).first()
        raise

def crear_orden_desde_contexto(db, user_id, context):
    """
    Crea una orden a partir del contexto de la conversación.
    Retorna la instancia de Order creada.
    Atomicidad: la desactivación/revisión y la creación se hacen en una transacción.
    Idempotencia: si ya existe una orden activa, se detecta de forma segura (evita race conditions).
    """
    # Extraer datos del contexto
    plan = context.get("plan", "No especificado")
    direccion = context.get("direccion", "")
    datos_personales = context.get("datos_personales", {})

    # Crear la orden
    nueva = None
    order_num = generar_numero_orden()
    with db.begin():
        saved = create_order(
            db,
            user_id,
            order_number=order_num,
            plan=plan,
            address=direccion,
            status="CREADA",
            datos_personales=datos_personales,
            idempotent=True
        )
        nueva = saved
    # Si el helper devolvió una orden distinta a la que intentamos crear, significa que
    # ya existía una orden activa: tratamos eso como error de dominio.
    if nueva and nueva.order_number != order_num:
        raise OrderAlreadyExistsError("El usuario ya tiene una orden activa. No se puede crear otra.")
    return nueva

def confirmar_orden(db, user):
    """
    Confirma la orden en el flujo del usuario.
    Es idempotente y atómica: la creación de la orden y la actualización del usuario
    se realizan en la misma transacción.
    """
    order_num = generar_numero_orden()
    with db.begin():
        saved = create_order(
            db,
            user.id,
            order_number=order_num,
            plan=user.context.get("plan"),
            address=user.context.get("direccion"),
            status="CONFIRMADA",
            datos_personales=user.context.get("datos_personales", {}),
            idempotent=True
        )

        # Si se creó nueva orden (mismo order_number), actualizar usuario.
        if saved and saved.order_number == order_num:
            user.state = UserState.ORDEN_CREADA
            user.context = {}
            db.add(user)
    return saved


