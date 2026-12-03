from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from database import get_db
from models import RefeicaoIn
from security import usuario_atual
from utils import exigir_dono, hoje, momento

router = APIRouter(prefix="/refeicoes", tags=["refeicoes"])


def _alimento_valido(cur, id_alimento, uid):
    """RN22: o alimento precisa existir, estar ativo e ser da base comum ou do próprio usuário."""
    cur.execute("SELECT 1 FROM alimento WHERE id_alimento = %s AND ativo = 1 "
                "AND (fonte <> 'usuario' OR id_usuario = %s)", (id_alimento, uid))
    if not cur.fetchone():
        raise HTTPException(404, "Alimento não encontrado.")


@router.get("")
def do_dia(data: Optional[date] = None, user=Depends(usuario_atual), db=Depends(get_db)):
    dia = data or hoje()
    with db.cursor() as cur:
        cur.execute(
            "SELECT ra.id_registro, ra.id_alimento, a.nome, ra.quantidade_g, ra.refeicao, ra.data_hora, "
            "ROUND(ra.quantidade_g * a.kcal_100g / 100, 0) AS kcal "
            "FROM registro_alimentar ra JOIN alimento a ON a.id_alimento = ra.id_alimento "
            "WHERE ra.id_usuario = %s AND DATE(ra.data_hora) = %s ORDER BY ra.data_hora", (user["id_usuario"], dia))
        itens = cur.fetchall()
    for i in itens:
        i["quantidade_g"], i["kcal"] = float(i["quantidade_g"]), float(i["kcal"])
    return {"data": dia, "total_kcal": sum(i["kcal"] for i in itens), "registros": itens}


@router.post("", status_code=201)
def criar(d: RefeicaoIn, user=Depends(usuario_atual), db=Depends(get_db)):
    with db.cursor() as cur:
        _alimento_valido(cur, d.id_alimento, user["id_usuario"])
        cur.execute("INSERT INTO registro_alimentar (id_usuario, id_alimento, quantidade_g, refeicao, data_hora) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    (user["id_usuario"], d.id_alimento, d.quantidade_g, d.refeicao, momento(d.data)))
        novo = cur.lastrowid
    db.commit()
    return {"id_registro": novo}


@router.put("/{id_registro}")
def editar(id_registro: int, d: RefeicaoIn, user=Depends(usuario_atual), db=Depends(get_db)):
    with db.cursor() as cur:
        exigir_dono(cur, "registro_alimentar", "id_registro", id_registro, user["id_usuario"])
        _alimento_valido(cur, d.id_alimento, user["id_usuario"])
        cur.execute("UPDATE registro_alimentar SET id_alimento = %s, quantidade_g = %s, refeicao = %s, "
                    "data_hora = %s WHERE id_registro = %s",
                    (d.id_alimento, d.quantidade_g, d.refeicao, momento(d.data), id_registro))
    db.commit()
    return {"mensagem": "Registro atualizado."}


@router.delete("/{id_registro}")
def excluir(id_registro: int, user=Depends(usuario_atual), db=Depends(get_db)):
    with db.cursor() as cur:
        exigir_dono(cur, "registro_alimentar", "id_registro", id_registro, user["id_usuario"])
        cur.execute("DELETE FROM registro_alimentar WHERE id_registro = %s", (id_registro,))
    db.commit()
    return {"mensagem": "Registro excluído."}
