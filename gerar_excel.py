"""Monta excel/relatorio_vendas.xlsx a partir dos CSVs (dados agregados por dia, loja e canal).

Tudo no Resumo é fórmula (SOMASES, ÍNDICE/CORRESP, SEERRO), então o relatório recalcula
quando a loja escolhida ou as taxas da aba Premissas mudam.
"""
import os

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import ColorScaleRule, DataBarRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, "excel", "relatorio_vendas.xlsx")

# ---------- dados (mesma limpeza do notebook) ----------
p = pd.read_csv(os.path.join(AQUI, "dados/pedidos.csv"), parse_dates=["data_hora"]).drop_duplicates()
p["canal"] = p["canal"].str.strip().str.lower().map({"balcão": "Balcão", "balcao": "Balcão", "ifood": "iFood",
                                                      "i-food": "iFood", "whatsapp": "WhatsApp", "zap": "WhatsApp"})
p = p[p["status"] == "concluido"]
i = pd.read_csv(os.path.join(AQUI, "dados/itens_pedido.csv")).merge(pd.read_csv(os.path.join(AQUI, "dados/produtos.csv")), on="id_produto")
i["valor"] = i["quantidade"] * i["preco_unitario"]
i["margem"] = i["quantidade"] * (i["preco_unitario"] - i["custo_unitario"])
v = p.join(i.groupby("id_pedido")[["valor", "margem"]].sum(), on="id_pedido")
v = v.merge(pd.read_csv(os.path.join(AQUI, "dados/lojas.csv"))[["id_loja", "nome"]].rename(columns={"nome": "loja"}), on="id_loja")
v["data"] = v["data_hora"].dt.normalize()
base = (v.groupby(["data", "loja", "canal"])
        .agg(pedidos=("id_pedido", "count"), faturamento=("valor", "sum"), margem=("margem", "sum"))
        .reset_index().sort_values(["data", "loja", "canal"]))
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]

dias_abertos = v.groupby(v["data_hora"].dt.dayofweek)["data"].nunique()
grade = v.groupby([v["data_hora"].dt.dayofweek, v["data_hora"].dt.hour]).size().unstack().div(dias_abertos, axis=0)

# ---------- estilos ----------
F = "Arial"
fonte = Font(name=F, size=10)
negrito = Font(name=F, size=10, bold=True)
titulo = Font(name=F, size=16, bold=True, color="0D366B")
subtitulo = Font(name=F, size=11, bold=True, color="0D366B")
cinza = Font(name=F, size=9, color="52514E", italic=True)
entrada = Font(name=F, size=10, color="0000FF", bold=True)   # azul = valor que você pode mudar
amarelo = PatternFill("solid", start_color="FFFF00")
cab_fill = PatternFill("solid", start_color="0D366B")
cab_font = Font(name=F, size=10, bold=True, color="FFFFFF")
linha = Side(style="thin", color="D9D9D9")
borda = Border(bottom=linha)
BRL = '"R$" #,##0;("R$" #,##0);-'
BRL2 = '"R$" #,##0.00;("R$" #,##0.00);-'
INT = '#,##0;(#,##0);-'
PCT = '0.0%;(0.0%);-'


def cabecalho(ws, linha_, colunas, col0=1):
    for k, txt in enumerate(colunas):
        c = ws.cell(row=linha_, column=col0 + k, value=txt)
        c.font, c.fill = cab_font, cab_fill
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


wb = Workbook()

