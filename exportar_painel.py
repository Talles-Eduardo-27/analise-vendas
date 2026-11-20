"""Gera docs/dados.json, os dados agregados que o painel web (docs/index.html) usa."""
import json
import os

import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
p = pd.read_csv(os.path.join(AQUI, "dados/pedidos.csv"), parse_dates=["data_hora"]).drop_duplicates()
p["canal"] = p["canal"].str.strip().str.lower().map({"balcão": "Balcão", "balcao": "Balcão", "ifood": "iFood",
                                                      "i-food": "iFood", "whatsapp": "WhatsApp", "zap": "WhatsApp"})
p = p[p["status"] == "concluido"]
i = pd.read_csv(os.path.join(AQUI, "dados/itens_pedido.csv")).merge(pd.read_csv(os.path.join(AQUI, "dados/produtos.csv")), on="id_produto")
i = i[i["id_pedido"].isin(p["id_pedido"])]
i["valor"] = i["quantidade"] * i["preco_unitario"]
i["margem"] = i["quantidade"] * (i["preco_unitario"] - i["custo_unitario"])
v = p.join(i.groupby("id_pedido")[["valor", "margem"]].sum(), on="id_pedido")
v = v.merge(pd.read_csv(os.path.join(AQUI, "dados/lojas.csv"))[["id_loja", "nome"]].rename(columns={"nome": "loja"}), on="id_loja")
v["mes"] = v["data_hora"].dt.strftime("%Y-%m")
v["ano"] = v["data_hora"].dt.year
v["dia"] = v["data_hora"].dt.dayofweek  # 0 = segunda
v["hora"] = v["data_hora"].dt.hour
v["data"] = v["data_hora"].dt.date

mensal = (v.groupby(["mes", "loja", "canal"])
          .agg(pedidos=("id_pedido", "count"), faturamento=("valor", "sum"), margem=("margem", "sum"))
          .reset_index())
hora = v.groupby(["ano", "loja", "dia", "hora"]).size().rename("pedidos").reset_index()
dias = v.groupby(["ano", "loja", "dia"])["data"].nunique().rename("dias").reset_index()
# "Todas": dias em que pelo menos uma loja abriu (para a média da rede inteira por dia)
todas = v.groupby(["ano", "dia"])["data"].nunique().rename("dias").reset_index().assign(loja="Todas")
dias = pd.concat([dias, todas[["ano", "loja", "dia", "dias"]]], ignore_index=True)
i = i.merge(v[["id_pedido", "ano", "loja"]], on="id_pedido")
prod = (i.groupby(["ano", "loja", "nome"])
        .agg(faturamento=("valor", "sum"), unidades=("quantidade", "sum")).reset_index())


def linhas(df, chaves):
    out = []
    for r in df.itertuples(index=False):
        d = {}
        for k, val in zip(df.columns, r):
            if isinstance(val, float):
                val = round(val, 2)
            elif hasattr(val, "item"):
                val = val.item()
            d[chaves.get(k, k)] = val
        out.append(d)
    return out


dados = {
    "gerado_por": "exportar_painel.py",
    "taxas": {"Balcão": 0.02, "iFood": 0.26, "WhatsApp": 0.0},
    "mensal": linhas(mensal, {}),
    "hora": linhas(hora, {}),
    "dias": linhas(dias, {}),
    "produtos": linhas(prod, {"nome": "produto"}),
}
os.makedirs(os.path.join(AQUI, "docs"), exist_ok=True)
with open(os.path.join(AQUI, "docs", "dados.json"), "w", encoding="utf-8") as f:
    json.dump(dados, f, ensure_ascii=False, separators=(",", ":"))
print("ok", {k: len(val) for k, val in dados.items() if isinstance(val, list)},
      os.path.getsize(os.path.join(AQUI, "docs", "dados.json")) // 1024, "KB")
