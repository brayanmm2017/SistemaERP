import sqlite3
from config import DATABASE, SCHEMA
LIMIAR_ESTOQUE_BAIXO = 10

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn

def init_db():
    conn = get_db_connection()
    with open(SCHEMA, 'r', encoding='utf-8') as f:
        conn.executescript(f.read())
    # Migração: bancos criados antes dos serviços não têm esta coluna
    cols = [r['name'] for r in conn.execute('PRAGMA table_info(venda_itens)')]
    if 'servico_id' not in cols:
        conn.execute('ALTER TABLE venda_itens ADD COLUMN servico_id INTEGER '
                     'REFERENCES servicos(id) ON DELETE SET NULL')
    conn.commit()
    conn.close()
    print('Banco de dados inicializado!')
    
# --------------------------------------------------------------
# PRODUTOS
# --------------------------------------------------------------
def criar_produto(nome, sku, descricao, preco, quantidade, localizacao):
    conn = get_db_connection()
    conn.execute(
        '''INSERT INTO produtos (nome, sku, descricao, preco, quantidade, localizacao)
           VALUES (?, ?, ?, ?, ?, ?)''',
        (nome, sku, descricao, preco, quantidade, localizacao)
    )
    conn.commit()
    conn.close()
    
def atualizar_produto(produto_id, nome, sku, descricao, preco, quantidade, localizacao):
    """Atualiza todos os campos editáveis de um produto existente."""
    conn = get_db_connection()
    conn.execute(
        '''UPDATE produtos
           SET nome = ?, sku = ?, descricao = ?, preco = ?,
               quantidade = ?, localizacao = ?
           WHERE id = ?''',
        (nome, sku, descricao, preco, quantidade, localizacao, produto_id)
    )
    conn.commit()
    conn.close()
    
def get_todos_produtos(busca=None, pagina=1, por_pagina=10):
    """
    Lista produtos com suporte a pesquisa e paginação.

    Paginação funciona com LIMIT (quantos itens) e OFFSET (a partir de qual).
    Ex.: página 2, 10 por página → LIMIT 10 OFFSET 10.

    :param busca:     String de filtro (nome ou SKU); None = sem filtro
    :param pagina:    Número da página atual (começa em 1)
    :param por_pagina: Itens por página
    :return: Tupla (lista_de_produtos, total_de_registros)
    """
    conn = get_db_connection()
    offset = (pagina - 1) * por_pagina

    if busca:
        # O % no LIKE é o curinga do SQL: 'cam%' → começa com "cam"
        # '%cam%' → contém "cam" em qualquer posição
        filtro = f'%{busca}%'
        produtos = conn.execute(
            '''SELECT * FROM produtos
               WHERE nome LIKE ? OR sku LIKE ?
               ORDER BY nome ASC
               LIMIT ? OFFSET ?''',
            (filtro, filtro, por_pagina, offset)
        ).fetchall()
        total = conn.execute(
            'SELECT COUNT(*) FROM produtos WHERE nome LIKE ? OR sku LIKE ?',
            (filtro, filtro)
        ).fetchone()[0]
    else:
        produtos = conn.execute(
            'SELECT * FROM produtos ORDER BY nome ASC LIMIT ? OFFSET ?',
            (por_pagina, offset)
        ).fetchall()
        total = conn.execute(
            'SELECT COUNT(*) FROM produtos'
        ).fetchone()[0]

    conn.close()
    return produtos, total

def get_produto_por_id(produto_id):
    """Busca e retorna um único produto pelo seu ID. Retorna None se não achar."""
    conn = get_db_connection()
    produto = conn.execute(
        'SELECT * FROM produtos WHERE id = ?', (produto_id,)
    ).fetchone()
    conn.close()
    return produto

