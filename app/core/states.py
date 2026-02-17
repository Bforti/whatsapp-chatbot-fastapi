from enum import Enum

class UserState(str, Enum):
    INICIO = "INICIO"
    MENU_PRINCIPAL = "MENU_PRINCIPAL"
    SELECCIONANDO_PLAN = "SELECCIONANDO_PLAN"
    CAPTURANDO_DIRECCION = "CAPTURANDO_DIRECCION"
    CAPTURANDO_DATOS_PERSONALES = "CAPTURANDO_DATOS_PERSONALES"
    CONFIRMANDO_ORDEN = "CONFIRMANDO_ORDEN"
    ORDEN_CREADA = "ORDEN_CREADA"
    CONSULTANDO_ESTADO = "CONSULTANDO_ESTADO"
    SOPORTE = "SOPORTE"

    @classmethod
    def initial(cls):
        """Estado por defecto al crear un usuario."""
        return cls.INICIO

    @classmethod
    def terminales(cls):
        """Estados que indican fin de flujo."""
        return {cls.ORDEN_CREADA}
