from fastapi import APIRouter, Depends, HTTPException, Query
import openfoodfacts
from database import get_db
from models import AlimentoExterno, AlimentoIn
from security import usuario_atual

router = APIRouter(prefix="/alimentos", tags=["alimentos"])
COLUNAS = "id_alimento, nome, fonte, kcal_100g, proteina_100g, carboidrato_100g, gordura_100g"


def _num(v):
    return float(v) if v is not None else None


def _limpo(a):
    return {**a, **{k: _num(a[k]) for k in ("kcal_100g", "proteina_100g", "carboidrato_100g", "gordura_100g")}}


@router.get("/buscar")
def buscar(q: str = Query(..., min_length=2, max_length=100), user=Depends(usuario_atual), db=Depends(get_db)):
    """RF11 e RN23: base própria primeiro; se houver poucos resultados, tenta a API externa.
    Se ela falhar, a pessoa é avisada e pode cadastrar o alimento à mão."""
    uid = user["id_usuario"]
    padrao = "%" + q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    with db.cursor() as cur:
        cur.execute(f"SELECT {COLUNAS} FROM alimento WHERE ativo = 1 AND nome LIKE %s "
                    "AND (fonte <> 'usuario' OR id_usuario = %s) "
                    "ORDER BY (fonte = 'usuario') DESC, nome LIMIT 15", (padrao, uid))
        locais = [_limpo(a) for a in cur.fetchall()]
        cur.execute("SELECT id_externo FROM alimento WHERE fonte = 'openfoodfacts'")
        ja_copiados = {r["id_externo"] for r in cur.fetchall()}
    resultados, aviso = list(locais), None
    if len(locais) < 5:
        try:
            for item in openfoodfacts.buscar(q.strip()):
                if item["id_externo"] not in ja_copiados:
                    resultados.append({**item, "externo": True})
        except Exception:
            aviso = "A busca externa está indisponível agora. Use os alimentos da lista ou cadastre o seu."
    if not resultados and not aviso:
        aviso = "Nenhum alimento encontrado. Você pode cadastrá-lo manualmente."
    return {"resultados": resultados[:20], "aviso": aviso}


@router.post("", status_code=201)
def cadastrar_proprio(d: AlimentoIn, user=Depends(usuario_atual), db=Depends(get_db)):
    with db.cursor() as cur:
        cur.execute("INSERT INTO alimento (nome, fonte, kcal_100g, proteina_100g, carboidrato_100g, "
                    "gordura_100g, id_usuario) VALUES (%s, 'usuario', %s, %s, %s, %s, %s)",
                    (d.nome, d.kcal_100g, d.proteina_100g, d.carboidrato_100g, d.gordura_100g, user["id_usuario"]))
        novo = cur.lastrowid
    db.commit()
    return {"id_alimento": novo}


@router.post("/externo", status_code=201)
def copiar_externo(d: AlimentoExterno, user=Depends(usuario_atual), db=Depends(get_db)):
    """Copia o alimento escolhido para o banco (RN23). Os valores são buscados de novo
    na fonte, para ninguém gravar calorias inventadas num alimento compartilhado."""
    try:
        item = openfoodfacts.obter(d.id_externo)
    except Exception:
        raise HTTPException(502, "Não foi possível consultar a API de alimentos agora. Tente de novo ou cadastre à mão.")
    if not item:
        raise HTTPException(404, "Esse alimento não está disponível na fonte externa.")
    with db.cursor() as cur:
        cur.execute("INSERT INTO alimento (nome, fonte, id_externo, kcal_100g, proteina_100g, carboidrato_100g, "
                    "gordura_100g) VALUES (%s, 'openfoodfacts', %s, %s, %s, %s, %s) "
                    "ON DUPLICATE KEY UPDATE id_alimento = LAST_INSERT_ID(id_alimento), ativo = 1",
                    (item["nome"], item["id_externo"], item["kcal_100g"], item["proteina_100g"],
                     item["carboidrato_100g"], item["gordura_100g"]))
        novo = cur.lastrowid
    db.commit()
    return {"id_alimento": novo}


@router.delete("/{id_alimento}")
def remover(id_alimento: int, user=Depends(usuario_atual), db=Depends(get_db)):
    """RN11: alimento já usado em registros é só ocultado; os nunca usados são excluídos."""
    uid = user["id_usuario"]
    with db.cursor() as cur:
        cur.execute("SELECT 1 FROM alimento WHERE id_alimento = %s AND fonte = 'usuario' AND id_usuario = %s",
                    (id_alimento, uid))
        if not cur.fetchone():
            raise HTTPException(404, "Só é possível remover alimentos cadastrados por você.")
        cur.execute("SELECT 1 FROM registro_alimentar WHERE id_alimento = %s LIMIT 1", (id_alimento,))
        if cur.fetchone():
            cur.execute("UPDATE alimento SET ativo = 0 WHERE id_alimento = %s", (id_alimento,))
            oculto = True
        else:
            cur.execute("DELETE FROM alimento WHERE id_alimento = %s", (id_alimento,))
            oculto = False
    db.commit()
    return {"ocultado": oculto}
