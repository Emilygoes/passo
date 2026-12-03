from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
import calculos
from database import get_db
from security import usuario_atual
from utils import hoje, peso_em

router = APIRouter(prefix="/resumo", tags=["resumo"])


@router.get("")
def resumo(data: Optional[date] = None, user=Depends(usuario_atual), db=Depends(get_db)):
    """RF07 e RF13: números do dia e saldo calórico (calorias consumidas menos o gasto total)."""
    dia = data or hoje()
    if dia > hoje():
        raise HTTPException(400, "A data não pode ser futura.")
    uid = user["id_usuario"]
    with db.cursor() as cur:
        cur.execute("SELECT COALESCE(SUM(quantidade), 0) AS passos, "
                    "COALESCE(SUM(COALESCE(duracao_min, quantidade / 100)), 0) AS tempo "
                    "FROM registro_passos WHERE id_usuario = %s AND data_registro = %s", (uid, dia))
        p = cur.fetchone()
        cur.execute("SELECT COALESCE(SUM(ra.quantidade_g * a.kcal_100g / 100), 0) AS kcal "
                    "FROM registro_alimentar ra JOIN alimento a ON a.id_alimento = ra.id_alimento "
                    "WHERE ra.id_usuario = %s AND DATE(ra.data_hora) = %s", (uid, dia))
        consumidas = float(cur.fetchone()["kcal"])
        peso = peso_em(cur, uid, dia)

    passos, altura = int(p["passos"]), user["altura_cm"]
    km = calculos.distancia_km(passos, altura)
    kcal_andando = calculos.kcal_caminhada(km, peso)

    # RN12: gasto basal precisa de peso, altura, idade e sexo
    basal, aviso, faltam = None, None, []
    nasc, sexo = user["data_nascimento"], user["sexo"]
    if peso is None: faltam.append("peso")
    if not altura: faltam.append("altura")
    if not nasc: faltam.append("data de nascimento")
    if not sexo: faltam.append("sexo")
    if faltam:
        aviso = "Para somar o gasto basal, complete no perfil: " + ", ".join(faltam) + ". Por enquanto o gasto é só o da caminhada."
    elif calculos.idade_em(nasc, dia) < 18:
        # a fórmula usada vale para adultos (sugestão RN24)
        aviso = "Para menores de 18 anos o gasto basal não é calculado. O saldo considera só a caminhada."
    else:
        basal = calculos.gasto_basal(sexo, peso, altura, calculos.idade_em(nasc, dia))
    gasto_total = (basal or 0) + kcal_andando
    return {"data": dia, "passos": passos, "distancia_km": round(km, 2),
            "tempo_min": round(float(p["tempo"]), 1),
            "kcal_caminhada": round(kcal_andando), "kcal_consumidas": round(consumidas),
            "basal_kcal": round(basal) if basal is not None else None,
            "gasto_total": round(gasto_total), "saldo": round(consumidas - gasto_total),
            "saldo_completo": basal is not None, "aviso": aviso}
