-- Limpeza: tudo vira VIEW, então os dados brutos continuam intactos para conferência.

-- 1) Pedidos: remove duplicados, padroniza o canal e marca pagamento vazio
DROP VIEW IF EXISTS pedidos;
CREATE VIEW pedidos AS
WITH numerados AS (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY id_pedido ORDER BY data_hora) AS n
    FROM pedidos_brutos
)
SELECT
    id_pedido,
    data_hora,
    DATE(data_hora)                      AS data,
    strftime('%Y-%m', data_hora)         AS mes,
    CAST(strftime('%H', data_hora) AS INTEGER) AS hora,
    CAST(strftime('%w', data_hora) AS INTEGER) AS dia_semana,  -- 0 = domingo
    id_loja,
    -- atenção: o LOWER do SQLite só converte letras sem acento ('BALCÃO' vira 'balcÃo')
    CASE
        WHEN LOWER(TRIM(canal)) IN ('ifood', 'i-food')              THEN 'iFood'
        WHEN LOWER(TRIM(canal)) IN ('whatsapp', 'zap')              THEN 'WhatsApp'
        WHEN LOWER(TRIM(canal)) IN ('balcão', 'balcao', 'balcÃo')   THEN 'Balcão'
        ELSE TRIM(canal)
    END                                  AS canal,
    COALESCE(NULLIF(TRIM(forma_pagamento), ''), 'Não informado') AS forma_pagamento,
    NULLIF(id_cliente, '')               AS id_cliente,
    status
FROM numerados
WHERE n = 1;

-- 2) Vendas: um pedido concluído por linha, com o valor somado dos itens
DROP VIEW IF EXISTS vendas;
CREATE VIEW vendas AS
SELECT
    p.*,
    l.nome AS loja,
    SUM(i.quantidade * i.preco_unitario)                    AS valor,
    SUM(i.quantidade * (i.preco_unitario - pr.custo_unitario)) AS margem_bruta,
    SUM(i.quantidade)                                       AS itens
FROM pedidos p
JOIN lojas l         ON l.id_loja = p.id_loja
JOIN itens_pedido i  ON i.id_pedido = p.id_pedido
JOIN produtos pr     ON pr.id_produto = i.id_produto
WHERE p.status = 'concluido'
GROUP BY p.id_pedido;

-- 3) Conferência rápida (rode depois de criar as views)
-- SELECT COUNT(*) FROM pedidos_brutos;              -- com duplicados
-- SELECT COUNT(*) FROM pedidos;                     -- sem duplicados
-- SELECT canal, COUNT(*) FROM pedidos GROUP BY 1;   -- só 3 canais
