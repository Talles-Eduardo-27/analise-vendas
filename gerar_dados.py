"""Gera os dados sintéticos da Açaí Jangada, uma rede fictícia de 3 lojas em Fortaleza.

Nenhum dado é real. Os padrões abaixo foram colocados de propósito, para a análise ter o que encontrar:
- sazonalidade: mais vendas no 2º semestre e nas férias; menos na quadra chuvosa (mar a mai)
- sexta a domingo e fim de tarde com mais pedidos
- canal próprio no WhatsApp crescendo a partir de set/2025 (lançamento do cardápio digital)
- reajuste de preço do açaí em mar/2026
- Meireles com ticket maior; Benfica acompanha o calendário da universidade
- Parangaba fechada 7 dias em mai/2026 (reforma)
Também há problemas de qualidade (pedidos duplicados, canal escrito de jeitos diferentes,
pagamento vazio, pedidos cancelados) para praticar a limpeza.

Uso: python gerar_dados.py   (sempre gera os mesmos dados: semente fixa)
"""
import csv
import datetime as dt
import math
import os
import random

random.seed(27)
PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados")
INICIO, FIM = dt.date(2025, 1, 1), dt.date(2026, 10, 31)

LOJAS = [
    # id, nome, bairro, inauguração, pedidos/dia de base
    (1, "Meireles", "Meireles", "2021-03-10", 24),
    (2, "Parangaba", "Parangaba", "2022-08-05", 32),
    (3, "Benfica", "Benfica", "2023-02-15", 20),
]
BAIRROS = {
    1: ["Meireles", "Aldeota", "Mucuripe", "Praia de Iracema", "Varjota", "Cocó"],
    2: ["Parangaba", "Itaperi", "Serrinha", "Vila Peri", "Maraponga", "Montese", "Jóquei Clube"],
    3: ["Benfica", "Fátima", "Jardim América", "Damas", "Parquelândia", "José Bonifácio", "Centro"],
}

# id, nome, categoria, preço até fev/2026, custo unitário
PRODUTOS = [
    (1, "Açaí 300 ml", "Açaí", 14.00, 5.20),
    (2, "Açaí 500 ml", "Açaí", 20.00, 7.80),
    (3, "Açaí 700 ml", "Açaí", 26.00, 10.50),
    (4, "Barca de açaí 1 L", "Açaí", 42.00, 17.00),
    (5, "Creme de cupuaçu 500 ml", "Cremes", 22.00, 8.50),
    (6, "Creme de ninho 500 ml", "Cremes", 22.00, 8.80),
    (7, "Combo casal (2 × 500 ml)", "Combos", 36.00, 15.60),
    (8, "Combo família (barca + 2 × 300 ml)", "Combos", 62.00, 27.40),
    (9, "Adicional Nutella", "Adicionais", 6.00, 2.40),
    (10, "Adicional morango", "Adicionais", 4.00, 1.50),
    (11, "Adicional paçoca", "Adicionais", 2.50, 0.70),
    (12, "Adicional leite em pó", "Adicionais", 2.50, 0.80),
    (13, "Água mineral 500 ml", "Bebidas", 4.00, 1.20),
    (14, "Suco de cajá 400 ml", "Bebidas", 9.00, 2.80),
    (15, "Refrigerante lata", "Bebidas", 6.00, 2.90),
]
REAJUSTE = dt.date(2026, 3, 1)  # açaí, cremes e combos sobem 8%
PRINCIPAIS = [1, 2, 3, 4, 5, 6, 7, 8]

