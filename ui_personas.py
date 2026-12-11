import tkinter as tk
from tkinter import messagebox, ttk

import config
import servicios_personas as sp
from ui_comun import crear_tabla, llenar


def mostrar_aviso(master):
    """Muestra el aviso de privacidad. Devuelve True solo si el usuario acepta."""
    ventana = tk.Toplevel(master)
    ventana.title("Aviso de privacidad")
    resultado = tk.BooleanVar(value=False)
    texto = tk.Text(ventana, width=80, height=22, wrap="word")
    texto.insert("1.0", config.AVISO_PRIVACIDAD)
    texto.config(state="disabled")
    texto.pack(padx=10, pady=10)
    marco = ttk.Frame(ventana)
    marco.pack(pady=(0, 10))

    def decidir(valor):
        resultado.set(valor)
        ventana.destroy()

    ttk.Button(marco, text="Acepto", command=lambda: decidir(True)).pack(side="left", padx=8)
    ttk.Button(marco, text="No acepto", command=lambda: decidir(False)).pack(side="left", padx=8)
    ventana.protocol("WM_DELETE_WINDOW", lambda: decidir(False))
    ventana.grab_set()
    master.wait_window(ventana)
    return resultado.get()


class FormPersona(tk.Toplevel):
    TEXTO = ["nombre", "apellido_paterno", "apellido_materno", "fecha_nacimiento",
             "correo", "telefono", "calle_numero", "colonia", "ciudad", "codigo_postal"]
    LISTAS = {"genero": config.GENEROS_PERSONA, "estado": config.ESTADOS,
              "ocupacion": config.OCUPACIONES, "tipo_usuario": config.TIPOS_USUARIO}
    ORDEN = ["nombre", "apellido_paterno", "apellido_materno", "fecha_nacimiento", "genero",
             "correo", "telefono", "calle_numero", "colonia", "ciudad", "estado",
             "codigo_postal", "ocupacion", "tipo_usuario"]

    def __init__(self, master, persona=None, al_terminar=None):
        super().__init__(master)
        self.title("Editar persona" if persona else "Alta de persona")
        self.persona, self.al_terminar, self.vars = persona, al_terminar, {}
        for i, c in enumerate(self.ORDEN):
            etiqueta = c + (" (YYYY-MM-DD)" if c == "fecha_nacimiento" else "")
            ttk.Label(self, text=etiqueta).grid(row=i, column=0, sticky="e", padx=6, pady=2)
            v = tk.StringVar(value=str(persona.get(c, "")) if persona else "")
            self.vars[c] = v
            if c in self.LISTAS:
                w = ttk.Combobox(self, textvariable=v, values=self.LISTAS[c],
                                 state="readonly", width=37)
            else:
                w = ttk.Entry(self, textvariable=v, width=40)
            w.grid(row=i, column=1, padx=6, pady=2)
        self.acepta = tk.BooleanVar(value=True)  # ya aceptó el aviso para llegar aquí
        ttk.Checkbutton(self, text="Acepta el aviso de privacidad",
                        variable=self.acepta).grid(row=len(self.ORDEN), column=1, sticky="w", padx=6)
        b = ttk.Frame(self)
        b.grid(row=len(self.ORDEN) + 1, column=0, columnspan=2, pady=8)
        ttk.Button(b, text="Guardar", command=self.guardar).pack(side="left", padx=6)
        ttk.Button(b, text="Cancelar", command=self.destroy).pack(side="left", padx=6)
        self.grab_set()

    def guardar(self):
        datos = {c: v.get() for c, v in self.vars.items()}
        datos["acepta_aviso_privacidad"] = self.acepta.get()
        try:
            if self.persona:
                sp.actualizar_persona(self.persona["id"], datos)
            else:
                sp.alta_persona(datos)
        except ValueError as e:
            messagebox.showerror("No se pudo guardar", str(e), parent=self)
            return
        except Exception as e:
            messagebox.showerror("Error", f"{type(e).__name__}: {e}", parent=self)
            return
        messagebox.showinfo("Listo", "Persona guardada (datos personales cifrados).", parent=self)
        if self.al_terminar:
            self.al_terminar()
        self.destroy()


COLUMNAS = [("id", 90), ("nombre", 220), ("correo", 200), ("telefono", 90),
            ("tipo_usuario", 90), ("ocupacion", 90), ("libros_activos", 160)]


class TabPersonas(ttk.Frame):
    def __init__(self, master):
        super().__init__(master)
        barra = ttk.Frame(self)
        barra.pack(fill="x", padx=8, pady=8)
        for texto, cmd in (("Nueva persona", self.alta), ("Editar seleccionada", self.editar),
                           ("Ver catálogo de personas", self.ver_todas),
                           ("Personas con préstamos activos", self.ver_activos)):
            ttk.Button(barra, text=texto, command=cmd).pack(side="left", padx=4)
        self.tree = crear_tabla(self, COLUMNAS)
        self.status = ttk.Label(self, text="")
        self.status.pack(fill="x", padx=8)

    def _mostrar(self, personas, texto):
        filas = []
        for p in personas:
            f = dict(p)
            f["nombre"] = sp.nombre_completo(p)
            f["libros_activos"] = ", ".join(p.get("libros_activos", []))
            filas.append(f)
        llenar(self.tree, filas, COLUMNAS)
        self.status.config(text=texto)

    def ver_todas(self):
        ps = sp.listar_personas()
        self._mostrar(ps, f"{len(ps)} persona(s) registradas")

    def ver_activos(self):
        ps = sp.personas_con_prestamos_activos()
        self._mostrar(ps, f"{len(ps)} persona(s) con préstamos activos ($lookup)")

    def alta(self):
        if mostrar_aviso(self):  # el aviso va ANTES de capturar cualquier dato
            FormPersona(self, al_terminar=self.ver_todas)
        else:
            messagebox.showinfo("Aviso", "Sin aceptar el aviso de privacidad no se pueden capturar datos.")

    def editar(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Selecciona", "Selecciona una persona de la tabla")
            return
        FormPersona(self, sp.obtener_persona(sel[0]), al_terminar=self.ver_todas)
