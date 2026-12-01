"""Dados de exemplo para a versão de demonstração (só roda com DEMO_SEED=1 e banco vazio)."""
from db import get_db_connection

PRODUTOS = [
    ('Parafuso Phillips 4x40', 'PAR-001', 'Caixa com 100 un.', 0.20, 1000, 'Prateleira A1'),
    ('Prego 18x27', 'PRE-001', 'Pacote 1 kg', 18.50, 45, 'Prateleira A2'),
    ('Broca Aço Rápido 6mm', 'BRO-006', '', 5.00, 32, 'Gaveta B1'),
    ('Broca Aço Rápido 10mm', 'BRO-010', '', 8.90, 8, 'Gaveta B1'),
    ('Fita Isolante 20m', 'FIT-020', 'Preta', 7.50, 60, 'Gaveta C3'),
    ('Luva de Segurança', 'LUV-001', 'Tamanho M', 12.00, 5, 'Prateleira D1'),
    ('Disco de Corte 7"', 'DIS-007', '', 6.80, 120, 'Prateleira D2'),
    ('Cola Instantânea 20g', 'COL-020', '', 9.90, 3, 'Gaveta C1'),
]
SERVICOS = [
    ('Instalação', 'Instalação de equipamento no local', 150.00),
    ('Manutenção preventiva', 'Revisão e limpeza', 90.00),
    ('Visita técnica', 'Diagnóstico no local', 60.00),
]


def carregar_demo():
    conn = get_db_connection()
    try:
        if conn.execute('SELECT COUNT(*) FROM produtos').fetchone()[0] or \
           conn.execute('SELECT COUNT(*) FROM servicos').fetchone()[0]:
            return
        conn.executemany(
            'INSERT INTO produtos (nome, sku, descricao, preco, quantidade, localizacao) '
            'VALUES (?, ?, ?, ?, ?, ?)', PRODUTOS)
        conn.executemany(
            'INSERT INTO servicos (nome, descricao, preco, ativo) VALUES (?, ?, ?, 1)', SERVICOS)
        conn.execute("INSERT OR REPLACE INTO configuracoes (chave, valor) VALUES "
                     "('empresa_nome', 'Empresa Demonstração')")
        conn.commit()
    finally:
        conn.close()
