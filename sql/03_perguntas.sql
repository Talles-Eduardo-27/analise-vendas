-- Perguntas de negócio da Açaí Jangada, respondidas em SQL (SQLite).
-- Rode depois de carregar o banco: python carregar_banco.py

-- P1. Como evoluíram faturamento, pedidos e ticket médio mês a mês?
SELECT mes,
       ROUND(SUM(valor), 2)              AS faturamento,
       COUNT(*)                          AS pedidos,
       ROUND(SUM(valor) / COUNT(*), 2)   AS ticket_medio
FROM vendas
GROUP BY mes
ORDER BY mes;

-- P2. Quanto cada loja cresceu de jan–out/2025 para jan–out/2026?
WITH por_ano AS (
    SELECT loja,
           SUM(CASE WHEN mes BETWEEN '2025-01' AND '2025-10' THEN valor END) AS fat_2025,
           SUM(CASE WHEN mes BETWEEN '2026-01' AND '2026-10' THEN valor END) AS fat_2026
    FROM vendas
    GROUP BY loja
)
SELECT loja,
       ROUND(fat_2025, 2) AS fat_2025,
       ROUND(fat_2026, 2) AS fat_2026,
       ROUND(100.0 * (fat_2026 - fat_2025) / fat_2025, 1) AS crescimento_pct
FROM por_ano
ORDER BY crescimento_pct DESC;

-- P3. Qual a participação de cada canal nos pedidos, trimestre a trimestre?
WITH base AS (
    SELECT strftime('%Y', data) || '-T' || ((CAST(strftime('%m', data) AS INTEGER) + 2) / 3) AS trimestre,
           canal,
           COUNT(*) AS pedidos
    FROM vendas
    GROUP BY 1, 2
)
SELECT trimestre, canal, pedidos,
       ROUND(100.0 * pedidos / SUM(pedidos) OVER (PARTITION BY trimestre), 1) AS participacao_pct
FROM base
ORDER BY trimestre, canal;

-- P4. Quanto sobra de cada canal depois das taxas?
-- Premissas do projeto (fictícias): iFood 26% (comissão + pagamento online), WhatsApp 0%, cartão no balcão ~2%.
WITH taxas (canal, taxa) AS (VALUES ('iFood', 0.26), ('WhatsApp', 0.0), ('Balcão', 0.02))
SELECT v.canal,
       ROUND(SUM(v.valor), 2)                        AS faturamento,
       ROUND(SUM(v.valor) * t.taxa, 2)               AS taxas,
       ROUND(SUM(v.margem_bruta) - SUM(v.valor) * t.taxa, 2) AS margem_apos_taxas,
       ROUND(100.0 * (SUM(v.margem_bruta) - SUM(v.valor) * t.taxa) / SUM(v.valor), 1) AS margem_pct
FROM vendas v
JOIN taxas t ON t.canal = v.canal
GROUP BY v.canal
ORDER BY margem_pct DESC;

-- P5. Ticket médio por loja e canal
SELECT loja, canal,
       COUNT(*)                         AS pedidos,
       ROUND(AVG(valor), 2)             AS ticket_medio
FROM vendas
GROUP BY loja, canal
ORDER BY loja, ticket_medio DESC;

-- P6. Em que dia da semana e hora entram mais pedidos? (média por dia aberto)
WITH dias AS (
    SELECT dia_semana, COUNT(DISTINCT data) AS dias_abertos FROM vendas GROUP BY dia_semana
)
SELECT v.dia_semana, v.hora,
       ROUND(1.0 * COUNT(*) / d.dias_abertos, 1) AS pedidos_por_dia
FROM vendas v
JOIN dias d USING (dia_semana)
GROUP BY v.dia_semana, v.hora
ORDER BY v.dia_semana, v.hora;

-- P7. Quais produtos trazem o faturamento? (curva ABC / Pareto)
WITH por_produto AS (
    SELECT pr.nome, pr.categoria,
           SUM(i.quantidade)                    AS unidades,
           SUM(i.quantidade * i.preco_unitario) AS faturamento
    FROM itens_pedido i
    JOIN pedidos p   ON p.id_pedido = i.id_pedido AND p.status = 'concluido'
    JOIN produtos pr ON pr.id_produto = i.id_produto
    GROUP BY pr.id_produto
)
SELECT nome, categoria, unidades,
       ROUND(faturamento, 2) AS faturamento,
       ROUND(100.0 * SUM(faturamento) OVER (ORDER BY faturamento DESC) / SUM(faturamento) OVER (), 1) AS acumulado_pct
FROM por_produto
ORDER BY faturamento DESC;

-- P8. Margem bruta por categoria (preço de venda menos custo do produto)
SELECT pr.categoria,
       ROUND(SUM(i.quantidade * i.preco_unitario), 2) AS faturamento,
       ROUND(100.0 * SUM(i.quantidade * (i.preco_unitario - pr.custo_unitario))
             / SUM(i.quantidade * i.preco_unitario), 1) AS margem_bruta_pct
FROM itens_pedido i
JOIN pedidos p   ON p.id_pedido = i.id_pedido AND p.status = 'concluido'
JOIN produtos pr ON pr.id_produto = i.id_produto
GROUP BY pr.categoria
ORDER BY faturamento DESC;

-- P9. Clientes do WhatsApp voltam? (% de compras seguidas de outra em até 30 dias)
WITH compras AS (
    SELECT id_cliente, data,
           LEAD(data) OVER (PARTITION BY id_cliente ORDER BY data_hora) AS proxima
    FROM vendas
    WHERE canal = 'WhatsApp' AND id_cliente IS NOT NULL
)
SELECT COUNT(*) AS compras,
       ROUND(100.0 * SUM(CASE WHEN julianday(proxima) - julianday(data) <= 30 THEN 1 ELSE 0 END) / COUNT(*), 1)
           AS voltaram_em_30_dias_pct
FROM compras
WHERE data <= '2026-09-30';  -- só compras com 30 dias de observação depois

-- P10. Houve dias sem venda? (calendário completo x dias com pedido)
WITH RECURSIVE calendario (dia) AS (
    SELECT '2025-01-01'
    UNION ALL
    SELECT DATE(dia, '+1 day') FROM calendario WHERE dia < '2026-10-31'
)
SELECT l.nome AS loja, c.dia
FROM calendario c
CROSS JOIN lojas l
LEFT JOIN (SELECT DISTINCT id_loja, data FROM vendas) v
       ON v.id_loja = l.id_loja AND v.data = c.dia
WHERE v.data IS NULL
ORDER BY l.nome, c.dia;

-- P11. O reajuste de mar/2026 derrubou as vendas de açaí?
-- Compara mar–out/2025 com mar–out/2026, para não misturar sazonalidade.
SELECT CASE WHEN p.data < '2026-01-01' THEN 'mar–out/2025' ELSE 'mar–out/2026' END AS periodo,
       ROUND(AVG(i.preco_unitario), 2)                                AS preco_medio,
       SUM(i.quantidade)                                              AS unidades,
       ROUND(1.0 * SUM(i.quantidade) / COUNT(DISTINCT p.id_pedido), 3) AS unidades_por_pedido
FROM itens_pedido i
JOIN pedidos p   ON p.id_pedido = i.id_pedido AND p.status = 'concluido'
JOIN produtos pr ON pr.id_produto = i.id_produto AND pr.categoria = 'Açaí'
WHERE strftime('%m', p.data) BETWEEN '03' AND '10'
GROUP BY 1;
