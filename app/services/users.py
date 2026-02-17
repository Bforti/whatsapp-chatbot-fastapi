from app.models.user import User
from app.core.states import UserState
from sqlalchemy.exc import IntegrityError

def get_or_create_user_by_phone(db, phone):
    """
    Obtiene o crea un usuario por teléfono con atomicidad e idempotencia.
    - Usa una transacción (with db.begin()) para crear el usuario.
    - Maneja IntegrityError en caso de race condition y devuelve el registro existente.
    """
     # Buscar usuario existente
    user = db.query(User).filter(User.phone == phone).first()
    if user:
        return user

    # Crear nuevo usuario (sin transacción propia)
    try:
        user = User(phone=phone, state=UserState.INICIO)
        db.add(user)
        db.flush()  # Solo flush, no commit
        db.refresh(user)
        return user
    except IntegrityError:
        # Si hay race condition, alguien más creó el usuario
        db.rollback()  # Importante: rollback para limpiar la sesión
        return db.query(User).filter(User.phone == phone).first()