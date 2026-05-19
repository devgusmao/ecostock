from __future__ import annotations

from flask import Blueprint, Response, jsonify, render_template, request
from flask_login import current_user, login_required

from app.services.auditoria import registrar
from app.services.permissoes import mascarar_valores_obj, pode_gerir_relatorios
from app.services.relatorios import resumo_gerencial, to_csv
from app.utils.db import execute, query

reports_bp = Blueprint('reports', __name__)


@reports_bp.route('/relatorios')
@login_required
def relatorios_page():
    if not pode_gerir_relatorios(current_user):
        registrar('RELATORIOS', 'Tentativa de acesso sem permissão', 'Bloqueado')
        return render_template('dashboard/bloqueado.html')
    return render_template('reports/relatorios.html')


@reports_bp.route('/notificacoes/config')
@login_required
def notificacoes_config_page():
    if not current_user.is_admin():
        return render_template('dashboard/bloqueado.html')
    return render_template('settings/notificacoes.html')


@reports_bp.route('/api/v1/relatorios/resumo')
@login_required
def relatorio_resumo():
    if not pode_gerir_relatorios(current_user):
        return jsonify({'erro': 'Sem permissão'}), 403
    data = resumo_gerencial(request.args)
    return jsonify(mascarar_valores_obj(data, current_user))


@reports_bp.route('/api/v1/relatorios/exportar')
@login_required
def exportar_relatorio():
    if not pode_gerir_relatorios(current_user):
        return jsonify({'erro': 'Sem permissão'}), 403
    data = resumo_gerencial(request.args)
    tipo = (request.args.get('tipo') or 'movimentos').lower()
    rows = data.get(tipo) or data.get('movimentos') or []
    rows = mascarar_valores_obj(rows, current_user)
    campos = list(rows[0].keys()) if rows else ['sem_dados']
    body = to_csv(rows, campos)
    return Response(body, mimetype='text/csv; charset=utf-8', headers={'Content-Disposition': f'attachment; filename=ecostock_{tipo}.csv'})


@reports_bp.route('/api/v1/notificacoes/config', methods=['GET'])
@login_required
def get_config_notificacoes():
    if not current_user.is_admin():
        return jsonify({'erro': 'Sem permissão'}), 403
    rows = query('SELECT chave, valor, descricao, atualizado_em FROM config_notificacoes ORDER BY chave')
    return jsonify([{**r, 'atualizado_em': str(r['atualizado_em'])} for r in rows])


@reports_bp.route('/api/v1/notificacoes/config', methods=['POST'])
@login_required
def salvar_config_notificacoes():
    if not current_user.is_admin():
        return jsonify({'erro': 'Sem permissão'}), 403
    dados = request.get_json() or request.form
    permitidas = {'ALERTA_VALIDADE_DIAS', 'ALERTA_ALTERACOES', 'ALERTA_ESTOQUE_BAIXO', 'ALERTA_USUARIOS', 'EMAIL_DESTINATARIOS'}
    alteradas = []
    for chave in permitidas:
        if chave in dados:
            valor = str(dados.get(chave) or '').strip()
            execute('INSERT INTO config_notificacoes (chave, valor) VALUES (%s,%s) ON DUPLICATE KEY UPDATE valor=VALUES(valor)', (chave, valor))
            alteradas.append({'chave': chave, 'valor': valor})
    registrar('CONFIG_NOTIFICACOES', 'Configurações de notificação alteradas', dados_depois={'alteradas': alteradas})
    return jsonify({'sucesso': True, 'alteradas': alteradas})


@reports_bp.route('/api/v1/notificacoes/eventos')
@login_required
def listar_eventos_notificacao():
    if not current_user.is_admin() and not current_user.pode_auditar():
        return jsonify({'erro': 'Sem permissão'}), 403
    rows = query('SELECT id,tipo,titulo,entidade,entidade_id,status,erro,criado_em,enviado_em FROM notificacoes_eventos ORDER BY criado_em DESC LIMIT 200')
    return jsonify([{**r, 'criado_em': str(r['criado_em']), 'enviado_em': str(r['enviado_em']) if r.get('enviado_em') else None} for r in rows])
