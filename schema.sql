CREATE DATABASE IF NOT EXISTS ecostock_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE ecostock_db;

CREATE TABLE IF NOT EXISTS usuarios (
    id                 INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    login              VARCHAR(80)  NOT NULL UNIQUE,
    senha_hash         VARCHAR(255) NOT NULL,
    nivel_acesso       ENUM('Liberacao','Operador','Administrador') NOT NULL DEFAULT 'Operador',
    ativo              TINYINT(1)   NOT NULL DEFAULT 1,
    email              VARCHAR(120) DEFAULT NULL,
    can_view_audit     TINYINT(1) NOT NULL DEFAULT 0,
    can_edit_stock     TINYINT(1) NOT NULL DEFAULT 0,
    can_delete_items   TINYINT(1) NOT NULL DEFAULT 0,
    can_add_product    TINYINT(1) NOT NULL DEFAULT 0,
    can_view_values   TINYINT(1) NOT NULL DEFAULT 0,
    can_reports       TINYINT(1) NOT NULL DEFAULT 0,
    criado_em          DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ultimo_login       DATETIME DEFAULT NULL,
    INDEX idx_nivel (nivel_acesso),
    INDEX idx_ativo (ativo)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS produtos (
    id                   INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    nome                 VARCHAR(120) NOT NULL,
    categoria            VARCHAR(60)  NOT NULL DEFAULT 'Geral',
    unidade              VARCHAR(20)  NOT NULL DEFAULT 'UN',
    estoque_min          DECIMAL(10,2) NOT NULL DEFAULT 1.00,
    preco_referencia     DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    ativo                TINYINT(1)   NOT NULL DEFAULT 1,
    criado_em            DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_nome (nome),
    INDEX idx_categoria (categoria)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS lotes (
    id                 INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_produto         INT UNSIGNED NOT NULL,
    codigo_lote        VARCHAR(60)  NOT NULL UNIQUE,
    quantidade_atual   DECIMAL(10,2) NOT NULL DEFAULT 0,
    quantidade_inicial DECIMAL(10,2) NOT NULL DEFAULT 0,
    custo_unitario     DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    preco_venda_unitario DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    fornecedor         VARCHAR(120) DEFAULT NULL,
    data_validade      DATE         NOT NULL,
    data_entrada       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    id_usuario_entry   INT UNSIGNED DEFAULT NULL,
    FOREIGN KEY (id_produto) REFERENCES produtos(id) ON DELETE RESTRICT,
    FOREIGN KEY (id_usuario_entry) REFERENCES usuarios(id) ON DELETE SET NULL,
    INDEX idx_validade (data_validade),
    INDEX idx_produto (id_produto),
    INDEX idx_quantidade (quantidade_atual)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS movimentacoes_estoque (
    id                  BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_produto          INT UNSIGNED NOT NULL,
    id_lote             INT UNSIGNED DEFAULT NULL,
    id_usuario          INT UNSIGNED DEFAULT NULL,
    tipo_movimento      ENUM('ENTRADA','SAIDA','AJUSTE_POSITIVO','AJUSTE_NEGATIVO','DESCARTE_VENCIDO','AVARIA','EXCLUSAO') NOT NULL,
    quantidade          DECIMAL(10,2) NOT NULL,
    quantidade_anterior DECIMAL(10,2) DEFAULT NULL,
    quantidade_posterior DECIMAL(10,2) DEFAULT NULL,
    motivo              VARCHAR(80) DEFAULT NULL,
    valor_unitario      DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    valor_total         DECIMAL(14,2) NOT NULL DEFAULT 0.00,
    observacao          VARCHAR(255) DEFAULT NULL,
    criado_em           DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_produto) REFERENCES produtos(id) ON DELETE RESTRICT,
    FOREIGN KEY (id_lote) REFERENCES lotes(id) ON DELETE SET NULL,
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id) ON DELETE SET NULL,
    INDEX idx_mov_tipo (tipo_movimento),
    INDEX idx_mov_prod (id_produto),
    INDEX idx_mov_lote (id_lote),
    INDEX idx_mov_data (criado_em)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS auditoria (
    id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_usuario    INT UNSIGNED DEFAULT NULL,
    login_usuario VARCHAR(80) DEFAULT 'sistema',
    tipo_acao     VARCHAR(50) NOT NULL,
    descricao     TEXT NOT NULL,
    ip_origem     VARCHAR(45) NOT NULL DEFAULT '0.0.0.0',
    user_agent    VARCHAR(255) DEFAULT NULL,
    resultado     ENUM('Sucesso','Falha','Bloqueado') NOT NULL DEFAULT 'Sucesso',
    dados_antes   JSON DEFAULT NULL,
    dados_depois  JSON DEFAULT NULL,
    data_hora     DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    INDEX idx_tipo (tipo_acao),
    INDEX idx_usuario (id_usuario),
    INDEX idx_data_hora (data_hora),
    INDEX idx_resultado (resultado)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS notificacoes_enviadas (
    id         INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_lote    INT UNSIGNED NOT NULL,
    tipo       ENUM('AVISO_30','AVISO_15','CRITICO_7','VENCIDO') NOT NULL,
    enviado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uniq_lote_tipo (id_lote, tipo),
    FOREIGN KEY (id_lote) REFERENCES lotes(id) ON DELETE CASCADE
) ENGINE=InnoDB;


CREATE TABLE IF NOT EXISTS config_notificacoes (
    chave VARCHAR(80) PRIMARY KEY,
    valor TEXT NOT NULL,
    descricao VARCHAR(255) DEFAULT NULL,
    atualizado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS notificacoes_eventos (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    tipo VARCHAR(60) NOT NULL,
    titulo VARCHAR(180) NOT NULL,
    entidade VARCHAR(60) DEFAULT NULL,
    entidade_id BIGINT DEFAULT NULL,
    payload JSON DEFAULT NULL,
    status ENUM('PENDENTE','ENVIADO','ERRO','IGNORADO') NOT NULL DEFAULT 'PENDENTE',
    erro VARCHAR(500) DEFAULT NULL,
    criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    enviado_em DATETIME DEFAULT NULL,
    INDEX idx_notif_tipo (tipo),
    INDEX idx_notif_status (status),
    INDEX idx_notif_data (criado_em)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS auditoria_campos (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_auditoria BIGINT UNSIGNED DEFAULT NULL,
    tabela_afetada VARCHAR(80) NOT NULL,
    registro_id BIGINT NOT NULL,
    campo_alterado VARCHAR(80) NOT NULL,
    valor_antigo TEXT DEFAULT NULL,
    valor_novo TEXT DEFAULT NULL,
    criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_audit_campos_reg (tabela_afetada, registro_id),
    INDEX idx_audit_campos_data (criado_em)
) ENGINE=InnoDB;

INSERT INTO config_notificacoes (chave, valor, descricao) VALUES
('ALERTA_VALIDADE_DIAS', '30,15,7,0', 'Dias de alerta de validade. 0 representa vencidos.'),
('ALERTA_ALTERACOES', '1', 'Enviar e-mail quando produto/lote for alterado.'),
('ALERTA_ESTOQUE_BAIXO', '1', 'Enviar e-mail quando estoque chegar ao mínimo.'),
('ALERTA_USUARIOS', '1', 'Enviar e-mail quando usuário for cadastrado, alterado ou tiver senha redefinida.'),
('EMAIL_DESTINATARIOS', '', 'Lista de e-mails separados por vírgula. Vazio usa ADMIN_EMAIL/MAIL_USERNAME.')
ON DUPLICATE KEY UPDATE descricao=VALUES(descricao);
INSERT INTO usuarios
    (login, email, senha_hash, nivel_acesso, ativo, can_view_audit, can_edit_stock, can_delete_items, can_add_product, can_view_values, can_reports)
VALUES
    ('admin',
     'admin@local',
     'plaintext:Admin@123',
     'Administrador', 1, 1, 1, 1, 1, 1, 1)
ON DUPLICATE KEY UPDATE
    email = VALUES(email),
    nivel_acesso = 'Administrador',
    ativo = 1,
    can_view_audit = 1,
    can_edit_stock = 1,
    can_delete_items = 1,
    can_add_product = 1,
    can_view_values = 1,
    can_reports = 1;
