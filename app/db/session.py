from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import get_settings

settings = get_settings()
engine = create_engine(
    settings.DATABASE_URL,
	echo=settings.DEBUG,  # True en desarrollo, False en producción
    pool_size=10,          # Opcional: tamaño del pool
    max_overflow=20,       # Opcional: número máximo de conexiones adicionales
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

def get_db():
	db = SessionLocal()
	try:
		yield db

	finally:
		db.close()

