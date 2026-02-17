import pytest
from app.core.states import UserState
from app.models.user import User
from app.models.conversation import Conversation
from app.models.order import Order

def test_user_creation(db_session):
    user = User(phone="123", state=UserState.INICIO)
    db_session.add(user)
    db_session.commit()
    assert user.id is not None
    assert user.phone == "123"

def test_user_unique_phone(db_session):
    user1 = User(phone="123", state=UserState.INICIO)
    user2 = User(phone="123", state=UserState.INICIO)
    db_session.add(user1)
    db_session.commit()
    
    db_session.add(user2)
    with pytest.raises(Exception):
        db_session.commit()
    db_session.rollback()

def test_conversation_creation(db_session):
    user = User(phone="123", state=UserState.INICIO)
    db_session.add(user)
    db_session.commit()
    
    conv = Conversation(user_id=user.id, context_json={}, is_active=True)
    db_session.add(conv)
    db_session.commit()
    
    assert conv.id is not None
    assert conv.is_active == True

def test_order_creation(db_session):
    user = User(phone="123", state=UserState.INICIO)
    db_session.add(user)
    db_session.commit()
    
    order = Order(
        order_number="ORD-123",
        user_id=user.id,
        plan="Internet 100Mb",
        address="Calle Test",
        status="CREADA",
        is_active=True,
        datos_personales={"nombre": "Test", "cedula": "123"}  # <-- AGREGADO
    )
    db_session.add(order)
    db_session.commit()
    
    assert order.id is not None
    assert order.order_number == "ORD-123"
    assert order.datos_personales["nombre"] == "Test"
