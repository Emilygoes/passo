# Publicar o Passo no Alwaysdata (PuTTY + WinSCP) e subir no GitHub

Troque **CONTA** pelo nome da sua conta no Alwaysdata e **USUARIO** pelo seu usuário SSH.
Neste guia, a própria API entrega as páginas do site: **um endereço só**, sem configurar CORS.

---

## PARTE 1 - Alimentos (APIs de comida)

### Open Food Facts (produtos de mercado) - já está pronto
Não precisa instalar nada nem criar chave. O arquivo `api/openfoodfacts.py` já consulta a API
usando só o Python. Para testar, na pasta `api`:

    python -c "import openfoodfacts; print(openfoodfacts.buscar('arroz')[:2])"

Se aparecer uma lista com nomes e `kcal_100g`, está funcionando. Se der erro, é a internet ou
o serviço fora do ar: o site avisa e deixa cadastrar o alimento à mão.

### Tabela TACO (comida brasileira) - importar para o banco
1. Baixe a tabela TACO (UNICAMP) e confira a licença (cite a fonte no projeto).
2. Abra no Excel e deixe só estas 5 colunas, com este cabeçalho exato:

       nome,kcal_100g,proteina_100g,carboidrato_100g,gordura_100g

   Salve como **CSV UTF-8** com o nome `taco.csv`. (Vírgula decimal, como "12,5", funciona.)
3. Rode **no servidor** (depois da Parte 3), dentro de `~/passo/api`:

       venv/bin/python importar_taco.py taco.csv

   Aparece "N alimentos importados". Pode rodar de novo sem duplicar.

---

## PARTE 2 - GitHub sem mostrar sua senha

1. O arquivo `.gitignore` (já está na raiz do projeto) impede que o `.env` suba.
2. Confira antes de enviar, na raiz do projeto:

       git init
       git add .
       git status

   O arquivo `api/.env` **não pode** aparecer na lista. Para ter certeza:

       git check-ignore -v api/.env

   (deve mostrar a linha do `.gitignore` que o ignora).
3. Só então: `git commit -m "Passo" ` e envie ao GitHub.
4. O `api/.env.example` pode subir: ele só tem os nomes dos campos, sem senhas.

**Se o `.env` já foi enviado alguma vez:** apagar o arquivo não adianta, ele continua no histórico.
Troque a senha do banco no painel do Alwaysdata e gere uma `JWT_SECRET` nova.

---

## PARTE 3 - Alwaysdata

### 3.1 Ligar o acesso SSH
No painel: **Remote access > SSH**, edite seu usuário e marque a conexão por senha.
O acesso SSH vem desligado por padrão.

### 3.2 Banco de dados
1. **Databases > MySQL**: crie o banco (o nome começa com `CONTA_`) e um usuário do banco.
2. Abra o **phpMyAdmin**, escolha o banco, aba **SQL**, cole o `banco-de-dados/schema.sql` e execute.
3. Anote: host (`mysql-CONTA.alwaysdata.net`), nome do banco, usuário e senha.

### 3.3 Enviar os arquivos com o WinSCP
1. Abra o WinSCP > **Novo Site**:
   - Protocolo de arquivo: **SFTP**
   - Nome do host: `ssh-CONTA.alwaysdata.net`  |  Porta: **22**
   - Nome de usuário: o usuário SSH  |  Senha: a senha dele
2. **Login**. Na primeira vez, aceite a chave do servidor (confira com a impressão digital do painel).
3. Ative os arquivos ocultos: **Opções > Preferências > Painéis > Mostrar arquivos ocultos**
   (ou Ctrl+Alt+H). Sem isso você não vê o `.env`.
4. No lado direito (servidor), na pasta inicial (`/home/CONTA`), crie a pasta **passo**.
5. Do lado esquerdo (seu computador), envie para dentro de `passo` as pastas **api** e **frontend**
   (arraste). **Não envie** `venv`, `__pycache__` nem o `.env` do seu computador.
6. Dentro de `passo/api` no servidor: copie `.env.example` para `.env` (botão direito > Duplicar,
   ou F5), clique com o botão direito no `.env` > **Editar** e preencha:

       DB_HOST=mysql-CONTA.alwaysdata.net
       DB_USER=...
       DB_PASSWORD=...
       DB_NAME=CONTA_passo
       JWT_SECRET=...   (gere com: python -c "import secrets; print(secrets.token_hex(32))")
       FRONTEND_URL=https://CONTA.alwaysdata.net

   Salve e feche. (`CORS_ORIGINS` pode ficar como está; aqui não é usado.)

### 3.4 Instalar tudo com o PuTTY
1. PuTTY: **Host Name** `ssh-CONTA.alwaysdata.net`, **Port** 22, **SSH** > Open.
   Primeira vez: clique em Accept. Em "login as", digite o usuário SSH e a senha.
2. No terminal do servidor, um comando por vez:

       cd ~/passo/api
       python -m venv venv
       source venv/bin/activate
       pip install -r requirements.txt

   Use sempre `python` (não `python3`): é a regra do Alwaysdata. O `pip install` pode levar um minuto.
3. Teste se a API sobe:

       PORT=8100 uvicorn main:app --host 127.0.0.1 --port 8100

   Se aparecer "Application startup complete", está certo. Aperte **Ctrl+C** para parar.
   Se aparecer erro, leia a última linha: quase sempre é dado errado no `.env`.
4. (Opcional) Importe a TACO: `venv/bin/python importar_taco.py taco.csv` (suba o `taco.csv` pelo WinSCP antes).

### 3.5 Criar o site no painel
**Web > Sites > Add a site**:
- **Name:** Passo
- **Addresses:** `CONTA.alwaysdata.net` (se já existir um site padrão nesse endereço, edite ele ou remova)
- **Type:** User program
- **Command:** `/home/CONTA/passo/api/venv/bin/uvicorn main:app --host :: --port $PORT`
- **Working directory:** `/home/CONTA/passo/api`

O programa **precisa** escutar o IP e a porta que o Alwaysdata informa. Por isso o `--port $PORT`.
Se o site não subir, troque `--host ::` por `--host $IP`.
Salve, abra `https://CONTA.alwaysdata.net` e a tela de cadastro deve aparecer.
Para ligar o HTTPS, use a opção de redirecionar HTTP para HTTPS nas configurações do site.

### 3.6 Se algo der errado
- Logs dos sites: `~/admin/logs/sites/` (pelo WinSCP ou `tail -n 50 ~/admin/logs/sites/*.log` no PuTTY).
- Teste `https://CONTA.alwaysdata.net/saude`: deve responder `{"status":"ok"}`.
- Tela abre mas o login falha: confira o `.env` e se o `schema.sql` foi executado.
- Atualizou código: envie os arquivos pelo WinSCP e, no painel, reinicie o site (ou salve o site de novo).

### 3.7 E-mail de recuperação de senha (opcional)
Crie uma caixa de e-mail no painel (**Emails**) e preencha no `.env` do servidor:

    SMTP_HOST=smtp-CONTA.alwaysdata.net
    SMTP_PORT=587
    SMTP_USER=seuemail@seudominio
    SMTP_PASSWORD=...
    SMTP_FROM=seuemail@seudominio

Confira no painel o endereço e a porta do servidor de saída. Sem isso, o link de recuperação
aparece só nos logs do site.
