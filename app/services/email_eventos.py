"""Notificações por eventos: alterações, estoque baixo e alertas operacionais."""
from __future__ import annotations

import json
from flask import current_app, render_template_string
from flask_mail import Message
from app import mail
from app.utils.db import execute, query

EMAIL_EVENTO_HTML = """
<div style="margin:0;padding:0;background:#eef5ef;font-family:Segoe UI,Roboto,Arial,sans-serif;color:#102015">
  <div style="max-width:760px;margin:0 auto;padding:24px">
    <div style="background:#0f2a18;border-radius:18px 18px 0 0;padding:22px 26px;border:1px solid #1f6f3a">
      <div style="font-size:13px;letter-spacing:2px;text-transform:uppercase;color:#7cff9d;font-weight:700">EcoStock</div>
      <h1 style="margin:8px 0 0;color:#ffffff;font-size:24px;line-height:1.25">{{ titulo }}</h1>
      <p style="margin:10px 0 0;color:#c6f4cf;font-size:14px">{{ subtitulo }}</p>
    </div>
    <div style="background:#ffffff;border:1px solid #d9eadb;border-top:0;border-radius:0 0 18px 18px;padding:24px 26px;box-shadow:0 8px 24px rgba(0,0,0,.08)">
      <div style="margin-bottom:18px">
        <span style="display:inline-block;padding:7px 12px;border-radius:999px;background:{{ cor_fundo }};color:{{ cor_texto }};font-weight:700;font-size:13px">{{ selo }}</span>
      </div>
      <table style="width:100%;border-collapse:separate;border-spacing:0;font-size:14px;border:1px solid #e6efe7;border-radius:12px;overflow:hidden">
        {% for linha in linhas %}
        <tr>
          <td style="padding:12px 14px;border-bottom:1px solid #edf3ee;color:#526357;background:#f8fbf8;width:210px"><strong>{{ linha.label }}</strong></td>
          <td style="padding:12px 14px;border-bottom:1px solid #edf3ee;color:#122018;font-weight:600">{{ linha.valor }}</td>
        </tr>
        {% endfor %}
      </table>
      {% if alteracoes %}
      <h2 style="margin:24px 0 10px;color:#0f2a18;font-size:18px">Campos alterados</h2>
      <table style="width:100%;border-collapse:separate;border-spacing:0;font-size:14px;border:1px solid #e6efe7;border-radius:12px;overflow:hidden">
        <thead>
          <tr>
            <th style="text-align:left;padding:12px;background:#e8f8ec;color:#145c2b">Campo</th>
            <th style="text-align:left;padding:12px;background:#fff3e0;color:#8a4b00">Antes</th>
            <th style="text-align:left;padding:12px;background:#e8f8ec;color:#145c2b">Depois</th>
          </tr>
        </thead>
        <tbody>
          {% for a in alteracoes %}
          <tr>
            <td style="padding:12px;border-top:1px solid #edf3ee;color:#102015;font-weight:700">{{ a.campo }}</td>
            <td style="padding:12px;border-top:1px solid #edf3ee;color:#8a4b00;background:#fffaf2">{{ a.valor_antigo }}</td>
            <td style="padding:12px;border-top:1px solid #edf3ee;color:#145c2b;background:#fbfffb">{{ a.valor_novo }}</td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
      {% endif %}
      <div style="margin-top:22px;padding:14px;border-radius:12px;background:#f6faf7;color:#647568;font-size:12px;line-height:1.5">
        Este é um e-mail automático do EcoStock. Use o painel de auditoria/notificações para consultar o histórico completo do evento.
      </div>
    </div>
  </div>
</div>
"""


def _config(chave: str, padrao: str | None = None) -> str | None:
    row = query('SELECT valor FROM config_notificacoes WHERE chave=%s', (chave,), fetchone=True)
    return row['valor'] if row else padrao


def _ativo(chave: str, padrao: str = '1') -> bool:
    return str(_config(chave, padrao)).strip().lower() in {'1', 'true', 'sim', 'yes', 'on'}


def destinatarios() -> list[str]:
    raw = _config('EMAIL_DESTINATARIOS') or current_app.config.get('ADMIN_EMAIL') or current_app.config.get('MAIL_USERNAME') or ''
    emails = [e.strip() for e in raw.replace(';', ',').split(',') if e.strip()]
    return list(dict.fromkeys(emails))


def registrar_evento(tipo: str, titulo: str, entidade: str | None = None, entidade_id: int | None = None,
                     payload: dict | None = None, status: str = 'PENDENTE', erro: str | None = None) -> int:
    return execute(
        """
        INSERT INTO notificacoes_eventos (tipo, titulo, entidade, entidade_id, payload, status, erro)
        VALUES (%s,%s,%s,%s,%s,%s,%s)
        """,
        (tipo, titulo, entidade, entidade_id, json.dumps(payload or {}, ensure_ascii=False), status, erro),
    )


