"""Lógica de personas. Los datos personales se cifran antes de llegar a MongoDB."""
import uuid
from datetime import datetime, timezone

from pymongo.errors import DuplicateKeyError, WriteError

import mongo_db
import seguridad
from validaciones import validar_persona

CIFRADOS = ["nombre", "apellido_paterno", "apellido_materno", "fecha_nacimiento",
            "genero", "correo", "telefono", "calle_numero", "colonia", "ciudad",
            "estado", "codigo_postal"]
EN_CLARO = ["ocupacion", "tipo_usuario", "acepta_aviso_privacidad"]


def _cifrar(p):
    reg = {c: seguridad.cifrar(p.get(c, "")) for c in CIFRADOS}
    reg.update({c: p[c] for c in EN_CLARO})
    reg["correo_idx"] = seguridad.indice_ciego(p["correo"])
    return reg


def _descifrar(reg):
    p = {c: seguridad.descifrar(reg[c]) for c in CIFRADOS}
    p.update({c: reg[c] for c in EN_CLARO})
    p["id"] = reg["id"]
    p["fecha_alta"] = reg["fecha_alta"]
    return p


def nombre_completo(p):
    return " ".join(x for x in (p["nombre"], p["apellido_paterno"], p["apellido_materno"]) if x)


def alta_persona(datos):
    p = validar_persona(datos)
    reg = _cifrar(p)
    reg["id"] = "per-" + uuid.uuid4().hex[:8]
    reg["fecha_alta"] = datetime.now(timezone.utc)
    try:
        mongo_db.personas().insert_one(reg)
    except DuplicateKeyError:
        raise ValueError("Ya existe una persona registrada con ese correo")
    except WriteError as e:
        raise ValueError(f"MongoDB rechazó el documento: {e}")
    return reg["id"]


def obtener_persona(id_):
    reg = mongo_db.personas().find_one({"id": id_}, {"_id": 0})
    return _descifrar(reg) if reg else None


def actualizar_persona(id_, datos):
    if not mongo_db.personas().find_one({"id": id_}):
        raise ValueError("La persona no existe")
    reg = _cifrar(validar_persona(datos))
    try:
        mongo_db.personas().update_one({"id": id_}, {"$set": reg})
    except DuplicateKeyError:
        raise ValueError("Ese correo ya pertenece a otra persona")
    except WriteError as e:
        raise ValueError(f"MongoDB rechazó el documento: {e}")


def listar_personas():
    regs = mongo_db.personas().find({}, {"_id": 0})
    return sorted((_descifrar(r) for r in regs), key=nombre_completo)


def personas_con_prestamos_activos():
    """Pipeline de agregación con $lookup personas -> prestamos."""
    pipeline = [
        {"$lookup": {
            "from": "prestamos",
            "let": {"pid": "$id"},
            "pipeline": [{"$match": {"$expr": {"$eq": ["$persona_id", "$$pid"]},
                                     "estado": "activo"}}],
            "as": "prestamos_activos"}},
        {"$match": {"prestamos_activos.0": {"$exists": True}}},
        {"$project": {"_id": 0}},
    ]
    res = []
    for reg in mongo_db.personas().aggregate(pipeline):
        activos = reg.pop("prestamos_activos")
        p = _descifrar(reg)
        p["libros_activos"] = [l for pr in activos for l in pr["libros_activos"]]
        res.append(p)
    return sorted(res, key=nombre_completo)