def get_produto_por_sku(sku, excluir_id=None):
    """
    Verifica se um SKU já existe no banco de dados.
    excluir_id é usado na edição: ignoramos o próprio produto
    ao checar duplicata de SKU.

    :return: Produto encontrado ou None   
    
    """
    conn = get_db_connection()
    if excluir_id:
        produto = conn.execute(
            'SELECT id FROM produtos WHERE sku = ? AND id != ?',
            (sku, excluir_id)
        ).fetchone()
    else:
        produto = conn.execute(
            'SELECT id FROM produtos WHERE sku = ?', (sku,)
        ).fetchone()
    conn.close()
    return produto

def get_produtos_estoque_baixo():
    """
    Retorna todos os produtos com quantidade abaixo do LIMIAR_ESTOQUE_BAIXO,
    ordenados do mais crítico (menor estoque) para o menos crítico.
    """
    conn = get_db_connection()
    produtos = conn.execute(
        '''SELECT * FROM produtos
           WHERE quantidade < ?
           ORDER BY quantidade ASC''',
        (LIMIAR_ESTOQUE_BAIXO,)
    ).fetchall()
    conn.close()
    return produtos

def deletar_produto(produto_id):
    """Remove permanentemente um produto do banco de dados."""
    conn = get_db_connection()
    conn.execute('DELETE FROM produtos WHERE id = ?', (produto_id,))
    conn.commit()
    conn.close()
    
# --------------------------------------------------------------
# DASHBOARD
# --------------------------------------------------------------
def get_metricas_dashboard():
    """
    Retorna um dicionário com as métricas para o painel principal:
    - total_produtos   → quantidade de SKUs cadastrados
    - total_estoque_baixo → quantos estão abaixo do limiar
    - valor_total      → soma de (preço × quantidade) de todos os itens
    """
    conn = get_db_connection()

    total_produtos = conn.execute(
        'SELECT COUNT(*) FROM produtos'
    ).fetchone()[0]

    total_estoque_baixo = conn.execute(
        'SELECT COUNT(*) FROM produtos WHERE quantidade < ?',
        (LIMIAR_ESTOQUE_BAIXO,)
    ).fetchone()[0]

    # SUM pode retornar None se a tabela estiver vazia; usamos "or 0.0"
    valor_total = conn.execute(
        'SELECT SUM(preco * quantidade) FROM produtos'
    ).fetchone()[0] or 0.0    

    conn.close()

    return {
        'total_produtos': total_produtos,
        'total_estoque_baixo': total_estoque_baixo,
        'valor_total': valor_total,
    }
    
# --------------------------------------------------------------
# MOVIMENTAÇÕES DE ESTOQUE
# --------------------------------------------------------------
def registrar_transacao(produto_id, tipo, quantidade_transacao):
    """
    Registra uma movimentação rápida de estoque (entrada ou saída).
    Valida se há estoque suficiente antes de subtrair.

    :param tipo: 'entrada' (recebimento) ou 'saida' (venda/consumo)
    :param quantidade_transacao: Quantidade a movimentar (sempre positivo)
    :return: Tupla (sucesso: bool, mensagem: str)
    """
    conn = get_db_connection()

    produto = conn.execute(
        'SELECT quantidade, nome FROM produtos WHERE id = ?',
        (produto_id,)
    ).fetchone()

    if not produto:
        conn.close()
        return False, "Produto não encontrado."

    estoque_atual = produto['quantidade']

    if tipo == 'entrada':
        novo_estoque = estoque_atual + quantidade_transacao
        msg_tipo = "Entrada"
    elif tipo == 'saida':
        # Regra de negócio: não permitir estoque negativo
        if quantidade_transacao > estoque_atual:
            conn.close()
            return (
                False,
                f"Estoque insuficiente! Disponível: {estoque_atual} unidades."
            )
        novo_estoque = estoque_atual - quantidade_transacao
        msg_tipo = "Saída"
    else:
        conn.close()
        return False, "Tipo de transação inválido."

    conn.execute(
        'UPDATE produtos SET quantidade = ? WHERE id = ?',
        (novo_estoque, produto_id)
    )
    conn.commit()
    conn.close()

    return (
        True,
        f"{msg_tipo} de {quantidade_transacao} unidade(s) registrada. "
        f"Novo estoque: {novo_estoque} unidades."
    )


