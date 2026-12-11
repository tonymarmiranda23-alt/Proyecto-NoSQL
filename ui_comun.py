import tkinter as tk
from tkinter import ttk


def crear_tabla(padre, columnas, seleccion="browse", alto=14):
    """columnas: [(nombre, ancho)]. Devuelve el Treeview ya empacado con scroll."""
    marco = ttk.Frame(padre)
    marco.pack(fill="both", expand=True, padx=8, pady=6)
    tree = ttk.Treeview(marco, columns=[c for c, _ in columnas], show="headings",
                        selectmode=seleccion, height=alto)
    for nombre, ancho in columnas:
        tree.heading(nombre, text=nombre)
        tree.column(nombre, width=ancho, anchor="w")
    sb = ttk.Scrollbar(marco, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=sb.set)
    tree.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    return tree


def llenar(tree, filas, columnas, clave="id"):
    tree.delete(*tree.get_children())
    for f in filas:
        valores = []
        for c, _ in columnas:
            v = f.get(c, "")
            if isinstance(v, bool):
                v = "sí" if v else "no"
            valores.append(v)
        tree.insert("", "end", iid=str(f[clave]), values=valores)
