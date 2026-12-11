"""Cifrado a nivel de campo (LFPDPPP).

- Fernet (biblioteca `cryptography`): AES-128-CBC + HMAC-SHA256. Es cifrado
  autenticado: si alguien altera el dato en la base, el descifrado falla.
- La clave NO se guarda en MongoDB: variable de entorno BIBLIO_KEY o archivo
  secret.key (excluido del repositorio).
- Índice ciego: HMAC-SHA256 del correo, para poder buscar/evitar duplicados
  sin guardar el correo en claro.
"""
import hashlib
import hmac
import os

from cryptography.fernet import Fernet, InvalidToken

import config


def _clave():
    k = os.environ.get("BIBLIO_KEY")
    if k:
        return k.encode()
    if os.path.exists(config.KEY_FILE):
        with open(config.KEY_FILE, "rb") as f:
            return f.read().strip()
    k = Fernet.generate_key()
    with open(config.KEY_FILE, "wb") as f:
        f.write(k)
    return k


_KEY = _clave()
_FERNET = Fernet(_KEY)
_KEY_IDX = hashlib.sha256(b"indice-ciego:" + _KEY).digest()


def cifrar(texto: str) -> str:
    return _FERNET.encrypt(texto.encode("utf-8")).decode("ascii")


def descifrar(token: str) -> str:
    try:
        return _FERNET.decrypt(token.encode("ascii")).decode("utf-8")
    except InvalidToken:
        return "<no se pudo descifrar>"


def indice_ciego(valor: str) -> str:
    v = valor.strip().lower().encode("utf-8")
    return hmac.new(_KEY_IDX, v, hashlib.sha256).hexdigest()
