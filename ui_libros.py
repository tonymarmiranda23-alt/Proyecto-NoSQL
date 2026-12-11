import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import config
import servicios_libros as sl
from ui_comun import crear_tabla, llenar

COLUMNAS = [("id", 70), ("titulo", 240), ("autor", 150), ("anio", 50),
            ("genero", 110), ("tema", 110), ("pasta", 60), ("paginas", 60),
            ("calificacion", 80), ("disponible", 80), ("similitud", 70)]


class FormLibro(tk.Toplevel):
    CAMPOS = ["id", "isbn", "titulo", "autor", "anio", "editorial", "genero",
              "tema", "idioma", "pasta", "paginas", "calificacion"]

    def __init__(self, master, libro=None, al_terminar=None):
        super().__init__(master)
        self.title("Editar libro" if libro else "Alta de libro")
        self.libro, self.al_terminar, self.vars = libro, al_terminar, {}
        for i, c in enumerate(self.CAMPOS):
            ttk.Label(self, text=c).grid(row=i, column=0, sticky="e", padx=6, pady=2)
            v = tk.StringVar(value=str(libro.get(c, "")) if libro else "")
            self.vars[c] = v
            if c == "pasta":
                w = ttk.Combobox(self, textvariable=v, values=config.PASTAS,
                                 state="readonly", width=47)
            else:
                w = ttk.Entry(self, textvariable=v, width=50)
            w.grid(row=i, column=1, padx=6, pady=2)
            if libro and c == "id":
                w.state(["disabled"])
        n = len(self.CAMPOS)
        ttk.Label(self, text="sinopsis").grid(row=n, column=0, sticky="ne", padx=6, pady=2)
        self.sinopsis = tk.Text(self, width=50, height=8, wrap="word")
        self.sinopsis.grid(row=n, column=1, padx=6, pady=2)
        if libro:
            self.sinopsis.insert("1.0", libro.get("sinopsis", ""))
        botones = ttk.Frame(self)
        botones.grid(row=n + 1, column=0, columnspan=2, pady=8)
        ttk.Button(botones, text="Guardar", command=self.guardar).pack(side="left", padx=6)
        ttk.Button(botones, text="Cancelar", command=self.destroy).pack(side="left", padx=6)
        self.grab_set()

    def guardar(self):
        datos = {c: v.get() for c, v in self.vars.items()}
        datos["sinopsis"] = self.sinopsis.get("1.0", "end").strip()
        try:
            if self.libro:
                recalculado = sl.actualizar_libro(self.libro["id"], datos)
                aviso = ("Libro actualizado. La sinopsis cambió: se recalculó el vector."
                         if recalculado else
                         "Libro actualizado. Solo cambiaron metadatos: el vector no se recalculó.")
            else:
                sl.alta_libro(datos)
                aviso = "Libro guardado en MongoDB y Chroma."
        except ValueError as e:
            messagebox.showerror("No se pudo guardar", str(e), parent=self)
            return
        except Exception as e:
            messagebox.showerror("Error", f"{type(e).__name__}: {e}", parent=self)
            return
        messagebox.showinfo("Listo", aviso, parent=self)
        if self.al_terminar:
            self.al_terminar()
        self.destroy()


