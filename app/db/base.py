from sqlalchemy.orm import DeclarativeBase, Session, relationship
from sqlalchemy import MetaData, Table, Column, select, DateTime
from sqlalchemy.sql import func

convention = {
	"ix": "ix_%(table_name)s_%(column_0_name)s",
	"uq": "uq_%(table_name)s_%(column_0_name)s",
	"fk": "fk_%(table_name)s_%(column_0_name)s",
	"pk": "pk_%(table_name)s_%(column_0_name)s"
	}
"""
con el bloque anterior definimos el nombre que tendran los elementos se
almacenaran como MetaData bajo las reglas dadas y no arbitrariamente, 
logrando que se identifiquen los elementos si se cambia de tecnologia
p.e: de SQLite a SQLAlchemy o Postgrees

"""

registro = MetaData(naming_convention = convention)



class TimestampMixin:
	created_at = Column(DateTime, server_default = func.now())
	updated_at = Column(DateTime, server_default = func.now(), onupdate = func.now())


class Base(DeclarativeBase):
	metadata = registro

	def __repr__(self):
		return f"<{self.__class__.__name__} id = {getattr(self, 'id', 'sin-id')}>"
	
