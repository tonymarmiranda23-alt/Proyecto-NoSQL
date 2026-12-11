import csv, traceback
import mongo_db, chroma_db, servicios_libros as sl

mongo_db.inicializar()
print("mongo ok")

chroma_db.guardar("prueba-diag", "Texto de prueba para el diagnostico")
print("chroma ok, documentos:", chroma_db.coleccion().count())
chroma_db.borrar("prueba-diag")

fila = next(csv.DictReader(open("libros_lote.csv", encoding="utf-8-sig")))
try:
    sl.alta_libro(fila)
    print("alta de libro ok:", fila["id"])
    sl.borrar_libro(fila["id"])
    print("borrado ok")
except Exception:
    traceback.print_exc()
