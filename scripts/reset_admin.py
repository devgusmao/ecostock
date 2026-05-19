from __future__ import annotations
import os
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
ADMIN_LOGIN = os.getenv('ADMIN_INITIAL_LOGIN', 'admin')
ADMIN_PASSWORD = os.getenv('ADMIN_INITIAL_PASSWORD', 'Admin@123')
ADMIN_EMAIL = os.getenv('ADMIN_INITIAL_EMAIL', 'admin@local')
def main() -> None:
    conn = pymysql.connect(host=HOST, port=PORT, user=USER, password=PASSWORD, database=DB_NAME, charset='utf8mb4', autocommit=True)
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO usuarios (login, email, senha_hash, nivel_acesso, ativo, can_view_audit, can_edit_stock, can_delete_items, can_add_product)
                VALUES (%s, %s, %s, 'Administrador', 1, 1, 1, 1, 1)
                ON DUPLICATE KEY UPDATE email=VALUES(email), senha_hash=VALUES(senha_hash), nivel_acesso='Administrador', ativo=1,
                    can_view_audit=1, can_edit_stock=1, can_delete_items=1, can_add_product=1
            """, (ADMIN_LOGIN, ADMIN_EMAIL, f'plaintext:{ADMIN_PASSWORD}'))
        print('Admin resetado com sucesso.')
        print(f'Usuario: {ADMIN_LOGIN}')
        print(f'Senha:   {ADMIN_PASSWORD}')
    finally:
        conn.close()
if __name__ == '__main__':
    main()