# --------------------------------------------------------------
# VENDAS E NOTAS
# --------------------------------------------------------------
FORMAS_PAGAMENTO = ['Dinheiro', 'Pix', 'Cartão de débito', 'Cartão de crédito', 'Boleto', 'Outro']


def buscar_itens_venda(termo, limite=20):
    """Produtos (com estoque) e serviços ativos para a busca da tela de venda."""
    conn = get_db_connection()
    filtro = f'%{termo}%'
    itens = []
    for r in conn.execute(
        """SELECT id, nome, sku, preco, quantidade FROM produtos
           WHERE quantidade > 0 AND (nome LIKE ? OR sku LIKE ?)
           ORDER BY nome ASC LIMIT ?""", (filtro, filtro, limite)):
        itens.append({'tipo': 'produto', 'id': r['id'], 'nome': r['nome'],
                      'codigo': r['sku'], 'preco': r['preco'], 'estoque': r['quantidade']})
    for r in conn.execute(
        """SELECT id, nome, preco FROM servicos
           WHERE ativo = 1 AND nome LIKE ? ORDER BY nome ASC LIMIT ?""", (filtro, limite)):
        itens.append({'tipo': 'servico', 'id': r['id'], 'nome': r['nome'],
                      'codigo': 'SERV-%04d' % r['id'], 'preco': r['preco'], 'estoque': None})
    conn.close()
    return itens


