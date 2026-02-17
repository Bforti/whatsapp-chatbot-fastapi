import pytest
from sqlalchemy import Column, Integer, String
from app.db.base import Base, TimestampMixin

def test_base_repr():
    """Test que la representación de Base funciona"""
    class TestModel(Base):
        __tablename__ = "test_model"
        id = Column(Integer, primary_key=True)
        nombre = Column(String)
    
    test = TestModel(id = 1, nombre="Test")
    assert repr(test) == "<TestModel id = 1>"

def test_timestamp_mixin(db_session):
    """Test que el TimestampMixin agrega created_at y updated_at"""
    class ProductoTest(Base, TimestampMixin):
        __tablename__ = "productos_test"
        id = Column(Integer, primary_key=True)
        nombre = Column(String)
    
    # Crear en la base de datos de prueba
    ProductoTest.__table__.create(db_session.bind)
    
    producto = ProductoTest(nombre="Test")
    db_session.add(producto)
    db_session.commit()
    
    assert producto.created_at is not None
    assert producto.updated_at is not None
