from fastapi import APIRouter, Depends, HTTPException
from database import get_db
from models import MetaPesoIn, PesoIn
from security import usuario_atual
from utils import exigir_dono, hoje

router = APIRouter(prefix="/peso", tags=["peso"])


def _progresso(regs, meta):
    """RN20: quanto do caminho entre o primeiro peso e a meta já foi percorrido (0 a 100)."""
    if not regs:
        return None, None, 0, False
    inicial, atual = float(regs[0]["peso_kg"]), float(regs[-1]["peso_kg"])
    if meta is None:
        return inicial, atual, 0, False
    meta = float(meta)
    atingida = atual >= meta if meta >= inicial else atual <= meta
    if meta == inicial:
        pct = 100 if atingida else 0
    else:
        pct = max(0, min(100, (atual - inicial) / (meta - inicial) * 100))
    return inicial, atual, round(pct), atingida


@router.get("")
def ver(user=Depends(usuario_atual), db=Depends(get_db)):
    with db.cursor() as cur:
        cur.execute("SELECT id_peso, peso_kg, data_registro FROM registro_peso "
                    "WHERE id_usuario = %s ORDER BY data_registro", (user["id_usuario"],))
        regs = cur.fetchall()
    meta = user["meta_peso_kg"]
    inicial, atual, pct, atingida = _progresso(regs, meta)
    return {"registros": [{**r, "peso_kg": float(r["peso_kg"])} for r in regs],
            "meta_peso_kg": float(meta) if meta is not None else None,
            "peso_inicial": inicial, "peso_atual": atual,
            "progresso_pct": pct, "meta_atingida": atingida}


@router.post("", status_code=201)
def registrar(d: PesoIn, user=Depends(usuario_atual), db=Depends(get_db)):
    """RN19: um registro por dia; um novo no mesmo dia substitui o anterior."""
    with db.cursor() as cur:
        cur.execute("INSERT INTO registro_peso (id_usuario, peso_kg, data_registro) VALUES (%s, %s, %s) "
                    "ON DUPLICATE KEY UPDATE peso_kg = VALUES(peso_kg)",
                    (user["id_usuario"], d.peso_kg, d.data or hoje()))
    db.commit()
    return {"mensagem": "Peso registrado."}


@router.put("/meta")
def definir_meta(d: MetaPesoIn, user=Depends(usuario_atual), db=Depends(get_db)):
    with db.cursor() as cur:
        if d.meta_peso_kg is not None:
            cur.execute("SELECT peso_kg FROM registro_peso WHERE id_usuario = %s "
                        "ORDER BY data_registro DESC LIMIT 1", (user["id_usuario"],))
            ultimo = cur.fetchone()
            if ultimo and float(ultimo["peso_kg"]) == d.meta_peso_kg:  # RN20
                raise HTTPException(400, "A meta precisa ser diferente do peso atual.")
        cur.execute("UPDATE usuario SET meta_peso_kg = %s WHERE id_usuario = %s",
                    (d.meta_peso_kg, user["id_usuario"]))
    db.commit()
    return {"mensagem": "Meta salva." if d.meta_peso_kg is not None else "Meta removida."}


@router.delete("/{id_peso}")
def excluir(id_peso: int, user=Depends(usuario_atual), db=Depends(get_db)):
    with db.cursor() as cur:
        exigir_dono(cur, "registro_peso", "id_peso", id_peso, user["id_usuario"])
        cur.execute("DELETE FROM registro_peso WHERE id_peso = %s", (id_peso,))
    db.commit()
    return {"mensagem": "Registro excluído."}