def criar_venda(itens, cliente_nome, cliente_documento, forma_pagamento,
                desconto, observacao):
    """
    Registra a venda, baixa o estoque dos produtos e gera a nota, tudo em uma
    única transação: ou tudo acontece, ou nada.

    :param itens: lista de (tipo, id, quantidade), tipo = 'produto' ou 'servico'.
                  O preço é sempre lido do banco (nunca do navegador).
    :return: (sucesso, mensagem, venda_id)
    """
    agrupado = {}
    for tipo, iid, qtd in itens:
        agrupado[(tipo, iid)] = agrupado.get((tipo, iid), 0) + qtd
    if not agrupado:
        return False, "Adicione ao menos um item à venda.", None

    conn = get_db_connection()
    try:
        conn.execute('BEGIN IMMEDIATE')
        linhas = []  # (tipo, registro, qtd, subtotal)
        subtotal = 0.0
        for (tipo, iid), qtd in agrupado.items():
            if tipo == 'produto':
                reg = conn.execute('SELECT * FROM produtos WHERE id = ?', (iid,)).fetchone()
                if not reg:
                    conn.rollback()
                    return False, "Um dos produtos não existe mais.", None
                if qtd > reg['quantidade']:
                    conn.rollback()
                    return False, (f"Estoque insuficiente para '{reg['nome']}'. "
                                   f"Disponível: {reg['quantidade']}."), None
            elif tipo == 'servico':
                reg = conn.execute('SELECT * FROM servicos WHERE id = ? AND ativo = 1',
                                   (iid,)).fetchone()
                if not reg:
                    conn.rollback()
                    return False, "Um dos serviços não existe ou está inativo.", None
            else:
                conn.rollback()
                return False, "Item inválido.", None
            sub = round(reg['preco'] * qtd, 2)
            subtotal += sub
            linhas.append((tipo, reg, qtd, sub))

        subtotal = round(subtotal, 2)
        if desconto < 0 or desconto > subtotal:
            conn.rollback()
            return False, "O desconto deve estar entre R$ 0,00 e o subtotal da venda.", None
        total = round(subtotal - desconto, 2)

        cur = conn.execute(
            """INSERT INTO vendas (cliente_nome, cliente_documento, forma_pagamento,
                                   subtotal, desconto, total, observacao, data_venda)
               VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now', 'localtime'))""",
            (cliente_nome, cliente_documento, forma_pagamento,
             subtotal, desconto, total, observacao)
        )
        venda_id = cur.lastrowid
        for tipo, reg, qtd, sub in linhas:
            if tipo == 'produto':
                produto_id, servico_id, codigo = reg['id'], None, reg['sku']
                conn.execute('UPDATE produtos SET quantidade = quantidade - ? WHERE id = ?',
                             (qtd, reg['id']))
            else:
                produto_id, servico_id, codigo = None, reg['id'], 'SERV-%04d' % reg['id']
            conn.execute(
                """INSERT INTO venda_itens (venda_id, produto_id, servico_id, nome, sku,
                                            preco_unitario, quantidade, subtotal)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (venda_id, produto_id, servico_id, reg['nome'], codigo,
                 reg['preco'], qtd, sub)
            )
        conn.commit()
        return True, "Venda registrada.", venda_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def listar_vendas(busca=None, data_ini=None, data_fim=None, status=None,
                  pagina=1, por_pagina=15):
    """Lista vendas filtradas. Retorna (vendas, total_registros, resumo)."""
    where, params = [], []
    if busca:
        filtro = f'%{busca}%'
        where.append('(cliente_nome LIKE ? OR cliente_documento LIKE ? OR CAST(id AS TEXT) = ?)')
        params += [filtro, filtro, busca.lstrip('0') or '0']
    if data_ini:
        where.append('date(data_venda) >= ?')
        params.append(data_ini)
    if data_fim:
        where.append('date(data_venda) <= ?')
        params.append(data_fim)
    if status in ('concluida', 'cancelada'):
        where.append('status = ?')
        params.append(status)
    cond = ('WHERE ' + ' AND '.join(where)) if where else ''

    conn = get_db_connection()
    total = conn.execute(f'SELECT COUNT(*) FROM vendas {cond}', params).fetchone()[0]
    vendas = conn.execute(
        f"""SELECT v.*, (SELECT SUM(quantidade) FROM venda_itens WHERE venda_id = v.id) AS qtd_itens
            FROM vendas v {cond}
            ORDER BY data_venda DESC, id DESC LIMIT ? OFFSET ?""",
        params + [por_pagina, (pagina - 1) * por_pagina]
    ).fetchall()
    # Resumo considera só vendas concluídas dentro do filtro
    cond_res = cond + (' AND ' if cond else 'WHERE ') + "status = 'concluida'"
    r = conn.execute(
        f'SELECT COUNT(*), COALESCE(SUM(total), 0) FROM vendas {cond_res}', params
    ).fetchone()
    conn.close()
    resumo = {
        'qtd': r[0],
        'faturado': r[1],
        'ticket_medio': (r[1] / r[0]) if r[0] else 0.0,
    }
    return vendas, total, resumo


def get_venda(venda_id):
    """Retorna (venda, itens) ou (None, [])."""
    conn = get_db_connection()
    venda = conn.execute('SELECT * FROM vendas WHERE id = ?', (venda_id,)).fetchone()
    itens = []
    if venda:
        itens = conn.execute(
            'SELECT * FROM venda_itens WHERE venda_id = ? ORDER BY id', (venda_id,)
        ).fetchall()
    conn.close()
    return venda, itens


def cancelar_venda(venda_id):
    """Cancela a venda e devolve os itens ao estoque (atomicamente)."""
    conn = get_db_connection()
    try:
        conn.execute('BEGIN IMMEDIATE')
        venda = conn.execute('SELECT status FROM vendas WHERE id = ?', (venda_id,)).fetchone()
        if not venda:
            conn.rollback()
            return False, "Venda não encontrada."
        if venda['status'] == 'cancelada':
            conn.rollback()
            return False, "Esta venda já foi cancelada."
        for it in conn.execute('SELECT produto_id, quantidade FROM venda_itens WHERE venda_id = ?',
                               (venda_id,)).fetchall():
            if it['produto_id'] is not None:
                conn.execute('UPDATE produtos SET quantidade = quantidade + ? WHERE id = ?',
                             (it['quantidade'], it['produto_id']))
        conn.execute(
            """UPDATE vendas SET status = 'cancelada',
               data_cancelamento = datetime('now', 'localtime') WHERE id = ?""",
            (venda_id,)
        )
        conn.commit()
        return True, "Venda cancelada e estoque devolvido."
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_metricas_vendas():
    """Vendas de hoje e do mês (somente concluídas), para o painel."""
    conn = get_db_connection()
    def soma(cond):
        r = conn.execute(
            f"SELECT COUNT(*), COALESCE(SUM(total),0) FROM vendas WHERE status='concluida' AND {cond}"
        ).fetchone()
        return {'qtd': r[0], 'valor': r[1]}
    m = {
        'hoje': soma("date(data_venda) = date('now','localtime')"),
        'mes': soma("strftime('%Y-%m', data_venda) = strftime('%Y-%m','now','localtime')"),
    }
    conn.close()
    return m


CONFIG_PADRAO = {
    'empresa_nome': 'Minha Empresa',
    'empresa_documento': '',
    'empresa_endereco': '',
    'empresa_telefone': '',
}


def get_configuracoes():
    conn = get_db_connection()
    cfg = dict(CONFIG_PADRAO)
    for r in conn.execute('SELECT chave, valor FROM configuracoes').fetchall():
        cfg[r['chave']] = r['valor']
    conn.close()
    return cfg


def salvar_configuracoes(valores):
    conn = get_db_connection()
    for k in CONFIG_PADRAO:
        conn.execute('INSERT OR REPLACE INTO configuracoes (chave, valor) VALUES (?, ?)',
                     (k, valores.get(k, '')))
    conn.commit()
    conn.close()



# --------------------------------------------------------------
# SERVIÇOS
# --------------------------------------------------------------
def listar_servicos(busca=None, pagina=1, por_pagina=10):
    """Retorna (servicos, total) com busca por nome/descrição e paginação."""
    conn = get_db_connection()
    offset = (pagina - 1) * por_pagina
    if busca:
        f = f'%{busca}%'
        rows = conn.execute(
            """SELECT * FROM servicos WHERE nome LIKE ? OR descricao LIKE ?
               ORDER BY nome ASC LIMIT ? OFFSET ?""", (f, f, por_pagina, offset)).fetchall()
        total = conn.execute(
            'SELECT COUNT(*) FROM servicos WHERE nome LIKE ? OR descricao LIKE ?',
            (f, f)).fetchone()[0]
    else:
        rows = conn.execute('SELECT * FROM servicos ORDER BY nome ASC LIMIT ? OFFSET ?',
                            (por_pagina, offset)).fetchall()
        total = conn.execute('SELECT COUNT(*) FROM servicos').fetchone()[0]
    conn.close()
    return rows, total


def get_servico(servico_id):
    conn = get_db_connection()
    s = conn.execute('SELECT * FROM servicos WHERE id = ?', (servico_id,)).fetchone()
    conn.close()
    return s


def criar_servico(nome, descricao, preco, ativo=1):
    conn = get_db_connection()
    conn.execute('INSERT INTO servicos (nome, descricao, preco, ativo) VALUES (?, ?, ?, ?)',
                 (nome, descricao, preco, ativo))
    conn.commit()
    conn.close()


def atualizar_servico(servico_id, nome, descricao, preco, ativo):
    conn = get_db_connection()
    conn.execute('UPDATE servicos SET nome = ?, descricao = ?, preco = ?, ativo = ? WHERE id = ?',
                 (nome, descricao, preco, ativo, servico_id))
    conn.commit()
    conn.close()


def deletar_servico(servico_id):
    """Notas antigas continuam intactas: elas guardam uma cópia do nome e do preço."""
    conn = get_db_connection()
    conn.execute('DELETE FROM servicos WHERE id = ?', (servico_id,))
    conn.commit()
    conn.close()
