import hashlib
import os
import secrets
from datetime import timedelta
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pymysql.err import MySQLError
from database import get_db
from email_envio import enviar_recuperacao
from models import Cadastro, Login, Recuperar, Redefinir
from security import confere_senha, criar_token, hash_senha
from utils import agora, hoje

router = APIRouter(prefix="/auth", tags=["conta"])
DUPLICADO = 1062  # código do MySQL para valor único repetido


def _hash_codigo(codigo: str) -> str:
    return hashlib.sha256(codigo.encode()).hexdigest()


@router.post("/cadastro", status_code=201)
def cadastro(d: Cadastro, db=Depends(get_db)):
    """RF01 e RF04. Conta, dados e primeiro peso são gravados juntos (RN15)."""
    try:
        with db.cursor() as cur:
            cur.execute(
                "INSERT INTO usuario (nome, email, senha_hash, sexo, altura_cm, data_nascimento) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (d.nome, d.email.lower(), hash_senha(d.senha), d.sexo, d.altura_cm, d.data_nascimento))
            uid = cur.lastrowid
            if d.peso_kg is not None:  # RN03: o peso do cadastro vira o 1º registro do histórico
                cur.execute("INSERT INTO registro_peso (id_usuario, peso_kg, data_registro) VALUES (%s, %s, %s)",
                            (uid, d.peso_kg, hoje()))
        db.commit()
    except MySQLError as e:
        db.rollback()
        if e.args and e.args[0] == DUPLICADO:
            raise HTTPException(409, "Este e-mail já está cadastrado.")
        raise HTTPException(400, "Não foi possível criar a conta. Nada foi salvo.")
    return {"token": criar_token(uid)}


@router.post("/login")
def login(d: Login, db=Depends(get_db)):
    with db.cursor() as cur:
        cur.execute("SELECT id_usuario, senha_hash FROM usuario WHERE email = %s", (d.email.lower(),))
        u = cur.fetchone()
    # RN16: mesma mensagem para e-mail inexistente e senha errada
    if not u or not confere_senha(d.senha, u["senha_hash"]):
        raise HTTPException(401, "E-mail ou senha incorretos.")
    return {"token": criar_token(u["id_usuario"])}


@router.post("/recuperar")
def recuperar(d: Recuperar, tarefas: BackgroundTasks, db=Depends(get_db)):
    """RF03 e RN13: a resposta é sempre a mesma, exista o e-mail ou não."""
    resposta = {"mensagem": "Se o e-mail estiver cadastrado, enviamos um link para redefinir a senha."}
    with db.cursor() as cur:
        cur.execute("SELECT id_usuario, nome FROM usuario WHERE email = %s", (d.email.lower(),))
        u = cur.fetchone()
        if not u:
            return resposta
        codigo = secrets.token_urlsafe(32)
        cur.execute("UPDATE recuperacao_senha SET usado_em = %s WHERE id_usuario = %s AND usado_em IS NULL",
                    (agora(), u["id_usuario"]))  # só o link mais novo vale
        cur.execute("INSERT INTO recuperacao_senha (id_usuario, codigo_hash, expira_em) VALUES (%s, %s, %s)",
                    (u["id_usuario"], _hash_codigo(codigo), agora() + timedelta(minutes=30)))
    db.commit()
    base = os.getenv("FRONTEND_URL", "http://127.0.0.1:5500/frontend")
    tarefas.add_task(enviar_recuperacao, d.email.lower(), u["nome"], f"{base}/recuperar-senha.html?codigo={codigo}")
    return resposta


@router.post("/redefinir")
def redefinir(d: Redefinir, db=Depends(get_db)):
    with db.cursor() as cur:
        cur.execute(
            "SELECT id_recuperacao, id_usuario FROM recuperacao_senha "
            "WHERE codigo_hash = %s AND usado_em IS NULL AND expira_em > %s",
            (_hash_codigo(d.codigo), agora()))
        r = cur.fetchone()
        if not r:
            raise HTTPException(400, "Link inválido, expirado ou já usado. Peça um novo.")
        cur.execute("UPDATE usuario SET senha_hash = %s WHERE id_usuario = %s",
                    (hash_senha(d.nova_senha), r["id_usuario"]))
        cur.execute("UPDATE recuperacao_senha SET usado_em = %s WHERE id_recuperacao = %s",
                    (agora(), r["id_recuperacao"]))
    db.commit()
    return {"mensagem": "Senha atualizada. Já pode entrar."}
