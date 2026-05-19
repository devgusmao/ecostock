"""
Blueprint: Dashboard (página inicial e visão gerencial)
"""
from flask import Blueprint, render_template
from flask_login import login_required, current_user

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/')
@login_required
def index():
    return render_template('dashboard/index.html', usuario=current_user.login)


@dashboard_bp.route('/gestor')
@login_required
def gestor():
    if current_user.is_liberacao():
        return render_template('dashboard/bloqueado.html')
    return render_template('dashboard/gestor.html', usuario=current_user.login)
