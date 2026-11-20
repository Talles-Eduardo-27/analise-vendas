"""Cria o banco SQLite vendas.db a partir dos CSVs e mostra as respostas das perguntas.

Uso:
    python carregar_banco.py            # cria o banco e roda sql/03_perguntas.sql
    python carregar_banco.py --so-banco # só cria o banco
"""
import csv
import os
import re
import sqlite3
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
BANCO = os.path.join(AQUI, "vendas.db")


def ler_csv(nome):
    with open(os.path.join(AQUI, "dados", nome), encoding="utf-8") as f:
        leitor = csv.reader(f)
        next(leitor)  # cabeçalho
        for linha in leitor:
            yield [None if v == "" else v for v in linha]


def criar_banco():
    if os.path.exists(BANCO):
        os.remove(BANCO)
    con = sqlite3.connect(BANCO)
    with open(os.path.join(AQUI, "sql", "01_criar_tabelas.sql"), encoding="utf-8") as f:
        con.executescript(f.read())
    tabelas = {
        "lojas": ("lojas.csv", 4),
        "produtos": ("produtos.csv", 5),
        "clientes": ("clientes.csv", 4),
        "pedidos_brutos": ("pedidos.csv", 7),
        "itens_pedido": ("itens_pedido.csv", 4),
    }
    for tabela, (arquivo, n) in tabelas.items():
        marcas = ",".join("?" * n)
        con.executemany(f"INSERT INTO {tabela} VALUES ({marcas})", ler_csv(arquivo))
    with open(os.path.join(AQUI, "sql", "02_limpeza.sql"), encoding="utf-8") as f:
        con.executescript(f.read())
    con.commit()
    return con


def perguntas(con):
    with open(os.path.join(AQUI, "sql", "03_perguntas.sql"), encoding="utf-8") as f:
        texto = f.read()
    blocos = re.split(r"\n(?=-- P\d+\.)", texto)
    for bloco in blocos:
        if not re.match(r"-- P\d+\.", bloco):
            continue
        titulo = bloco.splitlines()[0][3:]
        sql = bloco.strip().rstrip(";")
        cur = con.execute(sql)
        cols = [c[0] for c in cur.description]
        linhas = cur.fetchall()
        print(f"\n{titulo}  ({len(linhas)} linhas)")
        print(" | ".join(cols))
        for linha in linhas[:8]:
            print(" | ".join(str(v) for v in linha))
        if len(linhas) > 8:
            print("...")


if __name__ == "__main__":
    con = criar_banco()
    n_brutos = con.execute("SELECT COUNT(*) FROM pedidos_brutos").fetchone()[0]
    n_limpos = con.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]
    print(f"Banco criado: {n_brutos} linhas brutas, {n_limpos} pedidos depois da limpeza.")
    if "--so-banco" not in sys.argv:
        perguntas(con)
    con.close()