# ---------- Leia-me ----------
ws = wb.active
ws.title = "Leia-me"
ws.sheet_view.showGridLines = False
textos = [
    ("Relatório de vendas · Açaí Jangada", titulo),
    ("Rede fictícia de 3 lojas em Fortaleza, jan/2025 a out/2026. Dados sintéticos, feitos para estudo.", fonte),
    ("Feito com IA (Claude) e revisado por Talles Eduardo.", cinza),
    ("", fonte),
    ("Como usar", subtitulo),
    ("1. Na aba Resumo, escolha a loja na célula amarela (ou 'Todas').", fonte),
    ("2. Na aba Premissas, mude as taxas de cada canal para simular cenários.", fonte),
    ("3. Todo o Resumo recalcula sozinho: são fórmulas SOMASES, ÍNDICE/CORRESP e SEERRO sobre a aba Base.", fonte),
    ("", fonte),
    ("Legenda", subtitulo),
    ("Texto azul em fundo amarelo: valor que você pode mudar.", entrada),
    ("Texto preto: fórmula. Não precisa mexer.", fonte),
    ("", fonte),
    ("Abas", subtitulo),
    ("Resumo: indicadores, evolução mensal, canais e lojas, com gráficos.", fonte),
    ("Premissas: taxa de cada canal (fictícias).", fonte),
    ("Base: uma linha por dia, loja e canal, com taxa e sobra calculadas por fórmula.", fonte),
    ("Dia x Hora: média de pedidos por hora em cada dia da semana (mapa de calor).", fonte),
    ("", fonte),
    ("Fonte: pasta dados/ do projeto, agregada por gerar_excel.py.", cinza),
]
for k, (txt, f) in enumerate(textos, start=2):
    c = ws.cell(row=k, column=2, value=txt)
    c.font = f
ws.cell(row=12, column=2).fill = amarelo
ws.column_dimensions["A"].width = 3
ws.column_dimensions["B"].width = 100

# ---------- Premissas ----------
wp = wb.create_sheet("Premissas")
wp.sheet_view.showGridLines = False
wp["B2"] = "Premissas"; wp["B2"].font = titulo
wp["B3"] = "Taxa que cada canal cobra sobre o valor do pedido. Valores fictícios: mude para simular."; wp["B3"].font = cinza
cabecalho(wp, 5, ["Canal", "Taxa", "De onde vem"], col0=2)
premissas = [
    ("Balcão", 0.02, "Média estimada das maquininhas de cartão (Pix e dinheiro não pagam taxa)"),
    ("iFood", 0.26, "Comissão do plano com entrega + pagamento online (estimativa fictícia)"),
    ("WhatsApp", 0.0, "Canal próprio: sem comissão"),
]
for k, (canal, taxa, fonte_txt) in enumerate(premissas, start=6):
    wp.cell(row=k, column=2, value=canal).font = fonte
    c = wp.cell(row=k, column=3, value=taxa)
    c.font, c.fill, c.number_format = entrada, amarelo, '0.0%'
    wp.cell(row=k, column=4, value=fonte_txt).font = cinza
wp.column_dimensions["A"].width = 3
wp.column_dimensions["B"].width = 14
wp.column_dimensions["C"].width = 10
wp.column_dimensions["D"].width = 70
TAXAS_CANAL = "Premissas!$B$6:$B$8"
TAXAS_VALOR = "Premissas!$C$6:$C$8"

# ---------- Base ----------
wbase = wb.create_sheet("Base")
cols = ["Data", "Mês (AAAAMM)", "Ano", "Nº do mês", "Dia da semana", "Loja", "Canal", "Pedidos",
        "Faturamento (R$)", "Margem bruta (R$)", "Taxa do canal (R$)", "Sobra (R$)"]
