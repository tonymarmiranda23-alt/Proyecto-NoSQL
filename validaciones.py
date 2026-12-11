"""Validaciones de la interfaz (la base de datos las vuelve a exigir con $jsonSchema)."""
import re
from datetime import datetime

import config

CAMPOS_LIBRO = ["id", "isbn", "titulo", "autor", "anio", "editorial", "genero",
                "tema", "idioma", "pasta", "paginas", "calificacion"]


def _txt(d, campo, obligatorio=True):
    v = str(d.get(campo, "") or "").strip()
    if obligatorio and not v:
        raise ValueError(f"'{campo}' es obligatorio")
    return v


def _entero(d, campo, minimo=0):
    try:
        v = int(str(d.get(campo, "")).strip())
    except ValueError:
        raise ValueError(f"'{campo}' debe ser un número entero")
    if v < minimo:
        raise ValueError(f"'{campo}' debe ser >= {minimo}")
    return v


def _booleano(v):
    if isinstance(v, bool):
        return v
    return str(v).strip().lower() in ("true", "1", "si", "sí", "yes", "verdadero")


def validar_libro(d):
    """Devuelve (doc_para_mongo, sinopsis). Respeta tipos: int, float, bool."""
    doc = {c: _txt(d, c) for c in ("id", "isbn", "titulo", "autor", "editorial",
                                    "genero", "tema", "idioma", "pasta")}
    if not re.fullmatch(r"[0-9Xx-]{10,17}", doc["isbn"]):
        raise ValueError("ISBN con formato inválido (10 a 17 dígitos/guiones)")
    if doc["pasta"] not in config.PASTAS:
        raise ValueError(f"'pasta' debe ser una de {config.PASTAS}")
    doc["anio"] = _entero(d, "anio", 0)
    if doc["anio"] > datetime.now().year + 1:
        raise ValueError("'anio' no puede estar en el futuro")
    doc["paginas"] = _entero(d, "paginas", 1)
    try:
        doc["calificacion"] = float(str(d.get("calificacion", "")).replace(",", ".").strip())
    except ValueError:
        raise ValueError("'calificacion' debe ser un número decimal (0 a 5)")
    if not 0 <= doc["calificacion"] <= 5:
        raise ValueError("'calificacion' debe estar entre 0 y 5")
    doc["disponible"] = _booleano(d.get("disponible", True))
    sinopsis = _txt(d, "sinopsis")
    return doc, sinopsis


def validar_persona(d):
    p = {
        "nombre": _txt(d, "nombre"),
        "apellido_paterno": _txt(d, "apellido_paterno"),
        "apellido_materno": _txt(d, "apellido_materno", obligatorio=False),
        "calle_numero": _txt(d, "calle_numero"),
        "colonia": _txt(d, "colonia"),
        "ciudad": _txt(d, "ciudad"),
    }
    fecha = _txt(d, "fecha_nacimiento")
    try:
        f = datetime.strptime(fecha, "%Y-%m-%d")
    except ValueError:
        raise ValueError("'fecha_nacimiento' debe tener formato YYYY-MM-DD")
    if f > datetime.now():
        raise ValueError("'fecha_nacimiento' no puede ser futura")
    p["fecha_nacimiento"] = fecha
    p["genero"] = _txt(d, "genero")
    if p["genero"] not in config.GENEROS_PERSONA:
        raise ValueError("'genero' fuera de la lista")
    correo = _txt(d, "correo")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", correo):
        raise ValueError("'correo' debe contener @ y un punto después")
    p["correo"] = correo
    tel = _txt(d, "telefono")
    if not re.fullmatch(r"\d{10}", tel):
        raise ValueError("'telefono' debe tener exactamente 10 dígitos")
    p["telefono"] = tel
    p["estado"] = _txt(d, "estado")
    if p["estado"] not in config.ESTADOS:
        raise ValueError("'estado' fuera de la lista de 32 entidades")
    cp = _txt(d, "codigo_postal")
    if not re.fullmatch(r"\d{5}", cp):
        raise ValueError("'codigo_postal' debe tener 5 dígitos")
    p["codigo_postal"] = cp
    p["ocupacion"] = _txt(d, "ocupacion")
    if p["ocupacion"] not in config.OCUPACIONES:
        raise ValueError("'ocupacion' fuera de la lista")
    p["tipo_usuario"] = _txt(d, "tipo_usuario")
    if p["tipo_usuario"] not in config.TIPOS_USUARIO:
        raise ValueError("'tipo_usuario' fuera de la lista")
    if not _booleano(d.get("acepta_aviso_privacidad", False)):
        raise ValueError("Debes aceptar el aviso de privacidad para guardar")
    p["acepta_aviso_privacidad"] = True
    return p
