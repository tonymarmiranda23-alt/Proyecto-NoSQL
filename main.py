"""Administrador de biblioteca — MongoDB (documental) + Chroma (vectorial)."""
import threading
import tkinter as tk
from tkinter import messagebox, ttk

import embeddings
import mongo_db


def main():
    root = tk.Tk()
    root.title("Administrador de biblioteca — MongoDB + Chroma")
    root.geometry("1150x700")
    try:
        mongo_db.inicializar()
    except Exception as e:
        messagebox.showerror("MongoDB", f"{type(e).__name__}: {e}")
        root.destroy()
        return
    # Cargar el modelo en segundo plano para que la primera búsqueda no se congele.
    threading.Thread(target=embeddings.modelo, daemon=True).start()

    from ui_libros import TabLibros
    from ui_personas import TabPersonas
    from ui_prestamos import TabPrestamos

    nb = ttk.Notebook(root)
    nb.pack(fill="both", expand=True)
    nb.add(TabLibros(nb), text="Libros")
    nb.add(TabPersonas(nb), text="Personas")
    nb.add(TabPrestamos(nb), text="Préstamos")
    root.mainloop()


if __name__ == "__main__":
    main()