cabecalho(wbase, 1, cols)
for r, row in enumerate(base.itertuples(index=False), start=2):
    wbase.cell(row=r, column=1, value=row.data.to_pydatetime()).number_format = "dd/mm/yyyy"
    wbase.cell(row=r, column=2, value=row.data.year * 100 + row.data.month).number_format = "0"
    wbase.cell(row=r, column=3, value=row.data.year).number_format = "0"
    wbase.cell(row=r, column=4, value=row.data.month).number_format = "0"
    wbase.cell(row=r, column=5, value=DIAS[row.data.dayofweek])
    wbase.cell(row=r, column=6, value=row.loja)
    wbase.cell(row=r, column=7, value=row.canal)
    wbase.cell(row=r, column=8, value=int(row.pedidos)).number_format = INT
    wbase.cell(row=r, column=9, value=round(float(row.faturamento), 2)).number_format = BRL2
    wbase.cell(row=r, column=10, value=round(float(row.margem), 2)).number_format = BRL2
    wbase.cell(row=r, column=11, value=f"=I{r}*INDEX({TAXAS_VALOR},MATCH(G{r},{TAXAS_CANAL},0))").number_format = BRL2
    wbase.cell(row=r, column=12, value=f"=J{r}-K{r}").number_format = BRL2
ULT = len(base) + 1
for col, w in zip("ABCDEFGHIJKL", [12, 13, 7, 10, 13, 12, 11, 9, 15, 16, 16, 13]):
    wbase.column_dimensions[col].width = w
wbase.freeze_panes = "A2"
wbase.auto_filter.ref = f"A1:L{ULT}"
for row in wbase.iter_rows(min_row=2, max_row=ULT):
    for c in row:
        c.font = fonte


def rng(col):
    return f"Base!${col}$2:${col}${ULT}"


# ---------- Resumo ----------
wr = wb.create_sheet("Resumo", 1)
wr.sheet_view.showGridLines = False
wr["B2"] = "Resumo de vendas · Açaí Jangada"; wr["B2"].font = titulo
wr["B3"] = "Dados fictícios, jan/2025 a out/2026. Escolha a loja na célula amarela."; wr["B3"].font = cinza
wr["B5"] = "Loja"; wr["B5"].font = negrito
wr["C5"] = "Todas"; wr["C5"].font, wr["C5"].fill = entrada, amarelo
dv = DataValidation(type="list", formula1='"Todas,Meireles,Parangaba,Benfica"', allow_blank=False)
wr.add_data_validation(dv); dv.add("C5")
wr["D5"] = "Critério"; wr["D5"].font = cinza
wr["E5"] = '=IF(C5="Todas","<>",C5)'; wr["E5"].font = cinza
LOJA = "$E$5"

# Indicadores
cabecalho(wr, 7, ["Indicador", "Valor"], col0=2)
kpis = [
    ("Faturamento", f"=SUMIFS({rng('I')},{rng('F')},{LOJA})", BRL),
    ("Pedidos", f"=SUMIFS({rng('H')},{rng('F')},{LOJA})", INT),
    ("Ticket médio", "=IFERROR(C8/C9,0)", BRL2),
    ("Margem depois das taxas", f"=IFERROR(SUMIFS({rng('L')},{rng('F')},{LOJA})/C8,0)", PCT),
]
for k, (nome, f_, fmt) in enumerate(kpis, start=8):
    wr.cell(row=k, column=2, value=nome).font = fonte
    c = wr.cell(row=k, column=3, value=f_)
    c.font, c.number_format, c.border = negrito, fmt, borda
    wr.cell(row=k, column=2).border = borda

# Evolução mensal
L0 = 14
wr.cell(row=L0 - 1, column=2, value="Evolução mensal").font = subtitulo
cabecalho(wr, L0, ["Mês", "Faturamento (R$)", "Pedidos", "Ticket médio (R$)", "Var. vs mesmo mês do ano anterior", "Chave (AAAAMM)"], col0=2)
NOMES_MES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
meses = sorted(base["data"].dt.year * 100 + base["data"].dt.month)
meses = sorted(set(int(m) for m in meses))
for k, mes in enumerate(meses, start=L0 + 1):
    wr.cell(row=k, column=2, value=f"{NOMES_MES[mes % 100 - 1]}/{mes // 100 % 100}").font = fonte
    chave = wr.cell(row=k, column=7, value=mes)
    chave.font, chave.number_format = cinza, "0"
    wr.cell(row=k, column=3, value=f"=SUMIFS({rng('I')},{rng('B')},G{k},{rng('F')},{LOJA})").number_format = BRL
    wr.cell(row=k, column=4, value=f"=SUMIFS({rng('H')},{rng('B')},G{k},{rng('F')},{LOJA})").number_format = INT
    wr.cell(row=k, column=5, value=f"=IFERROR(C{k}/D{k},0)").number_format = BRL2
    if k - 12 >= L0 + 1:
        wr.cell(row=k, column=6, value=f"=IFERROR(C{k}/C{k - 12}-1,0)").number_format = PCT
    else:
        wr.cell(row=k, column=6, value="sem base").font = cinza
    for col in range(3, 7):
        if wr.cell(row=k, column=col).font != cinza:
            wr.cell(row=k, column=col).font = fonte
    for col in range(2, 7):
        wr.cell(row=k, column=col).border = borda
