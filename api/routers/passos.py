from typing import Literal
from fastapi import APIRouter, Depends, Query
import calculos
from database import get_db
from models import PassoIn
from security import usuario_atual
from utils import exigir_dono, hoje

router = APIRouter(prefix="/passos", tags=["passos"])

# RN09: o histórico é uma soma dos registros, calculada na hora (semana começa na segunda)
CHAVES = {
    "dia": "DATE(data_registro)",
    "semana": "DATE_SUB(data_registro, INTERVAL WEEKDAY(data_registro) DAY)",
    "mes": "DATE_FORMAT(data_registro, '%Y-%m')",
    "ano": "YEAR(data_registro)",
}
LIMITES = {"dia": 14, "semana": 12, "mes": 12, "ano": 5}


@router.get("")
def listar(limite: int = Query(8, ge=1, le=50), user=Depends(usuario_atual), db=Depends(get_db)):
    with db.cursor() as cur:
        cur.execute(
            "SELECT id_passos, quantidade, data_registro, duracao_min FROM registro_passos "
            "WHERE id_usuario = %s ORDER BY data_registro DESC, id_passos DESC LIMIT %s",
            (user["id_usuario"], limite))
        return cur.fetchall()


@router.get("/historico")
def historico(periodo: Literal["dia", "semana", "mes", "ano"] = "semana",
              user=Depends(usuario_atual), db=Depends(get_db)):
    chave = CHAVES[periodo]  # vem de um dicionário fixo, nunca do usuário
    with db.cursor() as cur:
        cur.execute(
            f"SELECT {chave} AS chave, SUM(quantidade) AS passos, "
            f"SUM(COALESCE(duracao_min, quantidade / 100)) AS tempo "
            f"FROM registro_passos WHERE id_usuario = %s GROUP BY chave ORDER BY chave DESC LIMIT %s",
            (user["id_usuario"], LIMITES[periodo]))
        linhas = cur.fetchall()
    return [{"chave": str(l["chave"]), "passos": int(l["passos"]),
             "tempo_min": round(float(l["tempo"]), 1),
             "distancia_km": round(calculos.distancia_km(int(l["passos"]), user["altura_cm"]), 2)}
            for l in linhas]


@router.post("", status_code=201)
def criar(d: PassoIn, user=Depends(usuario_atual), db=Depends(get_db)):
    with db.cursor() as cur:
        cur.execute("INSERT INTO registro_passos (id_usuario, quantidade, data_registro, duracao_min) "
                    "VALUES (%s, %s, %s, %s)", (user["id_usuario"], d.quantidade, d.data or hoje(), d.duracao_min))
        novo = cur.lastrowid
    db.commit()
    return {"id_passos": novo}


@router.put("/{id_passos}")
def editar(id_passos: int, d: PassoIn, user=Depends(usuario_atual), db=Depends(get_db)):
    with db.cursor() as cur:
        exigir_dono(cur, "registro_passos", "id_passos", id_passos, user["id_usuario"])
        cur.execute("UPDATE registro_passos SET quantidade = %s, data_registro = %s, duracao_min = %s "
                    "WHERE id_passos = %s", (d.quantidade, d.data or hoje(), d.duracao_min, id_passos))
    db.commit()
    return {"mensagem": "Registro atualizado."}


@router.delete("/{id_passos}")
def excluir(id_passos: int, user=Depends(usuario_atual), db=Depends(get_db)):
    with db.cursor() as cur:
        exigir_dono(cur, "registro_passos", "id_passos", id_passos, user["id_usuario"])
        cur.execute("DELETE FROM registro_passos WHERE id_passos = %s", (id_passos,))
    db.commit()
    return {"mensagem": "Registro excluído."}
