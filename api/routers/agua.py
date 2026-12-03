from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends
from database import get_db
from models import AguaIn
from security import usuario_atual
from utils import exigir_dono, hoje, momento

router = APIRouter(prefix="/agua", tags=["agua"])


@router.get("")
def do_dia(data: Optional[date] = None, user=Depends(usuario_atual), db=Depends(get_db)):
    dia = data or hoje()
    with db.cursor() as cur:
        cur.execute("SELECT id_agua, quantidade_ml, data_hora FROM registro_agua "
                    "WHERE id_usuario = %s AND DATE(data_hora) = %s ORDER BY data_hora", (user["id_usuario"], dia))
        itens = cur.fetchall()
    return {"data": dia, "total_ml": sum(i["quantidade_ml"] for i in itens), "registros": itens}


@router.post("", status_code=201)
def criar(d: AguaIn, user=Depends(usuario_atual), db=Depends(get_db)):
    with db.cursor() as cur:
        cur.execute("INSERT INTO registro_agua (id_usuario, quantidade_ml, data_hora) VALUES (%s, %s, %s)",
                    (user["id_usuario"], d.quantidade_ml, momento(d.data)))
        novo = cur.lastrowid
    db.commit()
    return {"id_agua": novo}


@router.put("/{id_agua}")
def editar(id_agua: int, d: AguaIn, user=Depends(usuario_atual), db=Depends(get_db)):
    with db.cursor() as cur:
        exigir_dono(cur, "registro_agua", "id_agua", id_agua, user["id_usuario"])
        cur.execute("UPDATE registro_agua SET quantidade_ml = %s, data_hora = %s WHERE id_agua = %s",
                    (d.quantidade_ml, momento(d.data), id_agua))
    db.commit()
    return {"mensagem": "Registro atualizado."}


@router.delete("/{id_agua}")
def excluir(id_agua: int, user=Depends(usuario_atual), db=Depends(get_db)):
    with db.cursor() as cur:
        exigir_dono(cur, "registro_agua", "id_agua", id_agua, user["id_usuario"])
        cur.execute("DELETE FROM registro_agua WHERE id_agua = %s", (id_agua,))
    db.commit()
    return {"mensagem": "Registro excluído."}