def enviar_evento(tipo: str, assunto: str, titulo: str, subtitulo: str, linhas: list[dict],
                  alteracoes: list[dict] | None = None, entidade: str | None = None,
                  entidade_id: int | None = None) -> bool:
    if tipo.startswith('ALTERACAO') and not _ativo('ALERTA_ALTERACOES', '1'):
        return False
    if tipo == 'ESTOQUE_BAIXO' and not _ativo('ALERTA_ESTOQUE_BAIXO', '1'):
        return False
    if tipo.startswith('USUARIO') and not _ativo('ALERTA_USUARIOS', '1'):
        return False

    payload = {'linhas': linhas, 'alteracoes': alteracoes or []}
    evento_id = registrar_evento(tipo, titulo, entidade, entidade_id, payload)
    recips = destinatarios()
    if not recips:
        execute("UPDATE notificacoes_eventos SET status='IGNORADO', erro=%s WHERE id=%s", ('Sem destinatários configurados', evento_id))
        return False

    estilos = {
        'ESTOQUE_BAIXO': ('⚠️ Atenção', '#fff3cd', '#8a5a00'),
        'USUARIO_CADASTRADO': ('👤 Novo usuário', '#e8f4ff', '#075a9c'),
        'USUARIO_ALTERADO': ('🔐 Usuário alterado', '#f1e9ff', '#5b2ca0'),
        'USUARIO_SENHA_REDEFINIDA': ('🔑 Senha redefinida', '#ffecec', '#9b1c1c'),
    }
    selo, cor_fundo, cor_texto = estilos.get(tipo, ('📝 Evento registrado', '#e8f8ec', '#145c2b'))

    html = render_template_string(
        EMAIL_EVENTO_HTML,
        titulo=titulo,
        subtitulo=subtitulo,
        linhas=linhas,
        alteracoes=alteracoes or [],
        selo=selo,
        cor_fundo=cor_fundo,
        cor_texto=cor_texto,
    )
    try:
        mail.send(Message(subject=assunto, recipients=recips, html=html))
        execute("UPDATE notificacoes_eventos SET status='ENVIADO', enviado_em=NOW() WHERE id=%s", (evento_id,))
        return True
    except Exception as exc:
        current_app.logger.warning(f'[EMAIL_EVENTO] Falha ao enviar {tipo}: {exc}')
        execute("UPDATE notificacoes_eventos SET status='ERRO', erro=%s WHERE id=%s", (str(exc)[:500], evento_id))
        return False


def notificar_alteracao(entidade: str, entidade_id: int, nome: str, alteracoes: list[dict], usuario: str):
    if not alteracoes:
        return False
    linhas = [
        {'label': 'Entidade', 'valor': entidade},
        {'label': 'Registro', 'valor': f'{nome} (ID {entidade_id})'},
        {'label': 'Usuário', 'valor': usuario},
    ]
    return enviar_evento(
        'ALTERACAO_' + entidade.upper(),
        f'📝 EcoStock — {entidade} alterado: {nome}',
        f'{entidade.title()} alterado',
        'Uma alteração foi registrada no EcoStock.',
        linhas,
        alteracoes,
        entidade,
        entidade_id,
    )


def notificar_estoque_baixo(produto: dict):
    unidade = produto.get('unidade') or ''
    linhas = [
        {'label': 'Produto', 'valor': produto.get('nome')},
        {'label': 'Estoque atual', 'valor': f"{produto.get('estoque_total')} {unidade}".strip()},
        {'label': 'Estoque mínimo', 'valor': f"{produto.get('estoque_min')} {unidade}".strip()},
        {'label': 'Origem do alerta', 'valor': produto.get('origem') or 'movimentação'},
        {'label': 'Responsável', 'valor': produto.get('usuario') or 'sistema'},
    ]
    return enviar_evento('ESTOQUE_BAIXO', f'⚠️ EcoStock — Estoque baixo: {produto.get("nome")}', 'Estoque abaixo do mínimo', 'Um produto atingiu o limite mínimo configurado.', linhas, entidade='produto', entidade_id=produto.get('id'))


