# 🍧 Análise de vendas · Açaí Jangada

Análise de 22 meses de vendas de uma rede **fictícia** de açaí com 3 lojas em Fortaleza (Meireles, Parangaba e Benfica):
limpeza dos dados, perguntas de negócio em SQL e Python, relatório em Excel e painel web interativo.

🔗 **Painel ao vivo:** https://talles-eduardo-27.github.io/analise-vendas/
📓 **Análise completa:** [analise.ipynb](analise.ipynb) · 📊 **Excel:** [excel/relatorio_vendas.xlsx](excel/relatorio_vendas.xlsx) · 🗄️ **SQL:** [sql/](sql)

> Feito com IA (Claude) e revisado por mim, como estudo do caminho completo de uma análise de dados.
> Os dados são sintéticos (gerados por `gerar_dados.py`) e não representam nenhuma empresa real.

![Faturamento mensal](graficos/faturamento_mensal.png)

## Perguntas de negócio

1. Como evoluíram faturamento, pedidos e ticket médio?
2. Qual loja cresceu mais?
3. O canal próprio no WhatsApp, lançado em set/2025, ganhou espaço do iFood?
4. Quanto sobra de cada canal depois das taxas?
5. Em que dias e horários entram os pedidos?
6. Quais produtos trazem o faturamento (curva ABC)?
7. Os clientes do WhatsApp voltam?
8. Há dias sem venda ou outras anomalias?
9. O reajuste de preço de mar/2026 derrubou as vendas?

## Principais resultados

- **R$ 2,42 milhões** em 54.563 pedidos concluídos, ticket médio de **R$ 44,30**.
- De jan–out/2025 para jan–out/2026 o faturamento cresceu **13,7%** (Benfica 18,1%, Meireles 15,1%, Parangaba 10,2%).
- A quadra chuvosa (março a maio) vende **18,8% menos** que a média dos outros meses.
- O WhatsApp foi de **7%** dos pedidos (jan–ago/2025) para **24%** em out/2026; o iFood caiu de 33% para 19%.
- Depois do custo dos produtos e das taxas, sobram **61,7%** de cada venda no WhatsApp contra **34,9%** no iFood:
  cada R$ 100 que migram de um canal para o outro deixam cerca de **R$ 27** a mais na loja.
- Sexta a domingo vendem **32% a mais** por dia que segunda a quinta; o pico é sábado às 19h.
- **7 de 15 produtos** fazem 81% do faturamento.
- O reajuste de mar/2026 subiu o preço médio do açaí em 7,6%, e as unidades vendidas ainda cresceram 7,3%.
- A Parangaba ficou 7 dias sem vendas em maio/2026 (nos dados não há o motivo: viraria pergunta para o dono).

![Participação dos canais](graficos/canais.png)

**Recomendações:** divulgar o WhatsApp nos canais próprios (é o que mais deixa margem), reforçar a equipe de sexta a
domingo das 17h às 21h, fazer campanhas de entrega na quadra chuvosa e registrar o motivo de dias fechados.

## Como foi feito

| Etapa | Ferramenta | Arquivo |
|---|---|---|
| Gerar os dados sintéticos | Python | `gerar_dados.py` |
| Limpar os dados | SQL (views) e pandas | `sql/02_limpeza.sql`, `analise.ipynb` |
| Responder as perguntas | SQL: CTEs, funções de janela, CTE recursiva | `sql/03_perguntas.sql` |
| Analisar e fazer gráficos | pandas e matplotlib | `analise.ipynb` |
| Relatório para o dono | Excel: SOMASES, ÍNDICE/CORRESP, validação de dados, formatação condicional, gráficos | `excel/relatorio_vendas.xlsx` |
| Painel interativo | HTML, CSS e JavaScript puro (gráficos em SVG, sem bibliotecas) | `docs/` |

O notebook confere o resultado com o SQL no final: faturamento e quantidade de pedidos batem nos dois.

### Problemas de qualidade tratados

- 165 pedidos exportados duas vezes
- o canal escrito de 12 jeitos diferentes (`IFOOD`, `ifood `, `Zap`, `BALCÃO `...)
- 220 pedidos sem forma de pagamento
- 684 pedidos cancelados, que ficam fora do faturamento

## Como rodar

```bash
pip install -r requirements.txt
python gerar_dados.py        # recria os CSVs (semente fixa: sempre os mesmos dados)
python carregar_banco.py     # cria vendas.db e mostra as respostas das perguntas em SQL
jupyter notebook analise.ipynb
python gerar_excel.py        # recria o relatório em Excel
python exportar_painel.py    # recria docs/dados.json, usado pelo painel
```

## Estrutura

```
dados/              CSVs brutos: lojas, produtos, clientes, pedidos e itens
sql/                criação das tabelas, limpeza e perguntas de negócio
analise.ipynb       análise completa em Python
graficos/           gráficos gerados pelo notebook
excel/              relatório em Excel
docs/               painel web (GitHub Pages)
```

## Próximos passos

- Refazer o painel no Power BI, que está no meu plano de estudos.
- Prever o faturamento dos próximos meses com uma série temporal simples.

---

Projeto de portfólio de [Talles Eduardo](https://github.com/Talles-Eduardo-27).
