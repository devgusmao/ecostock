"""
Blueprint: Autenticacao
Rotas: /login  /logout  /registrar
REGRA 5: Bloqueio de usuarios sem permissao + sessao por inatividade
"""
import bcrypt
import hashlib
import secrets
import time
from datetime import datetime

from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from flask_login import login_user, logout_user, login_required, current_user

from app.utils.db import query, execute
from app.services.auditoria import registrar
from app.models.usuario import Usuario


auth_bp = Blueprint('auth', __name__)


def senha_confere_e_atualiza(user_data: dict, senha_texto: str) -> bool:
    """
    Confere senha em formatos antigos/novos.
    - bcrypt: formato normal do sistema
    - plaintext: usado apenas para recuperar/criar admin inicial
    - md5: compatibilidade caso tenha sido resetado por SQL antigo
    Quando acerta plaintext/md5, troca automaticamente para bcrypt.
    """
    senha_hash = (user_data.get('senha_hash') or '').strip()

    if senha_hash.startswith('plaintext:'):
        if senha_texto == senha_hash.split(':', 1)[1]:
            novo_hash = bcrypt.hashpw(senha_texto.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            execute('UPDATE usuarios SET senha_hash = %s WHERE id = %s', (novo_hash, user_data['id']))
            return True
        return False

    if len(senha_hash) == 32 and all(c in '0123456789abcdefABCDEF' for c in senha_hash):
        if hashlib.md5(senha_texto.encode('utf-8')).hexdigest().lower() == senha_hash.lower():
            novo_hash = bcrypt.hashpw(senha_texto.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            execute('UPDATE usuarios SET senha_hash = %s WHERE id = %s', (novo_hash, user_data['id']))
            return True
        return False

    try:
        return bcrypt.checkpw(senha_texto.encode('utf-8'), senha_hash.encode('utf-8'))
    except Exception:
        return False


# ── REGRA 5: timeout de sessão por inatividade ─────────────────────────────────
@auth_bp.before_app_request
def checar_timeout_sessao():
    from flask import current_app
    import time
    if current_user.is_authenticated:
        timeout_cfg = current_app.config.get('PERMANENT_SESSION_LIFETIME', 1800)
        timeout = timeout_cfg.total_seconds() if hasattr(timeout_cfg, 'total_seconds') else float(timeout_cfg)
        ultimo = float(session.get('_last_activity', 0) or 0)
        agora = time.time()
        if ultimo and (agora - ultimo) > timeout:
            logout_user()
            session.clear()
            registrar('SESSAO_EXPIRADA', 'Sessão expirada por inatividade', 'Bloqueado')
            flash('Sua sessão expirou por inatividade. Faça login novamente.', 'warning')
            return redirect(url_for('auth.login'))
        session['_last_activity'] = agora
        session.permanent = True


# ── LOGIN ──────────────────────────────────────────────────────────────────────
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))

    if request.method == 'POST':
        login_val = request.form.get('login', '').strip()
        senha_texto = request.form.get('senha', '')

        user_data = query("SELECT * FROM usuarios WHERE login = %s", (login_val,), fetchone=True)

        if not user_data:
            registrar('LOGIN', f'Tentativa com login inexistente: {login_val}',
                      resultado='Falha', login_override='anonimo')
            flash('Usuário ou senha incorretos.', 'error')
            return render_template('auth/login.html')

        if not senha_confere_e_atualiza(user_data, senha_texto):
            registrar('LOGIN', f'Senha incorreta para: {login_val}',
                      resultado='Falha', login_override=login_val)
            flash('Usuário ou senha incorretos.', 'error')
            return render_template('auth/login.html')

        if not user_data['ativo']:
            registrar('LOGIN', f'Acesso bloqueado — conta inativa: {login_val}',
                      resultado='Bloqueado', login_override=login_val)
            flash('Sua conta está desativada. Contate o administrador.', 'error')
            return render_template('auth/login.html')

        usuario = Usuario(user_data)
        login_user(usuario, remember=False)
        execute("UPDATE usuarios SET ultimo_login = NOW() WHERE id = %s", (usuario.id,))

        import time
        session['_last_activity'] = time.time()
        session.permanent = True

        registrar('LOGIN', f'Login realizado com sucesso: {login_val}')
        return redirect(url_for('dashboard.index'))

    return render_template('auth/login.html')


# ── LOGOUT ─────────────────────────────────────────────────────────────────────
@auth_bp.route('/logout')
@login_required
def logout():
    registrar('LOGOUT', f'Usuário {current_user.login} encerrou sessão')
    logout_user()
    session.clear()
    return redirect(url_for('auth.login'))


# ── REGISTRAR COM TOKEN POR E-MAIL ─────────────────────────────────────────────
def _limpar_cadastro_pendente():
    session.pop('cadastro_pendente', None)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


