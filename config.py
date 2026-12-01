"""Caminhos e configuração central do SistEstoque.

- Rodando como script (desenvolvimento): tudo fica na pasta do projeto.
- Rodando como .exe (PyInstaller): os arquivos do programa ficam dentro do
  executável e os DADOS do usuário (banco, chave, backups) ficam em
  %APPDATA%\\SistEstoque, para sobreviverem a atualizações do programa.
"""
import os
import sys
import secrets

FROZEN = getattr(sys, 'frozen', False)

# Onde estão templates/static/schema.sql
RESOURCE_DIR = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))

# Onde ficam os dados do usuário
if FROZEN:
    base = os.environ.get('APPDATA') or os.path.expanduser('~')
    DATA_DIR = os.path.join(base, 'SistEstoque')
else:
    # Na web (Render etc.) defina DATA_DIR para a pasta persistente do servidor.
    DATA_DIR = os.environ.get('DATA_DIR') or os.path.dirname(os.path.abspath(__file__))

BACKUP_DIR = os.path.join(DATA_DIR, 'backups')
os.makedirs(DATA_DIR, exist_ok=True)

DATABASE = os.path.join(DATA_DIR, 'estoque.db')
SCHEMA = os.path.join(RESOURCE_DIR, 'schema.sql')

HOST = os.environ.get('HOST', '127.0.0.1')   # local: só este computador acessa
PORT = int(os.environ.get('PORT', 5000))

# --- Modo web (demonstração) ---------------------------------------------
# APP_PASSWORD: se definida, o sistema pede esta senha antes de abrir.
# DEMO_SEED=1: se o banco estiver vazio, carrega produtos/serviços de exemplo.
APP_PASSWORD = os.environ.get('APP_PASSWORD', '')
DEMO_SEED = os.environ.get('DEMO_SEED', '') == '1'


def get_secret_key():
    """Gera uma chave aleatória na primeira execução e a reutiliza depois."""
    env_key = os.environ.get('SECRET_KEY')
    if env_key:
        return env_key
    path = os.path.join(DATA_DIR, 'secret.key')
    try:
        with open(path, 'r', encoding='utf-8') as f:
            key = f.read().strip()
            if key:
                return key
    except FileNotFoundError:
        pass
    key = secrets.token_hex(32)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(key)
    return key
