"""Importa a tabela TACO para a tabela 'alimento' (fonte = 'taco').

Uso (com a API configurada no .env):
    python importar_taco.py caminho/para/taco.csv

O CSV precisa ter cabeçalho com estas colunas:
    nome,kcal_100g,proteina_100g,carboidrato_100g,gordura_100g
Os dados da TACO (UNICAMP) precisam ser baixados à parte; confira a licença e cite a fonte.
"""
import csv
import os
import sys
import pymysql
from dotenv import load_dotenv

load_dotenv()


def numero(v):
    try:
        return float(str(v).replace(",", "."))
    except ValueError:
        return None


def main(caminho):
    conn = pymysql.connect(host=os.environ["DB_HOST"], user=os.environ["DB_USER"],
                           password=os.environ["DB_PASSWORD"], database=os.environ["DB_NAME"], charset="utf8mb4")
    total = 0
    with conn, conn.cursor() as cur, open(caminho, encoding="utf-8-sig", newline="") as f:
        for i, linha in enumerate(csv.DictReader(f), start=1):
            kcal = numero(linha.get("kcal_100g"))
            if not linha.get("nome") or kcal is None or not 0 <= kcal <= 1000:
                continue
            cur.execute(
                "INSERT INTO alimento (nome, fonte, id_externo, kcal_100g, proteina_100g, carboidrato_100g, gordura_100g) "
                "VALUES (%s, 'taco', %s, %s, %s, %s, %s) ON DUPLICATE KEY UPDATE nome = VALUES(nome)",
                (linha["nome"].strip()[:200], f"taco-{i}", kcal, numero(linha.get("proteina_100g")),
                 numero(linha.get("carboidrato_100g")), numero(linha.get("gordura_100g"))))
            total += 1
        conn.commit()
    print(f"{total} alimentos importados.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Uso: python importar_taco.py caminho/para/taco.csv")
    main(sys.argv[1])