@auth_bp.route('/registrar', methods=['GET', 'POST'])
def registrar_usuario():
    pendente = session.get('cadastro_pendente')

    if request.method == 'POST':
        etapa = request.form.get('etapa', 'solicitar_token')

        # Etapa 2: usuário digitou o token recebido no e-mail
        if etapa == 'confirmar_token':
            pendente = session.get('cadastro_pendente')
            token_digitado = ''.join(ch for ch in request.form.get('token', '') if ch.isdigit())

            if not pendente:
                flash('Token expirado. Faça o cadastro novamente.', 'error')
                return render_template('auth/registrar.html')

            if time.time() > float(pendente.get('expira_em', 0)):
                _limpar_cadastro_pendente()
                flash('Token expirado. Faça o cadastro novamente.', 'error')
                return render_template('auth/registrar.html')

            if len(token_digitado) != 6 or _hash_token(token_digitado) != pendente.get('token_hash'):
                flash('Token inválido. Confira o código enviado por e-mail.', 'error')
                return render_template(
                    'auth/registrar.html',
                    token_pendente=True,
                    email=pendente.get('email'),
                    login=pendente.get('login'),
                    token_expira_epoch=int(pendente.get('expira_em', 0)),
                )

            login_val = pendente['login']
            email = pendente['email']
            hash_senha = pendente['senha_hash']

            existe = query("SELECT id FROM usuarios WHERE login = %s OR email = %s", (login_val, email), fetchone=True)
            if existe:
                _limpar_cadastro_pendente()
                flash('Este login ou e-mail já foi cadastrado. Faça login ou tente outro cadastro.', 'error')
                return render_template('auth/registrar.html')

            uid = execute(
                """INSERT INTO usuarios (login, senha_hash, nivel_acesso, ativo, email)
                   VALUES (%s, %s, 'Liberacao', 1, %s)""",
                (login_val, hash_senha, email)
            )

            registrar('CADASTRO_USUARIO', f'Novo usuário registrado e confirmado por token: {login_val}',
                      login_override=login_val)

            from app.services.email_eventos import notificar_usuario_cadastrado
            notificar_usuario_cadastrado({
                'id': uid,
                'login': login_val,
                'email': email,
                'nivel_acesso': 'Liberacao',
            }, responsavel='auto cadastro confirmado por token de e-mail')

            _limpar_cadastro_pendente()
            flash('Conta criada e e-mail confirmado! Aguarde a liberação do administrador.', 'success')
            return redirect(url_for('auth.login'))

        # Etapa 1: usuário preenche dados e o sistema envia token
        login_val = request.form.get('login', '').strip()
        senha_texto = request.form.get('senha', '')
        email = request.form.get('email', '').strip().lower()

        if len(login_val) < 3:
            flash('Login deve ter ao menos 3 caracteres.', 'error')
            return render_template('auth/registrar.html')

        if not email:
            flash('Informe um e-mail válido. Ele será usado para receber o token de confirmação.', 'error')
            return render_template('auth/registrar.html')

        if len(senha_texto) < 6:
            flash('Senha deve ter ao menos 6 caracteres.', 'error')
            return render_template('auth/registrar.html')

        existe = query("SELECT id FROM usuarios WHERE login = %s OR email = %s", (login_val, email), fetchone=True)
        if existe:
            flash('Este login ou e-mail já está em uso.', 'error')
            return render_template('auth/registrar.html')

        token = f"{secrets.randbelow(1000000):06d}"
        expira_em = time.time() + 300
        hash_senha = bcrypt.hashpw(senha_texto.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

        session['cadastro_pendente'] = {
            'login': login_val,
            'email': email,
            'senha_hash': hash_senha,
            'token_hash': _hash_token(token),
            'expira_em': expira_em,
            'criado_em': time.time(),
        }
        session.modified = True

        from app.services.email_eventos import enviar_token_cadastro
        enviado = enviar_token_cadastro(email, login_val, token, minutos=5)
        if not enviado:
            _limpar_cadastro_pendente()
            flash('Não consegui enviar o token para este e-mail. Verifique a configuração SMTP ou tente novamente.', 'error')
            return render_template('auth/registrar.html')

        flash('Enviamos um token para o e-mail informado. Digite o código em até 5 minutos.', 'success')
        return render_template(
            'auth/registrar.html',
            token_pendente=True,
            email=email,
            login=login_val,
            token_expira_epoch=int(expira_em),
        )

    # GET: se havia um cadastro pendente mas expirou, limpa.
    if pendente and time.time() > float(pendente.get('expira_em', 0)):
        _limpar_cadastro_pendente()
        pendente = None

    if pendente:
        return render_template(
            'auth/registrar.html',
            token_pendente=True,
            email=pendente.get('email'),
            login=pendente.get('login'),
            token_expira_epoch=int(pendente.get('expira_em', 0)),
        )

    return render_template('auth/registrar.html')
