import os
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from database import get_db  # carrega o .env
from routers import agua, alimentos, auth, passos, perfil, peso, refeicoes, resumo

app = FastAPI(title="Passo API")

origens = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origens, allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(RequestValidationError)
async def erro_validacao(request, exc):
    """Transforma os erros de validação em uma frase em português (RN17)."""
    e = exc.errors()[0]
    campo = str(e["loc"][-1]) if e["loc"] else "dados"
    if e["type"] == "value_error":
        texto = "Digite um e-mail válido." if campo == "email" else str(e["msg"]).replace("Value error, ", "")
    elif e["type"] == "missing":
        texto = f"Preencha o campo «{campo}»."
    else:
        texto = f"Valor inválido no campo «{campo}»."
    return JSONResponse(status_code=422, content={"detail": texto})


for r in (auth, perfil, passos, agua, peso, alimentos, refeicoes, resumo):
    app.include_router(r.router)


@app.get("/")
def saude():
    return {"status": "ok"}
