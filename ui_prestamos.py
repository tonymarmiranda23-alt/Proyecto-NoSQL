import tkinter as tk
from tkinter import messagebox, ttk

import config
import servicios_libros as sl
import servicios_personas as sp
import servicios_prestamos as spr
from ui_comun import crear_tabla, llenar

COL = [("id", 70), ("titulo", 260), ("autor", 160), ("genero", 110), ("disponible", 80)]


class TabPrestamos(ttk.Frame):
    def __init__(self, master):
        super().__init__(master)
        sup = ttk.Frame(self)
        sup.pack(fill="x", padx=8, pady=8)
        ttk.Label(sup, text="Persona:").pack(side="left")
        self.persona = tk.StringVar()
        self.cb = ttk.Combobox(sup, textvariable=self.persona, state="readonly", width=60)
        self.cb.pack(side="left", padx=4)
        ttk.Button(sup, text="Recargar personas", command=self.cargar_personas).pack(side="left")
        self.ids = {}

        ttk.Label(self, text=f"PRESTAR — selecciona hasta {config.MAX_LIBROS_PRESTAMO} libros disponibles",
                  font=("TkDefaultFont", 10, "bold")).pack(anchor="w", padx=8)
        bus = ttk.Frame(self)
        bus.pack(fill="x", padx=8)
        self.q = tk.StringVar()
        e = ttk.Entry(bus, textvariable=self.q, width=45)
        e.pack(side="left")
        e.bind("<Return>", lambda _: self.buscar())
        ttk.Button(bus, text="Buscar (semántico)", command=self.buscar).pack(side="left", padx=4)
        ttk.Button(bus, text="Todos los disponibles", command=self.todos).pack(side="left")
        self.t_disp = crear_tabla(self, COL, seleccion="extended", alto=7)
        ttk.Button(self, text="Registrar préstamo", command=self.prestar).pack(anchor="w", padx=8)

        ttk.Label(self, text="DEVOLVER — libros que la persona tiene prestados",
                  font=("TkDefaultFont", 10, "bold")).pack(anchor="w", padx=8, pady=(10, 0))
        ttk.Button(self, text="Ver préstamos de la persona", command=self.ver_prestados).pack(anchor="w", padx=8)
        self.t_pres = crear_tabla(self, COL, seleccion="extended", alto=5)
        ttk.Button(self, text="Devolver seleccionados", command=self.devolver).pack(anchor="w", padx=8, pady=(0, 8))
        self.cargar_personas()

    def cargar_personas(self):
        try:
            ps = sp.listar_personas()
        except Exception:
            return
        self.ids = {f"{p['id']} — {sp.nombre_completo(p)}": p["id"] for p in ps}
        self.cb["values"] = list(self.ids)

    def _persona_id(self):
        if not self.persona.get():
            messagebox.showinfo("Persona", "Selecciona primero una persona")
            return None
        return self.ids[self.persona.get()]

    def buscar(self):
        if self.q.get().strip():
            llenar(self.t_disp, sl.buscar_semantico(self.q.get().strip(), solo_disponibles=True), COL)

    def todos(self):
        llenar(self.t_disp, sl.listar_libros(disponible=True), COL)

    def prestar(self):
        pid, sel = self._persona_id(), self.t_disp.selection()
        if not pid:
            return
        try:
            prestamo = spr.registrar_prestamo(pid, list(sel))
        except ValueError as e:
            messagebox.showerror("No se pudo prestar", str(e))
            return
        except Exception as e:
            messagebox.showerror("Error (transacción revertida)", f"{type(e).__name__}: {e}")
            return
        messagebox.showinfo("Préstamo registrado", f"Préstamo {prestamo} registrado.")
        self.todos()
        self.ver_prestados()

    def ver_prestados(self):
        pid = self._persona_id()
        if pid:
            llenar(self.t_pres, spr.libros_prestados_a(pid), COL)

    def devolver(self):
        pid, sel = self._persona_id(), self.t_pres.selection()
        if not pid:
            return
        try:
            spr.devolver_libros(pid, list(sel))
        except ValueError as e:
            messagebox.showerror("No se pudo devolver", str(e))
            return
        except Exception as e:
            messagebox.showerror("Error (transacción revertida)", f"{type(e).__name__}: {e}")
            return
        messagebox.showinfo("Devolución", "Libros devueltos y marcados como disponibles.")
        self.ver_prestados()
        self.todos()
