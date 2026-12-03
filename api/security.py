import os
import time
import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from database import get_db  # carrega o .env

SECRET = os.environ["JWT_SECRET"]
ALGORITMO = "HS256"
DURACAO_SEGUNDOS = 60 * 60 * 24 * 7  # a sessão vale 7 dias
bearer = HTTPBearer(auto_error=False)

CAMPOS_USUARIO = ("id_usuario, nome, email, sexo, altura_cm, data_nascimento, "
                  "meta_kcal_dia, meta_peso_kg, tema, cor_fundo")


def hash_senha(senha: str) -> str:
    return bcrypt.hashpw(senha.encode(), bcrypt.gensalt()).decode()


def confere_senha(senha: str, hash_: str) -> bool:
    return bcrypt.checkpw(senha.encode(), hash_.encode())


def criar_token(id_usuario: int) -> str:
    payload = {"sub": str(id_usuario), "exp": int(time.time()) + DURACAO_SEGUNDOS}
    return jwt.encode(payload, SECRET, algorithm=ALGORITMO)


def usuario_atual(cred: HTTPAuthorizationCredentials = Depends(bearer), db=Depends(get_db)):
    """Descobre quem está logado pelo token. Toda rota de dados usa isto e
    filtra por user['id_usuario'] (RN08)."""
    erro = HTTPException(401, "Sessão inválida ou expirada.")
    if cred is None:
        raise erro
    try:
        uid = int(jwt.decode(cred.credentials, SECRET, algorithms=[ALGORITMO])["sub"])
    except Exception:
        raise erro
    with db.cursor() as cur:
        cur.execute(f"SELECT {CAMPOS_USUARIO} FROM usuario WHERE id_usuario = %s", (uid,))
        user = cur.fetchone()
    if not user:
        raise erro
    return user
