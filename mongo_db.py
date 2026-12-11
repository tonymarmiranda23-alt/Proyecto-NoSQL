"""MongoDB: conexión, validación $jsonSchema e índices."""
from pymongo import ASCENDING, MongoClient

import config

_cliente = None


def cliente():
    global _cliente
    if _cliente is None:
        _cliente = MongoClient(config.MONGO_URI, serverSelectionTimeoutMS=5000)
        _cliente.admin.command("ping")
    return _cliente


def db():
    return cliente()[config.DB_NAME]


def libros():
    return db()["libros"]


def personas():
    return db()["personas"]


def prestamos():
    return db()["prestamos"]


def es_replica_set():
    return "setName" in cliente().admin.command("hello")


_STR = {"bsonType": "string", "minLength": 1}
_ENT = ["int", "long"]

SCHEMA_LIBROS = {
    "bsonType": "object",
    "required": ["id", "isbn", "titulo", "autor", "anio", "editorial", "genero",
                 "tema", "idioma", "pasta", "paginas", "calificacion", "disponible"],
    "additionalProperties": False,
    "properties": {
        "_id": {},
        "id": _STR,
        "isbn": {"bsonType": "string", "pattern": r"^[0-9Xx-]{10,17}$"},
        "titulo": _STR, "autor": _STR, "editorial": _STR,
        "genero": _STR, "tema": _STR, "idioma": _STR,
        "anio": {"bsonType": _ENT, "minimum": 0, "maximum": 2100},
        "pasta": {"enum": config.PASTAS},
        "paginas": {"bsonType": _ENT, "minimum": 1},
        "calificacion": {"bsonType": "double", "minimum": 0, "maximum": 5},
        "disponible": {"bsonType": "bool"},
    },
}

# Los datos personales se guardan CIFRADOS (cadenas opacas); por eso el formato
# (correo, teléfono, CP...) se valida en la aplicación ANTES de cifrar, y la base
# exige estructura, tipos, listas cerradas y consentimiento.
_CAMPOS_CIFRADOS = ["nombre", "apellido_paterno", "apellido_materno",
                    "fecha_nacimiento", "genero", "correo", "telefono",
                    "calle_numero", "colonia", "ciudad", "estado", "codigo_postal"]

SCHEMA_PERSONAS = {
    "bsonType": "object",
    "required": ["id", "correo_idx", "ocupacion", "tipo_usuario",
                 "acepta_aviso_privacidad", "fecha_alta"] + _CAMPOS_CIFRADOS,
    "additionalProperties": False,
    "properties": {
        "_id": {},
        "id": _STR,
        "correo_idx": {"bsonType": "string", "pattern": "^[0-9a-f]{64}$"},
        "ocupacion": {"enum": config.OCUPACIONES},
        "tipo_usuario": {"enum": config.TIPOS_USUARIO},
        "acepta_aviso_privacidad": {"bsonType": "bool", "enum": [True]},
        "fecha_alta": {"bsonType": "date"},
        **{c: _STR for c in _CAMPOS_CIFRADOS},
    },
}

SCHEMA_PRESTAMOS = {
    "bsonType": "object",
    "required": ["id", "persona_id", "libros_activos", "libros_devueltos",
                 "estado", "fecha_prestamo", "fecha_limite"],
    "properties": {
        "_id": {},
        "id": _STR,
        "persona_id": _STR,
        "libros_activos": {"bsonType": "array", "maxItems": config.MAX_LIBROS_PRESTAMO,
                           "items": {"bsonType": "string"}},
        "libros_devueltos": {"bsonType": "array", "items": {"bsonType": "string"}},
        "estado": {"enum": ["activo", "devuelto"]},
        "fecha_prestamo": {"bsonType": "date"},
        "fecha_limite": {"bsonType": "date"},
        "fecha_devolucion": {"bsonType": "date"},
    },
}


def inicializar():
    """Crea colecciones con validador, índices. Idempotente."""
    if not es_replica_set():
        raise RuntimeError(
            "MongoDB no está corriendo como replica set; las transacciones "
            "no funcionarán. Revisa el README (docker compose up -d).")
    d = db()
    existentes = d.list_collection_names()
    for nombre, esquema in (("libros", SCHEMA_LIBROS), ("personas", SCHEMA_PERSONAS),
                            ("prestamos", SCHEMA_PRESTAMOS)):
        validador = {"$jsonSchema": esquema}
        if nombre in existentes:
            d.command("collMod", nombre, validator=validador,
                      validationLevel="strict", validationAction="error")
        else:
            d.create_collection(nombre, validator=validador,
                                validationLevel="strict", validationAction="error")
    crear_indices()


def crear_indices():
    # 1) Fichas por id: Chroma devuelve ids y aquí se traen con $in; id es único.
    libros().create_index([("id", ASCENDING)], unique=True, name="idx_libros_id")
    # 2) Filtro del catálogo por género y año.
    libros().create_index([("genero", ASCENDING), ("anio", ASCENDING)],
                          name="idx_libros_genero_anio")
    # 3) Filtro por disponibilidad (listar libros prestables).
    libros().create_index([("disponible", ASCENDING)], name="idx_libros_disponible")
    # 4) Préstamos activos de una persona (alta, límite de 3, devolución, $lookup).
    prestamos().create_index([("persona_id", ASCENDING), ("estado", ASCENDING)],
                             name="idx_prestamos_persona_estado")
    # 5) Correo sin duplicados, buscando por índice ciego (el correo va cifrado).
    personas().create_index([("correo_idx", ASCENDING)], unique=True,
                            name="idx_personas_correo")
    personas().create_index([("id", ASCENDING)], unique=True, name="idx_personas_id")
