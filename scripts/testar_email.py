"""
Teste manual do e-mail do EcoStock.

Como usar:
  1) Preencha o .env com MAIL_USERNAME, MAIL_PASSWORD, MAIL_DEFAULT_SENDER e ADMIN_EMAIL.
  2) Rode: py scripts\testar_email.py
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from flask_mail import Message  # noqa: E402
from app import create_app, mail  # noqa: E402


def main():
    app = create_app()

    with app.app_context():
        destino = app.config.get("ADMIN_EMAIL") or app.config.get("MAIL_USERNAME")
        if not destino:
            raise RuntimeError("Configure ADMIN_EMAIL ou MAIL_USERNAME no arquivo .env.")

        msg = Message(
            subject="✅ EcoStock v9 — Teste de e-mail",
            recipients=[destino],
            body=(
                "Se você recebeu esta mensagem, o SMTP do EcoStock está funcionando.\n\n"
                "Agora os alertas automáticos de validade podem ser enviados pelo scheduler."
            ),
        )
        mail.send(msg)
        print(f"E-mail de teste enviado para: {destino}")


if __name__ == "__main__":
    main()