MES = {1: 1.12, 2: 1.02, 3: 0.86, 4: 0.82, 5: 0.88, 6: 0.95, 7: 1.10, 8: 1.04, 9: 1.08, 10: 1.12, 11: 1.12, 12: 1.20}
SEMANA = [0.78, 0.84, 0.90, 0.95, 1.15, 1.35, 1.30]  # seg..dom
SEMANA_BENFICA = [0.95, 1.00, 1.05, 1.05, 1.15, 1.00, 0.80]
HORAS = list(range(12, 23))
PESO_HORA = {
    "loja": [5, 7, 8, 11, 13, 13, 12, 11, 9, 6, 5],
    "entrega": [3, 4, 4, 6, 8, 10, 13, 15, 15, 12, 10],
    "benfica": [6, 9, 12, 14, 14, 12, 10, 8, 6, 5, 4],
}
FECHADO = {dt.date(2025, 1, 1), dt.date(2025, 12, 25), dt.date(2026, 1, 1)}
REFORMA = (2, dt.date(2026, 5, 12), dt.date(2026, 5, 18))


def poisson(lam):
    # Knuth, suficiente para lam < 100
    l, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= random.random()
        if p <= l:
            return k
        k += 1


def escolhe(opcoes, pesos):
    return random.choices(opcoes, weights=pesos, k=1)[0]


def preco(pid, dia):
    p = PRODUTOS[pid - 1][3]
    if dia >= REAJUSTE and PRODUTOS[pid - 1][2] in ("Açaí", "Cremes", "Combos"):
        p = round(p * 1.08 * 2) / 2  # arredonda para R$ 0,50
    return p


def mix_canal(loja, dia):
    """Probabilidade de cada canal no dia: balcão, iFood, WhatsApp."""
    meses = (dia.year - 2025) * 12 + dia.month - 9  # 0 em set/2025
    zap = 0.06 if meses < 0 else min(0.24, 0.06 + 0.03 * meses)
    ifood = 0.32 - max(0.0, zap - 0.06) * 0.67
    balcao = 1 - zap - ifood
    if loja == 1:
        ifood += 0.05; balcao -= 0.05
    if loja == 3:
        ifood -= 0.06; balcao += 0.06
    if dia.month in (3, 4, 5):  # chuva: mais gente pede em casa
        balcao -= 0.06; ifood += 0.035; zap += 0.025
    return balcao, ifood, zap


