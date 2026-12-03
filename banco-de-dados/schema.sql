-- =====================================================================
-- Banco de dados do Passo (MySQL 8.0.16 ou mais novo)
--
-- Como usar:
--   Alwaysdata: crie o banco pelo painel, abra o phpMyAdmin, escolha o
--   banco, vá na aba SQL, cole este script e execute.
--   Teste no seu computador (XAMPP): tire o "--" das duas linhas abaixo.
--
-- CREATE DATABASE passo CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
-- USE passo;
--
-- Distância, tempo, calorias, saldo, progresso da meta e histórico NÃO são
-- gravados: são calculados na hora pela soma dos registros (RN09).
-- Regras que dependem da data de hoje (data não futura) ficam na API,
-- porque o MySQL não aceita CURDATE() dentro de CHECK.
-- =====================================================================

-- ---------------------------------------------------------------------
-- usuario (RF01, RF04, RF12) - RN01, RN02, RN03
-- ---------------------------------------------------------------------
CREATE TABLE usuario (
  id_usuario       INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nome             VARCHAR(100) NOT NULL,
  email            VARCHAR(150) NOT NULL,                 -- único (RN01)
  senha_hash       VARCHAR(255) NOT NULL,                 -- hash bcrypt, nunca a senha (RN02)
  sexo             ENUM('masculino','feminino') NULL,     -- usado na fórmula do gasto basal
  altura_cm        SMALLINT UNSIGNED NULL,
  data_nascimento  DATE NULL,                             -- a idade é calculada a partir dela
  meta_kcal_dia    SMALLINT UNSIGNED NULL,                -- definida pela própria pessoa
  meta_peso_kg     DECIMAL(5,2) NULL,                     -- RN20
  tema             ENUM('claro','escuro') NOT NULL DEFAULT 'claro',
  cor_fundo        ENUM('azul','verde','cinza') NOT NULL DEFAULT 'azul',
  criado_em        DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_usuario),
  UNIQUE KEY uq_usuario_email (email),
  CONSTRAINT ck_usuario_altura CHECK (altura_cm IS NULL OR altura_cm BETWEEN 100 AND 250),
  CONSTRAINT ck_usuario_nasc   CHECK (data_nascimento IS NULL OR data_nascimento >= '1900-01-01'),
  CONSTRAINT ck_usuario_kcal   CHECK (meta_kcal_dia IS NULL OR meta_kcal_dia BETWEEN 500 AND 10000),
  CONSTRAINT ck_usuario_metap  CHECK (meta_peso_kg IS NULL OR meta_peso_kg BETWEEN 20 AND 300)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- registro_passos (RF05, RF07, RF08) - RN04, RN05, RN06, RN21
-- ---------------------------------------------------------------------
CREATE TABLE registro_passos (
  id_passos      INT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_usuario     INT UNSIGNED NOT NULL,
  quantidade     INT UNSIGNED NOT NULL,                   -- inteiro maior que 0
  data_registro  DATE NOT NULL,                           -- não pode ser futura (API)
  duracao_min    SMALLINT UNSIGNED NULL,                  -- se nula: passos / 100 por minuto
  criado_em      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_passos),
  KEY idx_passos_usuario_data (id_usuario, data_registro),
  CONSTRAINT fk_passos_usuario FOREIGN KEY (id_usuario)
    REFERENCES usuario (id_usuario) ON DELETE CASCADE,
  CONSTRAINT ck_passos_qtd     CHECK (quantidade > 0),
  CONSTRAINT ck_passos_duracao CHECK (duracao_min IS NULL OR duracao_min > 0)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- registro_agua (RF09) - RN07, RN21
-- ---------------------------------------------------------------------
CREATE TABLE registro_agua (
  id_agua        INT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_usuario     INT UNSIGNED NOT NULL,
  quantidade_ml  SMALLINT UNSIGNED NOT NULL,              -- de 50 a 2000 ml por registro
  data_hora      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_agua),
  KEY idx_agua_usuario_data (id_usuario, data_hora),
  CONSTRAINT fk_agua_usuario FOREIGN KEY (id_usuario)
    REFERENCES usuario (id_usuario) ON DELETE CASCADE,
  CONSTRAINT ck_agua_ml CHECK (quantidade_ml BETWEEN 50 AND 2000)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- registro_peso (RF14) - RN18, RN19, RN20
