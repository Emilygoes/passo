from fastapi import APIRouter, Depends, HTTPException
from pymysql.err import MySQLError
from database import get_db
from models import ExcluirConta, PerfilUpdate, TrocaSenha
from security import CAMPOS_USUARIO, confere_senha, hash_senha, usuario_atual
from utils import hoje, peso_em

router = APIRouter(prefix="/perfil", tags=["perfil"])
OBRIGATORIOS = ("nome", "email", "tema", "cor_fundo")  # não aceitam null


def _completo(cur, uid):
    cur.execute(f"SELECT {CAMPOS_USUARIO} FROM usuario WHERE id_usuario = %s", (uid,))
    u = cur.fetchone()
    u["peso_kg"] = peso_em(cur, uid, hoje())  # peso atual vem do histórico
    return u


@router.get("")
def ver(user=Depends(usuario_atual), db=Depends(get_db)):
    with db.cursor() as cur:
        return _completo(cur, user["id_usuario"])


@router.put("")
def editar(d: PerfilUpdate, user=Depends(usuario_atual), db=Depends(get_db)):
    campos = d.model_dump(exclude_unset=True)
    for k in OBRIGATORIOS:
        if k in campos and campos[k] is None:
            del campos[k]
    if "email" in campos:
        campos["email"] = campos["email"].lower()
    uid = user["id_usuario"]
    with db.cursor() as cur:
        if campos:
            # os nomes das colunas vêm do modelo (lista fixa), nunca do usuário
            sets = ", ".join(f"{c} = %s" for c in campos)
            try:
                cur.execute(f"UPDATE usuario SET {sets} WHERE id_usuario = %s", (*campos.values(), uid))
            except MySQLError as e:
                db.rollback()
                if e.args and e.args[0] == 1062:
                    raise HTTPException(409, "Este e-mail já está em uso.")
                raise HTTPException(400, "Dados inválidos.")
            db.commit()
        return _completo(cur, uid)


@router.put("/senha")
def trocar_senha(d: TrocaSenha, user=Depends(usuario_atual), db=Depends(get_db)):
    with db.cursor() as cur:
        cur.execute("SELECT senha_hash FROM usuario WHERE id_usuario = %s", (user["id_usuario"],))
        if not confere_senha(d.senha_atual, cur.fetchone()["senha_hash"]):
            raise HTTPException(400, "A senha atual está incorreta.")
        cur.execute("UPDATE usuario SET senha_hash = %s WHERE id_usuario = %s",
                    (hash_senha(d.nova_senha), user["id_usuario"]))
    db.commit()
    return {"mensagem": "Senha alterada."}


@router.delete("")
def excluir_conta(d: ExcluirConta, user=Depends(usuario_atual), db=Depends(get_db)):
    """RN14 e RN15: confirma a senha e apaga tudo numa única operação.
    Primeiro os registros alimentares, para o RESTRICT do banco não atrapalhar."""
    uid = user["id_usuario"]
    with db.cursor() as cur:
        cur.execute("SELECT senha_hash FROM usuario WHERE id_usuario = %s", (uid,))
        if not confere_senha(d.senha, cur.fetchone()["senha_hash"]):
            raise HTTPException(400, "Senha incorreta. A conta não foi excluída.")
        cur.execute("DELETE FROM registro_alimentar WHERE id_usuario = %s", (uid,))
        cur.execute("DELETE FROM usuario WHERE id_usuario = %s", (uid,))
    db.commit()
    return {"mensagem": "Conta excluída."}
