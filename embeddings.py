"""Modelo de embeddings: intfloat/multilingual-e5-small (512 tokens, multilingue).

E5 exige prefijos: 'passage: ' para documentos y 'query: ' para consultas.
"""
import threading

import config

_modelo = None
_candado = threading.Lock()


def modelo():
    global _modelo
    with _candado:  # evita que dos hilos carguen el modelo a la vez
        if _modelo is None:
            from sentence_transformers import SentenceTransformer
            _modelo = SentenceTransformer(config.EMBED_MODEL)
            _modelo.max_seq_length = 512
    return _modelo


def vectorizar_pasajes(textos):
    return modelo().encode(["passage: " + t for t in textos],
                           normalize_embeddings=True).tolist()


def vectorizar_consulta(consulta):
    return modelo().encode(["query: " + consulta],
                           normalize_embeddings=True)[0].tolist()