def main():
    os.makedirs(PASTA, exist_ok=True)
    clientes = []          # id, loja, bairro, data_cadastro
    fidelidade = {1: [], 2: [], 3: []}  # (id, peso) por loja
    pedidos, itens = [], []
    pid = 100000

    dia = INICIO
    while dia <= FIM:
        meses_desde_inicio = (dia.year - 2025) * 12 + dia.month - 1
        for loja, _, _, _, base in LOJAS:
            if dia in FECHADO:
                continue
            if loja == REFORMA[0] and REFORMA[1] <= dia <= REFORMA[2]:
                continue
            fator = MES[dia.month] * (1 + 0.006 * meses_desde_inicio)
            fator *= (SEMANA_BENFICA if loja == 3 else SEMANA)[dia.weekday()]
            if loja == 3 and (dia.month in (1, 7) or (dia.month == 12 and dia.day > 18)):
                fator *= 0.72  # férias da universidade
            if loja == 1 and dia.month in (1, 7):
                fator *= 1.12  # turistas
            n = poisson(base * fator)
            b, f, z = mix_canal(loja, dia)
            for _ in range(n):
                canal = escolhe(["Balcão", "iFood", "WhatsApp"], [b, f, z])
                perfil = "benfica" if (loja == 3 and canal == "Balcão") else ("loja" if canal == "Balcão" else "entrega")
                hora = escolhe(HORAS, PESO_HORA[perfil])
                quando = dt.datetime(dia.year, dia.month, dia.day, hora, random.randint(0, 59), random.randint(0, 59))

                cliente = ""
                if canal == "WhatsApp" or (canal == "Balcão" and random.random() < 0.22):
                    pool = fidelidade[loja]
                    if pool and random.random() < min(0.62, 0.18 + len(pool) / 500):
                        cliente = random.choices([c for c, _ in pool], weights=[w for _, w in pool], k=1)[0]
                    else:
                        cid = 5000 + len(clientes) + 1
                        clientes.append((cid, loja, random.choice(BAIRROS[loja]), dia.isoformat()))
                        pool.append((cid, random.lognormvariate(0, 1)))
                        cliente = cid

                if canal == "Balcão":
                    pag = escolhe(["Pix", "Crédito", "Débito", "Dinheiro"], [45, 25, 22, 8])
                elif canal == "iFood":
                    pag = "Pago no app"
                else:
                    pag = escolhe(["Pix", "Crédito na entrega", "Dinheiro"], [70, 20, 10])

                cancel = {"Balcão": 0.003, "iFood": 0.03, "WhatsApp": 0.015}[canal]
                status = "cancelado" if random.random() < cancel else "concluido"

                pid += 1
                pedidos.append([pid, quando.strftime("%Y-%m-%d %H:%M:%S"), loja, canal, pag, cliente, status])

                # itens do pedido
                n_principais = escolhe([1, 2, 3, 4], [70, 22, 6, 2] if canal == "Balcão" else [55, 30, 11, 4])
                pesos = [24, 34, 14, 5, 7, 6, 6, 4]
                if loja == 1:
                    pesos = [16, 32, 19, 8, 8, 7, 6, 4]
                if canal != "Balcão":
                    pesos = [p * (1.8 if i in (6, 7) else 1) for i, p in enumerate(pesos)]
                carrinho = {}
                for _ in range(n_principais):
                    prod = escolhe(PRINCIPAIS, pesos)
                    carrinho[prod] = carrinho.get(prod, 0) + 1
                    for add, prob in ((9, 0.22), (10, 0.18), (11, 0.30), (12, 0.35)):
                        if prod <= 6 and random.random() < prob:
                            carrinho[add] = carrinho.get(add, 0) + 1
                if random.random() < (0.22 if canal == "Balcão" else 0.30):
                    beb = escolhe([13, 14, 15], [50, 30, 20])
                    carrinho[beb] = carrinho.get(beb, 0) + 1
                for prod, qtd in sorted(carrinho.items()):
                    itens.append([pid, prod, qtd, f"{preco(prod, dia):.2f}"])
        dia += dt.timedelta(days=1)

    # --- problemas de qualidade, de propósito ---
    for p in random.sample(pedidos, 6 * len(pedidos) // 1000):  # 0,6% de canal escrito diferente
        p[3] = {"iFood": random.choice(["IFOOD", "ifood ", "I-food"]), "WhatsApp": random.choice(["Whatsapp", "whatsapp", "Zap"]),
                "Balcão": random.choice(["Balcao", "balcão", "BALCÃO "])}[p[3]]
    for p in random.sample(pedidos, 4 * len(pedidos) // 1000):  # 0,4% sem forma de pagamento
        p[4] = ""
    duplicados = random.sample(pedidos, 3 * len(pedidos) // 1000)  # 0,3% exportados duas vezes
    linhas = pedidos + [list(p) for p in duplicados]
    linhas.sort(key=lambda p: (p[1], p[0]))

    def grava(nome, cab, linhas_):
        with open(os.path.join(PASTA, nome), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(cab)
            w.writerows(linhas_)

    grava("lojas.csv", ["id_loja", "nome", "bairro", "inauguracao"], [l[:4] for l in LOJAS])
    grava("produtos.csv", ["id_produto", "nome", "categoria", "preco_ate_fev26", "custo_unitario"],
          [[p[0], p[1], p[2], f"{p[3]:.2f}", f"{p[4]:.2f}"] for p in PRODUTOS])
    grava("clientes.csv", ["id_cliente", "id_loja_cadastro", "bairro", "data_cadastro"], clientes)
    grava("pedidos.csv", ["id_pedido", "data_hora", "id_loja", "canal", "forma_pagamento", "id_cliente", "status"], linhas)
    grava("itens_pedido.csv", ["id_pedido", "id_produto", "quantidade", "preco_unitario"], itens)
    print(f"{len(pedidos)} pedidos (+{len(duplicados)} duplicados), {len(itens)} itens, {len(clientes)} clientes")


if __name__ == "__main__":
    main()
