from __future__ import annotations
import os, subprocess, sys
from pathlib import Path
import pymysql
from dotenv import load_dotenv
BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / '.env')
HOST = os.getenv('DB_HOST', 'localhost')
PORT = int(os.getenv('DB_PORT', '3306'))
USER = os.getenv('DB_USER', 'root')
PASSWORD = os.getenv('DB_PASSWORD', '')
DB_NAME = os.getenv('DB_NAME', 'ecostock_db')
def main() -> None:
    if os.getenv('ECOSTOCK_CONFIRM_DROP') != 'SIM':
        raise SystemExit('Protecao ativa. Rode pelo arquivo 00_RECRIAR_BANCO_LIMPO.bat para confirmar.')
    conn = pymysql.connect(host=HOST, port=PORT, user=USER, password=PASSWORD, charset='utf8mb4', autocommit=True)
    try:
        with conn.cursor() as cur:
            cur.execute(f"DROP DATABASE IF EXISTS `{DB_NAME}`")
            print(f'Banco apagado: {DB_NAME}')
    finally:
        conn.close()
    subprocess.check_call([sys.executable, str(BASE_DIR / 'scripts' / 'init_db.py')])
    subprocess.check_call([sys.executable, str(BASE_DIR / 'scripts' / 'reset_admin.py')])
    print('Banco recriado limpo com admin padrao.')
if __name__ == '__main__':
    main()
