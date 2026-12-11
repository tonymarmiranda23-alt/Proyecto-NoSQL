"""Configuración central del proyecto."""
import os

BASE = os.path.dirname(os.path.abspath(__file__))

# --- MongoDB (debe ser replica set para soportar transacciones) ---
MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/?replicaSet=rs0")
DB_NAME = "biblioteca"

# --- Chroma ---
CHROMA_PATH = os.path.join(BASE, "chroma_data")
CHROMA_COLECCION = "sinopsis_libros"

# --- Embeddings ---
EMBED_MODEL = "intfloat/multilingual-e5-small"

# --- Cifrado: la clave vive FUERA de la base de datos ---
KEY_FILE = os.path.join(BASE, "secret.key")

# --- Reglas de negocio ---
MAX_LIBROS_PRESTAMO = 3
DIAS_PRESTAMO = 14

PASTAS = ["blanda", "dura", "digital"]
GENEROS_PERSONA = ["femenino", "masculino", "no binario", "prefiero no decir"]
OCUPACIONES = ["estudiante", "docente", "empleado", "otro"]
TIPOS_USUARIO = ["alumno", "profesor", "externo"]
ESTADOS = [
    "Aguascalientes", "Baja California", "Baja California Sur", "Campeche",
    "Chiapas", "Chihuahua", "Ciudad de México", "Coahuila", "Colima",
    "Durango", "Guanajuato", "Guerrero", "Hidalgo", "Jalisco", "México",
    "Michoacán", "Morelos", "Nayarit", "Nuevo León", "Oaxaca", "Puebla",
    "Querétaro", "Quintana Roo", "San Luis Potosí", "Sinaloa", "Sonora",
    "Tabasco", "Tamaulipas", "Tlaxcala", "Veracruz", "Yucatán", "Zacatecas",
]

AVISO_PRIVACIDAD = """AVISO DE PRIVACIDAD

[Nombre de la institución / biblioteca], con domicilio en [domicilio], es responsable del tratamiento de sus datos personales, conforme a la Ley Federal de Protección de Datos Personales en Posesión de los Particulares (LFPDPPP).

Datos que se recaban: nombre completo, fecha de nacimiento, género, correo electrónico, teléfono, domicilio, ocupación y tipo de usuario.

Finalidades: (1) identificar al usuario, (2) registrar y dar seguimiento a préstamos de libros, (3) contactarlo por retrasos o avisos del servicio.

Protección: los datos personales se almacenan cifrados (AES con autenticación) y no se transfieren a terceros.

Derechos ARCO: usted puede solicitar el Acceso, Rectificación, Cancelación u Oposición al tratamiento de sus datos escribiendo a [correo de contacto].

Al marcar "Acepto" otorga su consentimiento para el tratamiento descrito. Sin este consentimiento no es posible registrarlo como usuario."""
