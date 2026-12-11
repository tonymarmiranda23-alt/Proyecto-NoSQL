"""Préstamos y devoluciones dentro de TRANSACCIONES de MongoDB (requieren replica set)."""
import uuid
from datetime import datetime, timedelta, timezone

import config
import mongo_db


def registrar_prestamo(persona_id, libros_ids):
    """Marca libros no disponibles + inserta el préstamo, todo o nada.
    Regla: máximo 3 libros activos por persona (contando préstamos previos)."""
    ids = list(dict.fromkeys(libros_ids))
    if not ids:
        raise ValueError("Selecciona al menos un libro")
    if len(ids) > config.MAX_LIBROS_PRESTAMO:
        raise ValueError(f"Máximo {config.MAX_LIBROS_PRESTAMO} libros por persona")

    def operacion(sesion):
        if not mongo_db.personas().find_one({"id": persona_id}, session=sesion):
            raise ValueError("La persona no existe")
        activos = sum(len(p["libros_activos"]) for p in mongo_db.prestamos().find(
            {"persona_id": persona_id, "estado": "activo"}, session=sesion))
        if activos + len(ids) > config.MAX_LIBROS_PRESTAMO:
            raise ValueError(
                f"La persona ya tiene {activos} libro(s) prestado(s); "
                f"el límite es {config.MAX_LIBROS_PRESTAMO}")
        for lid in ids:
            r = mongo_db.libros().update_one(
                {"id": lid, "disponible": True},
                {"$set": {"disponible": False}}, session=sesion)
            if r.matched_count == 0:
                raise ValueError(f"El libro '{lid}' no existe o ya está prestado")
        ahora = datetime.now(timezone.utc)
        prestamo = {
            "id": "pre-" + uuid.uuid4().hex[:8], "persona_id": persona_id,
            "libros_activos": ids, "libros_devueltos": [], "estado": "activo",
            "fecha_prestamo": ahora,
            "fecha_limite": ahora + timedelta(days=config.DIAS_PRESTAMO)}
        mongo_db.prestamos().insert_one(prestamo, session=sesion)
        return prestamo["id"]

    with mongo_db.cliente().start_session() as sesion:
        return sesion.with_transaction(operacion)


def devolver_libros(persona_id, libros_ids):
    """Regresa libros a disponibles y cierra el préstamo si ya no le quedan activos."""
    ids = list(dict.fromkeys(libros_ids))
    if not ids:
        raise ValueError("Selecciona al menos un libro")

    def operacion(sesion):
        for lid in ids:
            pr = mongo_db.prestamos().find_one_and_update(
                {"persona_id": persona_id, "estado": "activo", "libros_activos": lid},
                {"$pull": {"libros_activos": lid}, "$push": {"libros_devueltos": lid}},
                session=sesion)
            if pr is None:
                raise ValueError(f"La persona no tiene prestado el libro '{lid}'")
            mongo_db.libros().update_one({"id": lid}, {"$set": {"disponible": True}},
                                         session=sesion)
        mongo_db.prestamos().update_many(
            {"persona_id": persona_id, "estado": "activo", "libros_activos": {"$size": 0}},
            {"$set": {"estado": "devuelto",
                      "fecha_devolucion": datetime.now(timezone.utc)}}, session=sesion)

    with mongo_db.cliente().start_session() as sesion:
        sesion.with_transaction(operacion)


def libros_prestados_a(persona_id):
    """Fichas de los libros que la persona tiene activos."""
    ids = [l for p in mongo_db.prestamos().find(
        {"persona_id": persona_id, "estado": "activo"}) for l in p["libros_activos"]]
    return list(mongo_db.libros().find({"id": {"$in": ids}}, {"_id": 0}))
