"""Chroma: guarda SOLO la sinopsis (texto + vector) y el id que liga con MongoDB."""
import chromadb
import config
import embeddings

_col = None


def coleccion():
    global _col
    if _col is None:
        cliente = chromadb.PersistentClient(path=config.CHROMA_PATH)
        _col = cliente.get_or_create_collection(
            config.CHROMA_COLECCION, metadata={"hnsw:space": "cosine"})
    return _col


def guardar(id_, sinopsis):
    """Alta o recálculo del vector (upsert)."""
    vec = embeddings.vectorizar_pasajes([sinopsis])[0]
    coleccion().upsert(ids=[id_], embeddings=[vec],
                       documents=[sinopsis], metadatas=[{"id": id_}])


def obtener_sinopsis(id_):
    r = coleccion().get(ids=[id_], include=["documents"])
    return r["documents"][0] if r["ids"] else ""


def borrar(id_):
    coleccion().delete(ids=[id_])


def buscar(consulta, n=10):
    """Devuelve [(id, distancia_coseno)] ordenado por parecido."""
    total = coleccion().count()
    if total == 0:
        return []
    r = coleccion().query(
        query_embeddings=[embeddings.vectorizar_consulta(consulta)],
        n_results=min(n, total), include=["distances"])
    return list(zip(r["ids"][0], r["distances"][0]))


def todos_los_ids():
    return set(coleccion().get(include=[])["ids"])
