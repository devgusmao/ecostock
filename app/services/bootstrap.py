from __future__ import annotations

from flask import current_app

from app.utils.db import execute, query


ADMIN_COLUMNS = (
    'can_view_audit',
    'can_edit_stock',
    'can_delete_items',
    'can_add_product',
    'can_view_values',
    'can_reports',
)


def _initial_password_marker(password: str) -> str:
    """
    Marcador temporario usado apenas para o admin inicial.
    No primeiro login correto, app/api/auth.py troca automaticamente por bcrypt.
    Isso evita admin quebrado quando o banco e recriado manualmente.
    """
    return f'plaintext:{password}'


def ensure_admin_user() -> None:
    """Garante o usuario inicial admin/admin@local com senha Admin@123."""
    login = current_app.config.get('ADMIN_INITIAL_LOGIN', 'admin')
    senha = current_app.config.get('ADMIN_INITIAL_PASSWORD', 'Admin@123')
    email = current_app.config.get('ADMIN_INITIAL_EMAIL', 'admin@local')
    force_reset = bool(current_app.config.get('ADMIN_FORCE_RESET_ON_START', False))

    existing = query('SELECT * FROM usuarios WHERE login = %s', (login,), fetchone=True)
    senha_hash = _initial_password_marker(senha)

    if not existing:
        execute(
            """
            INSERT INTO usuarios (
                login, email, senha_hash, nivel_acesso, ativo,
                can_view_audit, can_edit_stock, can_delete_items, can_add_product, can_view_values, can_reports
            ) VALUES (%s, %s, %s, 'Administrador', 1, 1, 1, 1, 1, 1, 1)
            """,
            (login, email, senha_hash),
        )
        current_app.logger.info('Usuario administrador inicial criado: %s / senha padrao configurada', login)
        return

    needs_update = (
        existing['nivel_acesso'] != 'Administrador'
        or not bool(existing['ativo'])
        or any(not bool(existing.get(col, 0)) for col in ADMIN_COLUMNS)
        or force_reset
    )
    if not needs_update:
        return

    execute(
        """
        UPDATE usuarios
           SET email = COALESCE(%s, email),
               nivel_acesso = 'Administrador',
               ativo = 1,
               can_view_audit = 1,
               can_edit_stock = 1,
               can_delete_items = 1,
               can_add_product = 1,
               can_view_values = 1,
               can_reports = 1,
               senha_hash = CASE WHEN %s THEN %s ELSE senha_hash END
         WHERE id = %s
        """,
        (email, 1 if force_reset else 0, senha_hash, existing['id']),
    )
    current_app.logger.info('Usuario administrador inicial validado: %s', login)


def ensure_notification_defaults() -> None:
    """Garante novas chaves de notificação em bancos já existentes."""
    defaults = [
        ('ALERTA_VALIDADE_DIAS', '30,15,7,0', 'Dias de alerta de validade. 0 representa vencidos.'),
        ('ALERTA_ALTERACOES', '1', 'Enviar e-mail quando produto/lote for alterado.'),
        ('ALERTA_ESTOQUE_BAIXO', '1', 'Enviar e-mail quando estoque chegar ao mínimo.'),
        ('ALERTA_USUARIOS', '1', 'Enviar e-mail quando usuário for cadastrado, alterado ou tiver senha redefinida.'),
        ('EMAIL_DESTINATARIOS', '', 'Lista de e-mails separados por vírgula. Vazio usa ADMIN_EMAIL/MAIL_USERNAME.'),
    ]
    for chave, valor, descricao in defaults:
        execute(
            """
            INSERT INTO config_notificacoes (chave, valor, descricao)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE descricao=VALUES(descricao)
            """,
            (chave, valor, descricao),
        )