LM = L0 + len(meses)
wr.conditional_formatting.add(f"C{L0 + 1}:C{LM}", DataBarRule(start_type="num", start_value=0, end_type="max", color="86B6EF"))

# Canais
C0 = LM + 3
wr.cell(row=C0 - 1, column=2, value="Canais").font = subtitulo
cabecalho(wr, C0, ["Canal", "Pedidos", "Participação", "Faturamento (R$)", "Taxas (R$)", "Sobra depois das taxas"], col0=2)
for k, canal in enumerate(["Balcão", "iFood", "WhatsApp"], start=C0 + 1):
    wr.cell(row=k, column=2, value=canal).font = fonte
    wr.cell(row=k, column=3, value=f"=SUMIFS({rng('H')},{rng('G')},B{k},{rng('F')},{LOJA})").number_format = INT
    wr.cell(row=k, column=4, value=f"=IFERROR(C{k}/SUM($C${C0 + 1}:$C${C0 + 3}),0)").number_format = PCT
    wr.cell(row=k, column=5, value=f"=SUMIFS({rng('I')},{rng('G')},B{k},{rng('F')},{LOJA})").number_format = BRL
    wr.cell(row=k, column=6, value=f"=SUMIFS({rng('K')},{rng('G')},B{k},{rng('F')},{LOJA})").number_format = BRL
    wr.cell(row=k, column=7, value=f"=IFERROR(SUMIFS({rng('L')},{rng('G')},B{k},{rng('F')},{LOJA})/E{k},0)").number_format = PCT
    for col in range(2, 8):
        wr.cell(row=k, column=col).border = borda
        if col > 2:
            wr.cell(row=k, column=col).font = fonte

# Lojas (sempre as três, para comparar)
S0 = C0 + 7
wr.cell(row=S0 - 1, column=2, value="Lojas: jan–out de cada ano (não depende do filtro)").font = subtitulo
cabecalho(wr, S0, ["Loja", "Faturamento jan–out/2025", "Faturamento jan–out/2026", "Crescimento"], col0=2)
for k, loja in enumerate(["Meireles", "Parangaba", "Benfica"], start=S0 + 1):
    wr.cell(row=k, column=2, value=loja).font = fonte
    wr.cell(row=k, column=3, value=f'=SUMIFS({rng("I")},{rng("F")},B{k},{rng("C")},2025,{rng("D")},"<=10")').number_format = BRL
    wr.cell(row=k, column=4, value=f'=SUMIFS({rng("I")},{rng("F")},B{k},{rng("C")},2026,{rng("D")},"<=10")').number_format = BRL
    wr.cell(row=k, column=5, value=f"=IFERROR(D{k}/C{k}-1,0)").number_format = PCT
    for col in range(2, 6):
        wr.cell(row=k, column=col).border = borda
        if col > 2:
            wr.cell(row=k, column=col).font = fonte
wr.cell(row=S0 + 4, column=2, value="A Parangaba ficou fechada de 12 a 18/05/2026 (reforma), o que pesa no crescimento dela.").font = cinza