def notificar_usuario_cadastrado(usuario: dict, responsavel: str = "auto cadastro"):
    linhas = [
        {'label': 'Usuário cadastrado', 'valor': usuario.get('login')},
        {'label': 'E-mail informado', 'valor': usuario.get('email') or 'Não informado'},
        {'label': 'Função inicial', 'valor': usuario.get('nivel_acesso') or 'Liberacao'},
        {'label': 'Responsável/Origem', 'valor': responsavel},
    ]
    return enviar_evento(
        'USUARIO_CADASTRADO',
        f'👤 EcoStock — novo usuário cadastrado: {usuario.get("login")}',
        'Novo usuário cadastrado',
        'Um novo usuário foi criado e precisa de conferência/liberação no painel administrativo.',
        linhas,
        entidade='usuario',
        entidade_id=usuario.get('id'),
    )


def notificar_usuario_alterado(usuario: dict, alteracoes: list[dict], responsavel: str):
    if not alteracoes:
        return False
    linhas = [
        {'label': 'Usuário alterado', 'valor': usuario.get('login')},
        {'label': 'E-mail', 'valor': usuario.get('email') or 'Não informado'},
        {'label': 'Alterado por', 'valor': responsavel},
    ]
    return enviar_evento(
        'USUARIO_ALTERADO',
        f'🔐 EcoStock — usuário alterado: {usuario.get("login")}',
        'Usuário alterado',
        'Função, status ou permissões de um usuário foram modificados.',
        linhas,
        alteracoes,
        entidade='usuario',
        entidade_id=usuario.get('id'),
    )


def notificar_senha_redefinida(usuario: dict, responsavel: str):
    linhas = [
        {'label': 'Usuário', 'valor': usuario.get('login')},
        {'label': 'E-mail', 'valor': usuario.get('email') or 'Não informado'},
        {'label': 'Senha redefinida por', 'valor': responsavel},
        {'label': 'Observação', 'valor': 'Por segurança, a senha nova não é exibida no e-mail.'},
    ]
    return enviar_evento(
        'USUARIO_SENHA_REDEFINIDA',
        f'🔑 EcoStock — senha redefinida: {usuario.get("login")}',
        'Senha de usuário redefinida',
        'A senha de acesso de um usuário foi alterada por um administrador.',
        linhas,
        entidade='usuario',
        entidade_id=usuario.get('id'),
    )


def enviar_token_cadastro(email_destino: str, login: str, token: str, minutos: int = 5):
    """Envia token de confirmação para concluir o cadastro do usuário."""
    if not email_destino:
        return False
    html = render_template_string(
        """
        <div style="margin:0;padding:0;background:#eef5ef;font-family:Segoe UI,Roboto,Arial,sans-serif;color:#102015">
          <div style="max-width:640px;margin:0 auto;padding:24px">
            <div style="background:#0f2a18;border-radius:18px 18px 0 0;padding:24px;border:1px solid #1f6f3a">
              <div style="font-size:13px;letter-spacing:2px;text-transform:uppercase;color:#7cff9d;font-weight:700">EcoStock</div>
              <h1 style="margin:8px 0 0;color:white;font-size:24px">Confirme seu cadastro</h1>
              <p style="margin:10px 0 0;color:#c6f4cf;font-size:14px">Use o token abaixo para finalizar a criação da sua conta.</p>
            </div>
            <div style="background:white;border:1px solid #d9eadb;border-top:0;border-radius:0 0 18px 18px;padding:28px;box-shadow:0 8px 24px rgba(0,0,0,.08)">
              <p style="font-size:15px;line-height:1.6;margin:0 0 14px">Olá, <strong>{{ login }}</strong>.</p>
              <p style="font-size:15px;line-height:1.6;margin:0 0 18px">Digite este código na tela de cadastro:</p>
              <div style="text-align:center;margin:24px 0">
                <div style="display:inline-block;letter-spacing:10px;font-size:34px;font-weight:800;color:#0f2a18;background:#e8f8ec;border:1px solid #a9e7b9;border-radius:14px;padding:16px 22px">{{ token }}</div>
              </div>
              <div style="background:#fff8e1;border:1px solid #ffe082;border-radius:12px;padding:14px;color:#7a5200;font-size:14px;line-height:1.5">
                <strong>Validade:</strong> {{ minutos }} minutos. Se o tempo acabar, será necessário iniciar o cadastro novamente.
              </div>
              <p style="font-size:12px;color:#6d7b70;margin:22px 0 0">Se você não solicitou este cadastro, ignore este e-mail.</p>
            </div>
          </div>
        </div>
        """,
        login=login,
        token=token,
        minutos=minutos,
    )
    try:
        mail.send(Message(
            subject='🔐 EcoStock — token de confirmação do cadastro',
            recipients=[email_destino],
            html=html,
        ))
        return True
    except Exception as exc:
        current_app.logger.warning(f'[EMAIL_TOKEN] Falha ao enviar token de cadastro: {exc}')
        return False