class TabLibros(ttk.Frame):
    def __init__(self, master):
        super().__init__(master)
        fila1 = ttk.Frame(self)
        fila1.pack(fill="x", padx=8, pady=(8, 2))
        ttk.Label(fila1, text="Búsqueda semántica:").pack(side="left")
        self.q = tk.StringVar()
        e = ttk.Entry(fila1, textvariable=self.q, width=50)
        e.pack(side="left", padx=4)
        e.bind("<Return>", lambda _: self.buscar())
        ttk.Button(fila1, text="Buscar", command=self.buscar).pack(side="left")

        fila2 = ttk.Frame(self)
        fila2.pack(fill="x", padx=8, pady=2)
        self.f_genero, self.f_anio = tk.StringVar(), tk.StringVar()
        self.f_disp = tk.StringVar(value="Todos")
        ttk.Label(fila2, text="Género:").pack(side="left")
        self.cb_genero = ttk.Combobox(fila2, textvariable=self.f_genero, width=16)
        self.cb_genero.pack(side="left", padx=4)
        ttk.Label(fila2, text="Año:").pack(side="left")
        ttk.Entry(fila2, textvariable=self.f_anio, width=7).pack(side="left", padx=4)
        ttk.Label(fila2, text="Disponibilidad:").pack(side="left")
        ttk.Combobox(fila2, textvariable=self.f_disp, state="readonly", width=12,
                     values=["Todos", "Disponibles", "Prestados"]).pack(side="left", padx=4)
        ttk.Button(fila2, text="Mostrar catálogo / filtrar", command=self.catalogo).pack(side="left", padx=6)

        self.tree = crear_tabla(self, COLUMNAS)
        fila3 = ttk.Frame(self)
        fila3.pack(fill="x", padx=8, pady=(0, 8))
        for texto, cmd in (("Alta manual", self.alta), ("Cargar lote (CSV/JSON)", self.lote),
                           ("Editar seleccionado", self.editar), ("Borrar seleccionado", self.borrar),
                           ("Verificar sincronía", self.sincronia)):
            ttk.Button(fila3, text=texto, command=cmd).pack(side="left", padx=4)
        self.status = ttk.Label(self, text="")
        self.status.pack(fill="x", padx=8)
        self.refrescar_generos()

    def refrescar_generos(self):
        try:
            self.cb_genero["values"] = [""] + sl.generos()
        except Exception:
            pass

    def _mostrar(self, filas, texto):
        llenar(self.tree, filas, COLUMNAS)
        self.status.config(text=texto)

    def catalogo(self):
        disp = {"Todos": None, "Disponibles": True, "Prestados": False}[self.f_disp.get()]
        try:
            filas = sl.listar_libros(self.f_genero.get().strip() or None,
                                     self.f_anio.get().strip() or None, disp)
        except ValueError:
            messagebox.showerror("Filtro", "El año debe ser un número entero")
            return
        self._mostrar(filas, f"{len(filas)} libro(s) en el catálogo")

    def buscar(self):
        consulta = self.q.get().strip()
        if not consulta:
            messagebox.showinfo("Búsqueda", "Escribe qué tipo de libro buscas")
            return
        self.status.config(text="Buscando…")
        self.update_idletasks()
        try:
            filas = sl.buscar_semantico(consulta)
        except Exception as e:
            messagebox.showerror("Error", f"{type(e).__name__}: {e}")
            return
        self._mostrar(filas, f"{len(filas)} resultado(s) por similitud semántica")

    def _seleccionado(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Selecciona", "Primero busca y selecciona un libro de la tabla")
            return None
        return sel[0]

    def alta(self):
        FormLibro(self, al_terminar=self.refrescar_generos)

    def editar(self):
        id_ = self._seleccionado()
        if id_:
            libro = sl.obtener_libro(id_)
            FormLibro(self, libro, al_terminar=lambda: (self.refrescar_generos(), self.catalogo()))

    def borrar(self):
        id_ = self._seleccionado()
        if not id_ or not messagebox.askyesno("Borrar", f"¿Eliminar el libro {id_} de MongoDB y Chroma?"):
            return
        try:
            sl.borrar_libro(id_)
        except Exception as e:
            messagebox.showerror("No se pudo borrar", str(e))
            return
        self.tree.delete(id_)
        self.refrescar_generos()
        self.status.config(text=f"Libro {id_} eliminado de ambas bases")

    def lote(self):
        ruta = filedialog.askopenfilename(filetypes=[("CSV o JSON", "*.csv *.json")])
        if not ruta:
            return
        self.status.config(text="Cargando lote (calculando embeddings)…")
        self.update_idletasks()
        try:
            ok, errores = sl.cargar_lote(ruta)
        except Exception as e:
            messagebox.showerror("Error", f"{type(e).__name__}: {e}")
            return
        msg = f"{ok} libro(s) cargados en ambas bases."
        if errores:
            msg += f"\n\n{len(errores)} con error:\n" + "\n".join(errores[:10])
        messagebox.showinfo("Carga por lote", msg)
        self.refrescar_generos()
        self.catalogo()

    def sincronia(self):
        solo_m, solo_c = sl.verificar_sincronia()
        if not solo_m and not solo_c:
            messagebox.showinfo("Sincronía", "MongoDB y Chroma están sincronizadas.")
        else:
            messagebox.showwarning("Sincronía",
                                   f"Solo en MongoDB: {solo_m}\nSolo en Chroma: {solo_c}")
