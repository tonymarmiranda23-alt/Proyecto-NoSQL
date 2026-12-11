"""Uso: python cargar_lote.py libros_lote.csv"""
import sys

import mongo_db
import servicios_libros as sl

if __name__ == "__main__":
    ruta = sys.argv[1] if len(sys.argv) > 1 else "libros_lote.csv"
    mongo_db.inicializar()
    ok, errores = sl.cargar_lote(ruta)
    print(f"{ok} libros cargados en MongoDB y Chroma.")
    for e in errores:
        print("  ERROR:", e)
