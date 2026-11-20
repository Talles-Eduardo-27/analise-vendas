-- Tabelas da Açaí Jangada (SQLite). Os dados brutos vêm dos CSVs da pasta dados/.
-- Os pedidos entram SEM chave primária de propósito: o arquivo bruto tem pedidos duplicados,
-- e a limpeza acontece em 02_limpeza.sql.

DROP TABLE IF EXISTS lojas;
CREATE TABLE lojas (
    id_loja      INTEGER PRIMARY KEY,
    nome         TEXT NOT NULL,
    bairro       TEXT NOT NULL,
    inauguracao  DATE
);

DROP TABLE IF EXISTS produtos;
CREATE TABLE produtos (
    id_produto       INTEGER PRIMARY KEY,
    nome             TEXT NOT NULL,
    categoria        TEXT NOT NULL,
    preco_ate_fev26  REAL NOT NULL,
    custo_unitario   REAL NOT NULL
);

DROP TABLE IF EXISTS clientes;
CREATE TABLE clientes (
    id_cliente        INTEGER PRIMARY KEY,
    id_loja_cadastro  INTEGER REFERENCES lojas (id_loja),
    bairro            TEXT,
    data_cadastro     DATE
);

DROP TABLE IF EXISTS pedidos_brutos;
CREATE TABLE pedidos_brutos (
    id_pedido        INTEGER,
    data_hora        TEXT,
    id_loja          INTEGER,
    canal            TEXT,
    forma_pagamento  TEXT,
    id_cliente       INTEGER,
    status           TEXT
);

DROP TABLE IF EXISTS itens_pedido;
CREATE TABLE itens_pedido (
    id_pedido       INTEGER,
    id_produto      INTEGER REFERENCES produtos (id_produto),
    quantidade      INTEGER,
    preco_unitario  REAL
);

CREATE INDEX idx_itens_pedido ON itens_pedido (id_pedido);
CREATE INDEX idx_pedidos_brutos ON pedidos_brutos (id_pedido);
