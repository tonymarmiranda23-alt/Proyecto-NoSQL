# Administrador de biblioteca — MongoDB + Chroma

Aplicación de escritorio (tkinter/ttk) que administra el catálogo y los préstamos
de una biblioteca con **búsqueda semántica**.

| Base | Qué guarda |
|------|------------|
| **MongoDB** (documental) | Ficha completa de cada libro, personas (datos personales **cifrados**) y préstamos. |
| **Chroma** (vectorial) | Solo la sinopsis de cada libro (texto + vector) y el `id` que la liga con MongoDB. |

Flujo de búsqueda: consulta → Chroma devuelve ids ordenados por parecido → MongoDB devuelve las fichas de esos ids.

## Requisitos
- Python 3.10+
- Docker (recomendado) **o** un MongoDB 5+ local configurado como replica set
- ~500 MB libres la primera vez (descarga del modelo de embeddings)

## Instalación
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows   (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
```

## MongoDB como replica set (obligatorio para las transacciones)

**Opción A — Docker (la más simple):**
```bash
docker compose up -d
```
El healthcheck ejecuta `rs.initiate()` solo. Espera ~15 s y verifica con:
```bash
docker exec biblioteca-mongo mongosh --quiet --eval "rs.status().ok"
```
(debe imprimir `1`).

**Opción B — MongoDB instalado en Windows:**
1. En `mongod.cfg` agrega:
   ```yaml
   replication:
     replSetName: rs0
   ```
2. Reinicia el servicio *MongoDB Server*.
3. En `mongosh`: `rs.initiate()`

La app se conecta con `mongodb://localhost:27017/?replicaSet=rs0`
(cámbialo con la variable de entorno `MONGO_URI` si hace falta).
Si Mongo no es replica set, la app lo detecta al arrancar y lo avisa.

## Ejecución
```bash
python main.py                         # interfaz gráfica
python cargar_lote.py libros_lote.csv  # carga por lote desde terminal (opcional)
python explain_indices.py              # evidencia de índices con explain()
python explain_indices.py --masivo     # igual, pero con 50,000 documentos sintéticos
```
Al arrancar, la app crea las colecciones con `$jsonSchema` y los índices.
La primera búsqueda tarda más porque descarga/carga el modelo.

## Cifrado (LFPDPPP)
- Cifrado **a nivel de campo** con Fernet (AES-128-CBC + HMAC-SHA256, autenticado) de la biblioteca `cryptography`.
- Se cifran nombre, apellidos, fecha de nacimiento, género, correo, teléfono y domicilio.
- La clave **no** vive en MongoDB: se toma de la variable `BIBLIO_KEY` o del archivo `secret.key` (se genera solo la primera vez; **respáldalo y no lo subas a git**: sin él no se pueden descifrar los datos).
- El correo único se busca con un *índice ciego* (HMAC-SHA256), sin guardar el correo en claro.
- El aviso de privacidad se muestra antes de capturar datos; texto editable en `config.py` (completa los datos entre corchetes).

## Decisiones de diseño
- **Embeddings:** `intfloat/multilingual-e5-small` — 512 tokens de contexto (el modelo típico de clase corta alrededor de 128), multilingüe, ~118 M de parámetros: corre en CPU con 8 GB de RAM. Usa prefijos `passage:` / `query:`.
- **Sincronía:** cada alta/edición/borrado escribe en ambas bases; si la segunda falla, se compensa deshaciendo la primera. El botón *Verificar sincronía* compara los ids de ambas.
- **Sinopsis:** vive solo en Chroma (como documento + vector); para editarla la app la lee de ahí. Si cambia la sinopsis se recalcula el vector; si solo cambian metadatos, no.
- **Préstamos:** máximo 3 libros activos por persona (contando préstamos anteriores no devueltos). Marcar libros y registrar el préstamo ocurren en una transacción.
- **Borrado:** no se permite borrar un libro prestado.
- **Validación en dos capas:** la interfaz y `$jsonSchema`. Como los datos personales están cifrados, el formato (correo, teléfono, CP) se valida en la app antes de cifrar; la base exige tipos, listas cerradas, estructura y `acepta_aviso_privacidad = true`.

## Índices
| Índice | Consulta que acelera |
|--------|----------------------|
| `libros.id` (único) | Traer fichas desde los ids de Chroma (`$in`) |
| `libros.(genero, anio)` | Filtro del catálogo |
| `libros.disponible` | Listar libros prestables |
| `prestamos.(persona_id, estado)` | Límite de 3, devoluciones, `$lookup` de préstamos activos |
| `personas.correo_idx` (único) | Evitar correos duplicados |

## Estructura
```
main.py  ui_libros.py  ui_personas.py  ui_prestamos.py  ui_comun.py   # interfaz
servicios_libros.py  servicios_personas.py  servicios_prestamos.py     # lógica
mongo_db.py  chroma_db.py  embeddings.py  seguridad.py  validaciones.py  config.py
cargar_lote.py  explain_indices.py  libros_lote.csv  docker-compose.yml
```
Los ISBN, páginas y calificaciones de `libros_lote.csv` son de ejemplo para la demostración.