-- Um registro por dia: um novo peso no mesmo dia substitui o anterior
-- (na API: INSERT ... ON DUPLICATE KEY UPDATE).
-- ---------------------------------------------------------------------
CREATE TABLE registro_peso (
  id_peso        INT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_usuario     INT UNSIGNED NOT NULL,
  peso_kg        DECIMAL(5,2) NOT NULL,
  data_registro  DATE NOT NULL,
  PRIMARY KEY (id_peso),
  UNIQUE KEY uq_peso_usuario_dia (id_usuario, data_registro),
  CONSTRAINT fk_peso_usuario FOREIGN KEY (id_usuario)
    REFERENCES usuario (id_usuario) ON DELETE CASCADE,
  CONSTRAINT ck_peso_kg CHECK (peso_kg BETWEEN 20 AND 300)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- alimento (RF11) - RN10, RN11, RN22, RN23
-- fonte: 'taco' (tabela importada), 'openfoodfacts' (API externa, copiado
-- na hora da escolha) ou 'usuario' (cadastrado à mão; id_usuario preenchido).
-- Um alimento já usado não é excluído: a API muda ativo para 0 (RN11).
-- ---------------------------------------------------------------------
CREATE TABLE alimento (
  id_alimento       INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nome              VARCHAR(200) NOT NULL,
  fonte             ENUM('taco','openfoodfacts','usuario') NOT NULL,
  id_externo        VARCHAR(50) NULL,                     -- código na fonte (ex.: código de barras)
  kcal_100g         DECIMAL(6,2) NOT NULL,
  proteina_100g     DECIMAL(6,2) NULL,
  carboidrato_100g  DECIMAL(6,2) NULL,
  gordura_100g      DECIMAL(6,2) NULL,
  ativo             TINYINT(1) NOT NULL DEFAULT 1,
  id_usuario        INT UNSIGNED NULL,                    -- só nos alimentos cadastrados à mão
  PRIMARY KEY (id_alimento),
  UNIQUE KEY uq_alimento_fonte (fonte, id_externo),
  KEY idx_alimento_nome (nome),
  CONSTRAINT fk_alimento_usuario FOREIGN KEY (id_usuario)
    REFERENCES usuario (id_usuario) ON DELETE CASCADE,
  CONSTRAINT ck_alimento_kcal CHECK (kcal_100g BETWEEN 0 AND 1000)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- registro_alimentar (RF10) - RN10, RN11, RN21, RN22
-- Obs.: ao excluir uma conta (RN14), a API apaga primeiro os registros
-- alimentares e depois o usuário, tudo na mesma transação (RN15). Assim o
-- RESTRICT abaixo não atrapalha a exclusão dos alimentos próprios.
-- ---------------------------------------------------------------------
CREATE TABLE registro_alimentar (
  id_registro   INT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_usuario    INT UNSIGNED NOT NULL,
  id_alimento   INT UNSIGNED NOT NULL,
  quantidade_g  DECIMAL(7,2) NOT NULL,                    -- maior que 0
  refeicao      ENUM('cafe','almoco','jantar','lanche') NOT NULL,
  data_hora     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_registro),
  KEY idx_alimentar_usuario_data (id_usuario, data_hora),
  CONSTRAINT fk_alimentar_usuario FOREIGN KEY (id_usuario)
    REFERENCES usuario (id_usuario) ON DELETE CASCADE,
  CONSTRAINT fk_alimentar_alimento FOREIGN KEY (id_alimento)
    REFERENCES alimento (id_alimento) ON DELETE RESTRICT,
  CONSTRAINT ck_alimentar_qtd CHECK (quantidade_g > 0)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- recuperacao_senha (RF03) - RN13
-- Guarda só o hash do código enviado por e-mail, nunca o código em si.
-- Válido enquanto usado_em for nulo e expira_em for maior que agora.
-- ---------------------------------------------------------------------
CREATE TABLE recuperacao_senha (
  id_recuperacao  INT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_usuario      INT UNSIGNED NOT NULL,
  codigo_hash     VARCHAR(255) NOT NULL,
  expira_em       DATETIME NOT NULL,
  usado_em        DATETIME NULL,
  criado_em       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_recuperacao),
  UNIQUE KEY uq_recuperacao_codigo (codigo_hash),
  KEY idx_recuperacao_usuario (id_usuario),
  CONSTRAINT fk_recuperacao_usuario FOREIGN KEY (id_usuario)
    REFERENCES usuario (id_usuario) ON DELETE CASCADE
) ENGINE=InnoDB;

-- =====================================================================
-- EXEMPLOS DE CONSULTA (cálculos feitos na hora, sempre filtrando o dono)
-- =====================================================================
-- Calorias consumidas em um dia:
-- SELECT COALESCE(SUM(ra.quantidade_g * a.kcal_100g / 100), 0) AS kcal_consumidas
--   FROM registro_alimentar ra
--   JOIN alimento a ON a.id_alimento = ra.id_alimento
--  WHERE ra.id_usuario = ? AND DATE(ra.data_hora) = ?;
--
-- Histórico de passos por semana (semana começando na segunda):
-- SELECT YEARWEEK(data_registro, 1) AS semana, SUM(quantidade) AS passos
--   FROM registro_passos
--  WHERE id_usuario = ?
--  GROUP BY semana ORDER BY semana DESC;
--
-- Peso válido para um dia (último registrado até aquele dia, RN18):
-- SELECT peso_kg FROM registro_peso
--  WHERE id_usuario = ? AND data_registro <= ?
--  ORDER BY data_registro DESC LIMIT 1;
--
-- Gasto basal (Mifflin-St Jeor), calculado na API:
--   homem:  10 * peso_kg + 6.25 * altura_cm - 5 * idade + 5
--   mulher: 10 * peso_kg + 6.25 * altura_cm - 5 * idade - 161
-- Saldo do dia = kcal_consumidas - (gasto_basal + kcal_da_caminhada)
