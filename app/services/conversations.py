# services/conversations.py
from app.models.conversation import Conversation
from sqlalchemy.exc import SQLAlchemyError

def get_active_conversation(db, user_id):
    """Retorna la conversación activa del usuario, o None."""
    return db.query(Conversation).filter(
        Conversation.user_id == user_id,
        Conversation.is_active == True
    ).first()

def create_conversation(db, user_id, context=None):
    """Crea una nueva conversación activa para el usuario, desactivando las anteriores."""
    try:
        #Usar contexto transaccional: si ocurre una excepción, todo se deshace
        with db.begin():
            # Desactivar conversaciones previas
            db.query(Conversation).filter(
                Conversation.user_id == user_id,
                Conversation.is_active == True
            ).update({"is_active": False}, synchronize_session=False)
    
            # Crear nueva
            nueva = Conversation(
                user_id=user_id,
                context_json=context or {},
                is_active=True
            )
            db.add(nueva)
        db.refresh(nueva)
        return nueva
    except SQLAlchemyError:
        # Asegurarse de rollback por si la sesión quedó en estado erróneo
        try:
            db.rollback()
        except Exception:
            pass
        # Re-levantar para que la capa superior maneje el error (logging/HTTP 500/409, etc.)
        raise
