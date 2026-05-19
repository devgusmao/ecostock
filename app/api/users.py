"""
Blueprint: Gestão de Usuários
REGRA 2: Permissões granulares por nível
REGRA 5: Bloqueio e controle de acesso
"""
import bcrypt
from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from app.utils.db import query, execute
from app.services.auditoria import registrar

users_bp = Blueprint('users', __name__)



def _fmt_bool(v):
    return 'Sim' if str(v) in {'1', 'True', 'true'} or v is True else 'Não'


def _montar_alteracoes_usuario(antes: dict, depois: dict) -> list[dict]:
    mapa = {
        'nivel_acesso': 'Função',
        'ativo': 'Status ativo',
        'can_view_audit': 'Permite ver auditoria',
        'can_edit_stock': 'Permite editar estoque',
        'can_delete_items': 'Permite excluir itens',
        'can_add_product': 'Permite cadastrar produto',
        'can_view_values': 'Permite ver valores',
        'can_reports': 'Permite relatórios',
    }
    alteracoes = []
    for campo, label in mapa.items():
        a = antes.get(campo)
        d = depois.get(campo)
        if str(a) != str(d):
            if campo == 'ativo':
                va = 'Ativo' if int(a or 0) == 1 else 'Inativo'
                vd = 'Ativo' if int(d or 0) == 1 else 'Inativo'
            elif campo.startswith('can_'):
                va, vd = _fmt_bool(a), _fmt_bool(d)
            else:
                va, vd = str(a), str(d)
            alteracoes.append({'campo': label, 'valor_antigo': va, 'valor_novo': vd})
    return alteracoes


def _admin_required(fn):
    """Decorator: apenas Administradores."""
    from functools import wraps
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user.is_admin():
            registrar('ACESSO_NEGADO', f'Acesso admin negado para {current_user.login}', 'Bloqueado')
            return jsonify({'erro': 'Apenas administradores'}), 403
        return fn(*args, **kwargs)
    return login_required(wrapper)


# ── PÁGINA ────────────────────────────────────────────────────────────────────
@users_bp.route('/usuarios')
@login_required
def usuarios():
    if not current_user.is_admin():
        return render_template('dashboard/bloqueado.html')
    lista = query("SELECT * FROM usuarios ORDER BY nivel_acesso, login")
    return render_template('users/usuarios.html', usuarios=lista)


# ── API: LISTAR ───────────────────────────────────────────────────────────────
@users_bp.route('/api/v1/usuarios/lista', methods=['GET'])
@_admin_required
def listar_usuarios():
    lista = query("""
        SELECT id, login, nivel_acesso, ativo, email,
               can_view_audit, can_edit_stock, can_delete_items, can_add_product, can_view_values, can_reports,
               criado_em, ultimo_login
        FROM usuarios ORDER BY nivel_acesso, login
    """)
    result = []
    for u in lista:
        d = dict(u)
        d['criado_em']    = str(d['criado_em']) if d['criado_em'] else None
        d['ultimo_login'] = str(d['ultimo_login']) if d['ultimo_login'] else None
        result.append(d)
    return jsonify(result)


# ── API: ATUALIZAR PERMISSÕES ─────────────────────────────────────────────────
@users_bp.route('/api/v1/usuario/<int:uid>/atualizar', methods=['POST'])
@_admin_required
def atualizar_usuario(uid):
    if uid == current_user.id:
        return jsonify({'erro': 'Você não pode alterar suas próprias permissões'}), 400

    dados = request.get_json()
    antes = query("SELECT * FROM usuarios WHERE id=%s", (uid,), fetchone=True)
    if not antes:
        return jsonify({'erro': 'Usuário não encontrado'}), 404

    execute("""
        UPDATE usuarios SET
            nivel_acesso     = %s,
            ativo            = %s,
            can_view_audit   = %s,
            can_edit_stock   = %s,
            can_delete_items = %s,
            can_add_product  = %s,
            can_view_values  = %s,
            can_reports      = %s
        WHERE id = %s
    """, (
        dados.get('nivel',  antes['nivel_acesso']),
        dados.get('ativo',  antes['ativo']),
        dados.get('audit',  antes['can_view_audit']),
        dados.get('edit',   antes['can_edit_stock']),
        dados.get('delete', antes['can_delete_items']),
        dados.get('add',    antes['can_add_product']),
        dados.get('values', antes.get('can_view_values', 0)),
        dados.get('reports', antes.get('can_reports', 0)),
        uid
    ))

    depois_db = query("SELECT * FROM usuarios WHERE id=%s", (uid,), fetchone=True)
    alteracoes = _montar_alteracoes_usuario(dict(antes), dict(depois_db))

    registrar('PERMISSAO_ALTERADA',
              f'Permissões do usuário {antes["login"]} (id={uid}) atualizadas por {current_user.login}',
              dados_antes={k: antes[k] for k in ['nivel_acesso','ativo','can_view_audit',
                                                   'can_edit_stock','can_delete_items','can_add_product','can_view_values','can_reports']},
              dados_depois={k: depois_db[k] for k in ['nivel_acesso','ativo','can_view_audit',
                                                       'can_edit_stock','can_delete_items','can_add_product','can_view_values','can_reports']})

    from app.services.email_eventos import notificar_usuario_alterado
    notificar_usuario_alterado(dict(depois_db), alteracoes, current_user.login)

    return jsonify({'sucesso': True, 'alteracoes': alteracoes})


# ── API: EXCLUIR USUÁRIO ──────────────────────────────────────────────────────
@users_bp.route('/api/v1/usuario/<int:uid>', methods=['DELETE'])
@_admin_required
def excluir_usuario(uid):
    if uid == current_user.id:
        return jsonify({'erro': 'Você não pode excluir a si mesmo'}), 400

    user = query("SELECT login FROM usuarios WHERE id=%s", (uid,), fetchone=True)
    if not user:
        return jsonify({'erro': 'Usuário não encontrado'}), 404

    execute("DELETE FROM usuarios WHERE id=%s", (uid,))
    registrar('EXCLUSAO_USUARIO', f'Usuário {user["login"]} (id={uid}) removido',
              dados_antes={'login': user['login'], 'id': uid})
    return jsonify({'sucesso': True})


# ── API: REDEFINIR SENHA (admin) ──────────────────────────────────────────────
@users_bp.route('/api/v1/usuario/<int:uid>/senha', methods=['POST'])
@_admin_required
def redefinir_senha(uid):
    dados = request.get_json()
    nova  = dados.get('nova_senha', '').encode('utf-8')
    if len(nova) < 6:
        return jsonify({'erro': 'Senha deve ter ao menos 6 caracteres'}), 400

    user = query("SELECT id, login, email FROM usuarios WHERE id=%s", (uid,), fetchone=True)
    if not user:
        return jsonify({'erro': 'Usuário não encontrado'}), 404

    h = bcrypt.hashpw(nova, bcrypt.gensalt()).decode('utf-8')
    execute("UPDATE usuarios SET senha_hash=%s WHERE id=%s", (h, uid))

    registrar('SENHA_REDEFINIDA', f'Senha do usuário {user["login"]} redefinida por {current_user.login}')
    from app.services.email_eventos import notificar_senha_redefinida
    notificar_senha_redefinida(dict(user), current_user.login)
    return jsonify({'sucesso': True})