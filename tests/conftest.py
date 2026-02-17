import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db.base import Base

@pytest.fixture
def db_session():
    """
    Crea una sesión de base de datos SQLite en memoria para pruebas.
    Las tablas se crean al inicio y se descartan al finalizar.
    """
    # Motor en memoria
    engine = create_engine("sqlite:///:memory:")
    # Crear todas las tablas
    Base.metadata.create_all(engine)
    # Fábrica de sesiones
    TestingSessionLocal = sessionmaker(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
