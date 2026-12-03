# Passo

Site para registrar passos, água, alimentos e peso, com saldo de calorias do dia.
**Front-end:** HTML, CSS e JavaScript · **API:** Python com FastAPI · **Banco:** MySQL (Alwaysdata).

## Pastas

```text
passo/
├── frontend/            as páginas do site (abrir pelo index.html)
│   ├── index.html       T01 e T02: criar conta, entrar, dados opcionais
│   ├── recuperar-senha.html
│   ├── resumo.html      T03    ├── alimentacao.html  T04
│   ├── peso.html        T06    ├── perfil.html       T05
│   ├── config.js        endereço da API
│   ├── css/style.css    cores, tema claro/escuro e cor de fundo
│   └── js/              um arquivo por página, mais api.js e comum.js
├── api/                 FastAPI
│   ├── main.py          liga tudo
│   ├── routers/         um arquivo por assunto (auth, perfil, passos, agua, peso, alimentos, refeicoes, resumo)
│   ├── models.py        validações do servidor
│   ├── calculos.py      distância, tempo, calorias e gasto basal
│   └── ...
├── banco-de-dados/schema.sql
└── docs/                códigos do DER e dos fluxogramas (Miro)
```

## Como rodar (no seu computador)

### 1. Banco de dados
1. No painel do Alwaysdata, crie o banco MySQL.
2. Abra o phpMyAdmin, escolha o banco, aba **SQL**, cole o `banco-de-dados/schema.sql` e execute.

### 2. API
No terminal, dentro da pasta `api`:

```text
python -m venv venv
venv\Scripts\activate          (Windows)   |   source venv/bin/activate   (Linux/Mac)
pip install -r requirements.txt
```

Copie `.env.example` para `.env` e preencha os dados do banco e o `JWT_SECRET`
(o comando para gerar a chave está escrito dentro do arquivo). Depois:

```text
uvicorn main:app --reload
```

Abra http://127.0.0.1:8000/docs para ver e testar todas as rotas.

### 3. Site
No VS Code, abra a pasta **passo** (a raiz) e use a extensão **Live Server** no
`frontend/index.html`. O endereço fica `http://127.0.0.1:5500/frontend/index.html`,
que já combina com o `.env.example`. Se o seu Live Server usar outra porta,
ajuste `FRONTEND_URL` e `CORS_ORIGINS` no `.env`.

## Recuperação de senha
Sem `SMTP_HOST` no `.env`, o link de recuperação aparece **no terminal da API**
(bom para testar). Para enviar e-mail de verdade, preencha as variáveis `SMTP_*`.

## Alimentos
- **Base própria:** para usar a tabela TACO, baixe os dados, monte um CSV
  (`nome,kcal_100g,proteina_100g,carboidrato_100g,gordura_100g`) e rode
  `python importar_taco.py caminho/do/taco.csv` dentro da pasta `api`.
- **API externa (Open Food Facts):** é consultada pelo servidor quando a base
  própria tem poucos resultados. Se estiver fora do ar, a tela avisa e a pessoa
  pode cadastrar o alimento à mão.

## Ao publicar
Troque `API_URL` em `frontend/config.js`, preencha `CORS_ORIGINS` e `FRONTEND_URL`
com o endereço real, use uma `JWT_SECRET` nova e sirva tudo por HTTPS.

## Observação sobre menores de idade
O gasto basal usa uma fórmula para adultos. Para menores de 18 anos, a API não
calcula o basal e mostra um aviso (sugestão de regra RN24). Para mudar, veja o
trecho `idade_em(...) < 18` em `api/routers/resumo.py`.
