"""Consulta à API externa Open Food Facts (RN23). Qualquer falha vira uma exceção,
e quem chama avisa a pessoa e oferece o cadastro manual."""
import json
import urllib.parse
import urllib.request

URL = "https://world.openfoodfacts.org"
CABECALHO = {"User-Agent": "Passo/1.0 (projeto escolar)"}


def _numero(v):
    try:
        return round(float(v), 2)
    except (TypeError, ValueError):
        return None


def _produto(p):
    nome = (p.get("product_name") or "").strip()
    n = p.get("nutriments") or {}
    kcal = _numero(n.get("energy-kcal_100g"))
    if not nome or kcal is None or not 0 <= kcal <= 1000:
        return None
    return {
        "id_externo": str(p.get("code") or ""),
        "nome": nome[:200],
        "fonte": "openfoodfacts",
        "kcal_100g": kcal,
        "proteina_100g": _numero(n.get("proteins_100g")),
        "carboidrato_100g": _numero(n.get("carbohydrates_100g")),
        "gordura_100g": _numero(n.get("fat_100g")),
    }


def _pegar(url):
    req = urllib.request.Request(url, headers=CABECALHO)
    with urllib.request.urlopen(req, timeout=6) as r:
        return json.load(r)


def buscar(termo):
    params = urllib.parse.urlencode({
        "search_terms": termo, "search_simple": 1, "action": "process", "json": 1,
        "page_size": 12, "fields": "code,product_name,nutriments", "lc": "pt", "cc": "br"})
    dados = _pegar(f"{URL}/cgi/search.pl?{params}")
    itens = [_produto(p) for p in dados.get("products", [])]
    return [i for i in itens if i and i["id_externo"]]


def obter(codigo):
    """Busca um produto pelo código. Usado para copiar os valores direto da fonte,
    sem confiar nos números enviados pelo navegador."""
    codigo = urllib.parse.quote(codigo, safe="")
    dados = _pegar(f"{URL}/api/v2/product/{codigo}.json?fields=code,product_name,nutriments")
    return _produto(dados.get("product") or {})
