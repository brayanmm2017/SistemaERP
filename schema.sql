CREATE TABLE IF NOT EXISTS produtos (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    nome        TEXT    NOT NULL,
    sku         TEXT    UNIQUE NOT NULL,
    descricao   TEXT,
    preco       REAL    NOT NULL CHECK(preco >= 0),
    quantidade  INTEGER NOT NULL DEFAULT 0 CHECK(quantidade >= 0),
    localizacao TEXT,
    data_adicao TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- VENDAS E NOTAS
-- ============================================================
CREATE TABLE IF NOT EXISTS vendas (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente_nome      TEXT,
    cliente_documento TEXT,
    forma_pagamento   TEXT    NOT NULL DEFAULT 'Dinheiro',
    subtotal          REAL    NOT NULL CHECK(subtotal >= 0),
    desconto          REAL    NOT NULL DEFAULT 0 CHECK(desconto >= 0),
    total             REAL    NOT NULL CHECK(total >= 0),
    observacao        TEXT,
    status            TEXT    NOT NULL DEFAULT 'concluida'
                      CHECK(status IN ('concluida', 'cancelada')),
    data_venda        TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    data_cancelamento TIMESTAMP
);

-- Guarda nome/SKU/preço no momento da venda: a nota não muda se o produto for editado ou excluído.
CREATE TABLE IF NOT EXISTS venda_itens (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    venda_id       INTEGER NOT NULL REFERENCES vendas(id) ON DELETE CASCADE,
    produto_id     INTEGER REFERENCES produtos(id) ON DELETE SET NULL,
    servico_id     INTEGER REFERENCES servicos(id) ON DELETE SET NULL,
    nome           TEXT    NOT NULL,
    sku            TEXT    NOT NULL,
    preco_unitario REAL    NOT NULL,
    quantidade     INTEGER NOT NULL CHECK(quantidade > 0),
    subtotal       REAL    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_vendas_data ON vendas(data_venda);
CREATE INDEX IF NOT EXISTS idx_itens_venda ON venda_itens(venda_id);

-- Dados da empresa emitente (aparecem na nota)
CREATE TABLE IF NOT EXISTS configuracoes (
    chave TEXT PRIMARY KEY,
    valor TEXT
);


-- ============================================================
-- SERVIÇOS (não têm estoque)
-- ============================================================
CREATE TABLE IF NOT EXISTS servicos (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    nome        TEXT    NOT NULL,
    descricao   TEXT,
    preco       REAL    NOT NULL CHECK(preco >= 0),
    ativo       INTEGER NOT NULL DEFAULT 1,
    data_adicao TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
