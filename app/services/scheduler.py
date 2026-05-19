"""Scheduler das verificações automáticas."""
from __future__ import annotations

import atexit
import os

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

_scheduler = None


def iniciar_scheduler(app):
    global _scheduler

    debug_ativo = app.debug or os.getenv('FLASK_DEBUG', 'False').strip().lower() in {'1', 'true', 'yes', 'on', 'sim'}
    if debug_ativo and os.environ.get('WERKZEUG_RUN_MAIN') != 'true':
        app.logger.info('[Scheduler] Ignorado no processo inicial do reloader para evitar execução duplicada.')
        return None

    if _scheduler and _scheduler.running:
        return _scheduler

    if os.getenv('SCHEDULER_ENABLED', 'True').strip().lower() in {'0', 'false', 'no', 'off', 'nao', 'não'}:
        app.logger.info('[Scheduler] Desativado por SCHEDULER_ENABLED=False.')
        return None

    from app.services.notificacoes import verificar_e_enviar_alertas

    hora = int(os.getenv('ALERT_HOUR', '8'))
    minuto = int(os.getenv('ALERT_MINUTE', '0'))

    _scheduler = BackgroundScheduler(timezone='America/Sao_Paulo')
    _scheduler.add_job(
        func=verificar_e_enviar_alertas,
        args=[app],
        trigger=CronTrigger(hour=hora, minute=minuto),
        id='alerta_validade_diario',
        name='Verificação diária de validade',
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    _scheduler.start()
    atexit.register(_shutdown_scheduler)
    app.logger.info(f'[Scheduler] Verificação diária agendada para {hora:02d}:{minuto:02d}.')
    return _scheduler


def _shutdown_scheduler():
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
