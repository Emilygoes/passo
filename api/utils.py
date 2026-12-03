from datetime import date, datetime, time
from zoneinfo import ZoneInfo
from fastapi import HTTPException

FUSO = ZoneInfo("America/Sao_Paulo")


def agora() -> datetime:
    return datetime.now(FUSO).replace(tzinfo=None, microsecond=0)


def hoje() -> date:
    return agora().date()


def momento(dia):
    """Data e hora de um registro: agora, se for hoje; senão, meio-dia da data escolhida (RN21)."""
    if dia is None or dia == hoje():
        return agora()
    return datetime.combine(dia, time(12, 0))


def exigir_dono(cur, tabela, pk, id_, uid):
    """RN08: o registro precisa existir e pertencer a quem está logado.
    'tabela' e 'pk' vêm sempre de texto fixo no código, nunca do usuário."""
    cur.execute(f"SELECT 1 FROM {tabela} WHERE {pk} = %s AND id_usuario = %s", (id_, uid))
    if not cur.fetchone():
        raise HTTPException(404, "Registro não encontrado.")


def peso_em(cur, uid, dia):
    """RN18: último peso registrado até a data (ou None)."""
    cur.execute(
        "SELECT peso_kg FROM registro_peso WHERE id_usuario = %s AND data_registro <= %s "
        "ORDER BY data_registro DESC LIMIT 1", (uid, dia))
    r = cur.fetchone()
    return float(r["peso_kg"]) if r else None
