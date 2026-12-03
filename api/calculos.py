"""Regras de cálculo (nada disto é gravado no banco)."""
from datetime import date

PASSO_PADRAO_M = 0.75   # comprimento do passo quando não há altura (RN06)
PESO_PADRAO_KG = 70     # peso usado na caminhada quando não há peso (RN03)


def comprimento_passo_m(altura_cm):
    return altura_cm / 100 * 0.415 if altura_cm else PASSO_PADRAO_M


def distancia_km(passos, altura_cm):
    return passos * comprimento_passo_m(altura_cm) / 1000


def tempo_min(passos, duracao_min):
    return duracao_min if duracao_min else passos / 100  # RN05


def kcal_caminhada(km, peso_kg):
    return 0.57 * (peso_kg or PESO_PADRAO_KG) * km


def idade_em(nascimento: date, ref: date) -> int:
    anos = ref.year - nascimento.year
    if (ref.month, ref.day) < (nascimento.month, nascimento.day):
        anos -= 1
    return anos


def gasto_basal(sexo, peso_kg, altura_cm, idade):
    """Mifflin-St Jeor (fórmula para adultos)."""
    base = 10 * peso_kg + 6.25 * altura_cm - 5 * idade
    return base + (5 if sexo == "masculino" else -161)
