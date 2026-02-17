from sqlalchemy.exc import IntegrityError
from app.models.processed_message import ProcessedMessage

def register_message_if_new(db, message_id, user_id):
    registro = ProcessedMessage(
        message_id=message_id,
        user_id=user_id
    )
    db.add(registro)
    try:
        db.flush()  # Solo flush, el commit lo maneja webhook.py
        return True
    except IntegrityError:
        db.rollback()  # Limpiar sesión
        return False