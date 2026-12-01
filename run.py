"""Ponto de entrada para uso diário: sobe o servidor local e abre o navegador."""
import os
import socket
import sqlite3
import threading
import time
import webbrowser
from datetime import date

from config import BACKUP_DIR, DATABASE, HOST, PORT
from app import app


def fazer_backup(manter=14):
    """Copia o banco uma vez por dia e guarda as últimas `manter` cópias."""
    if not os.path.exists(DATABASE):
        return
    os.makedirs(BACKUP_DIR, exist_ok=True)
    destino = os.path.join(BACKUP_DIR, f'estoque-{date.today().isoformat()}.db')
    if os.path.exists(destino):
        return
    origem = sqlite3.connect(DATABASE)
    copia = sqlite3.connect(destino)
    with copia:
        origem.backup(copia)
    copia.close()
    origem.close()
    antigos = sorted(f for f in os.listdir(BACKUP_DIR) if f.startswith('estoque-'))
    for f in antigos[:-manter]:
        os.remove(os.path.join(BACKUP_DIR, f))


def porta_em_uso(host, port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


def abrir_navegador():
    time.sleep(1.0)
    webbrowser.open(f'http://{HOST}:{PORT}/')


def main():
    url = f'http://{HOST}:{PORT}/'
    if porta_em_uso(HOST, PORT):
        # O programa já está aberto: só leva o usuário até ele.
        webbrowser.open(url)
        return

    fazer_backup()
    threading.Thread(target=abrir_navegador, daemon=True).start()
    print(f'SistEstoque rodando em {url}  (feche esta janela para encerrar)')

    try:
        from waitress import serve
        serve(app, host=HOST, port=PORT, threads=4)
    except ImportError:
        app.run(host=HOST, port=PORT, debug=False)


if __name__ == '__main__':
    main()