for col, w in zip("ABCDEFG", [3, 26, 17, 16, 17, 19, 16]):
    wr.column_dimensions[col].width = w
for row in wr.iter_rows(min_row=L0, max_row=S0 + 3):
    for c in row:
        if c.value is not None and c.font == Font():
            c.font = fonte

# Gráficos
g1 = LineChart()
g1.title = "Faturamento mensal (R$)"
g1.add_data(Reference(wr, min_col=3, min_row=L0, max_row=LM), titles_from_data=True)
g1.set_categories(Reference(wr, min_col=2, min_row=L0 + 1, max_row=LM))
g1.height, g1.width = 7.5, 17
g1.legend = None
g1.y_axis.numFmt = '#,##0'
g1.y_axis.majorGridlines = None
g1.series[0].graphicalProperties.line.solidFill = "2A78D6"
g1.series[0].graphicalProperties.line.width = 28575
g1.series[0].smooth = False
g1.roundedCorners = False
g1.title.overlay = False
g1.x_axis.delete = False
g1.y_axis.delete = False
wr.add_chart(g1, "I7")

g2 = BarChart()
g2.type = "bar"
g2.title = "Sobra depois das taxas, por canal"
g2.add_data(Reference(wr, min_col=7, min_row=C0, max_row=C0 + 3), titles_from_data=True)
g2.set_categories(Reference(wr, min_col=2, min_row=C0 + 1, max_row=C0 + 3))
g2.height, g2.width = 6, 17
g2.legend = None
g2.y_axis.numFmt = '0%'
g2.y_axis.majorGridlines = None
g2.series[0].graphicalProperties.solidFill = "2A78D6"
g2.gapWidth = 120
g2.roundedCorners = False
g2.title.overlay = False
g2.x_axis.delete = False
g2.y_axis.delete = False
wr.add_chart(g2, "I24")

# ---------- Dia x Hora ----------
wd = wb.create_sheet("Dia x Hora")
wd.sheet_view.showGridLines = False
wd["B2"] = "Média de pedidos por hora (as 3 lojas)"; wd["B2"].font = titulo
wd["B3"] = "Pedidos de cada hora divididos pelos dias em que a rede abriu naquele dia da semana."; wd["B3"].font = cinza
horas = list(grade.columns)
cabecalho(wd, 5, ["Dia"] + [f"{h}h" for h in horas] + ["Total do dia"], col0=2)
for k, d in enumerate(range(7), start=6):
    wd.cell(row=k, column=2, value=DIAS[d]).font = fonte
    for j, h in enumerate(horas, start=3):
        c = wd.cell(row=k, column=j, value=round(float(grade.loc[d, h]), 2))
        c.number_format, c.font = "0.0", fonte
        c.alignment = Alignment(horizontal="center")
    ultima = get_column_letter(2 + len(horas))
    t = wd.cell(row=k, column=3 + len(horas), value=f"=SUM(C{k}:{ultima}{k})")
    t.number_format, t.font = "0", negrito
area = f"C6:{get_column_letter(2 + len(horas))}12"
wd.conditional_formatting.add(area, ColorScaleRule(start_type="min", start_color="CDE2FB", mid_type="percentile",
                                                   mid_value=50, mid_color="3987E5", end_type="max", end_color="0D366B"))
wd["B14"] = "Fonte: dados/pedidos.csv (pedidos concluídos), agregado por gerar_excel.py."; wd["B14"].font = cinza
wd.column_dimensions["A"].width = 3
wd.column_dimensions["B"].width = 12
for j in range(3, 4 + len(horas)):
    wd.column_dimensions[get_column_letter(j)].width = 7
wd.column_dimensions[get_column_letter(3 + len(horas))].width = 12

os.makedirs(os.path.dirname(SAIDA), exist_ok=True)
wb.save(SAIDA)
print("ok", SAIDA, "linhas na Base:", len(base))
