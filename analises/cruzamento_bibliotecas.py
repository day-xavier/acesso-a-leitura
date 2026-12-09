# %% [markdown]
# # Cruzamento do Censo com o cadastro de bibliotecas (SNBP)
#
# O cadastro do SNBP não tem código IBGE: cada biblioteca só traz o nome do
# estado e do município, em maiúsculas ("PERNAMBUCO", "RECIFE"). Por isso o
# cruzamento com o Censo é feito pelo par estado + município, depois de
# padronizar a escrita dos dois lados.
#
# Resultado: a tabela limpa do Censo com o número de bibliotecas de cada
# município do Nordeste, usada nas perguntas 1, 3 e 4.

# %%
import unicodedata

import pandas as pd

PASTA = "data/"

censo = pd.read_csv(PASTA + "censo2022_nordeste_limpo.csv", dtype={"cod_ibge": str})
snbp = pd.read_csv(PASTA + "cadastrodebibliotecas-snbp2025-2026.csv", dtype=str)
snbp = snbp.rename(columns={
    snbp.columns[0]: "regiao",
    "UF": "estado",
    "NOME MUNICIPIO": "municipio",
    "TIPO BIBLIOTECA": "tipo",
})
bibliotecas = snbp[snbp["regiao"] == "Nordeste"].copy()

# %% [markdown]
# ## Padronização dos nomes
# Os dois lados viram maiúsculas, sem acento, sem apóstrofo e sem hífen.
# Assim "Olho d'Água" e "OLHO D AGUA" passam a ser o mesmo texto.

# %%
def padronizar(texto):
    sem_acento = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    sem_acento = sem_acento.upper().replace("'", " ").replace("-", " ")
    return " ".join(sem_acento.split())


censo["chave"] = censo["estado"].map(padronizar) + "|" + censo["municipio"].map(padronizar)
bibliotecas["chave"] = bibliotecas["estado"].map(padronizar) + "|" + bibliotecas["municipio"].map(padronizar)

# %% [markdown]
# ## Correção manual das grafias diferentes
# Quatro municípios são escritos de forma diferente no SNBP e no IBGE.
# Trocamos a grafia do SNBP pela oficial do IBGE.

# %%
grafias_snbp_para_ibge = {
    "RIO GRANDE DO NORTE|ACU": "RIO GRANDE DO NORTE|ASSU",
    "RIO GRANDE DO NORTE|ARES": "RIO GRANDE DO NORTE|AREZ",
    "BAHIA|LAFAYETE COUTINHO": "BAHIA|LAFAIETE COUTINHO",
    "BAHIA|LAGEDO DO TABOCAL": "BAHIA|LAJEDO DO TABOCAL",
}
bibliotecas["chave"] = bibliotecas["chave"].replace(grafias_snbp_para_ibge)

sem_par = set(bibliotecas["chave"]) - set(censo["chave"])
print("Municípios do SNBP sem par no Censo:", sorted(sem_par) or "nenhum")

# %% [markdown]
# ## Contagem por município e junção
# Município que não aparece no SNBP fica com 0 bibliotecas (e não vazio).
# `bibliotecas_por_100mil` permite comparar cidades de tamanhos diferentes.

# %%
contagem = (
    bibliotecas.assign(
        publicas=bibliotecas["tipo"].str.upper().str.startswith("P"),
        comunitarias=bibliotecas["tipo"].str.upper().str.startswith("C"),
    )
    .groupby("chave")
    .agg(n_bibliotecas=("chave", "size"), n_publicas=("publicas", "sum"), n_comunitarias=("comunitarias", "sum"))
    .reset_index()
)

resultado = censo.merge(contagem, on="chave", how="left").drop(columns="chave")
colunas_contagem = ["n_bibliotecas", "n_publicas", "n_comunitarias"]
resultado[colunas_contagem] = resultado[colunas_contagem].fillna(0).astype(int)

resultado["tem_biblioteca"] = resultado["n_bibliotecas"] > 0
resultado["bibliotecas_por_100mil"] = (resultado["n_bibliotecas"] / resultado["populacao"] * 100_000).round(2)

# %% [markdown]
# ## Conferência
# Esperado: 1.794 municípios, todas as 1.655 bibliotecas do Nordeste contadas
# e cerca de 705 municípios sem nenhuma biblioteca.

# %%
print("Municípios:", len(resultado))
print("Bibliotecas no SNBP (Nordeste):", len(bibliotecas))
print("Bibliotecas contadas no resultado:", resultado["n_bibliotecas"].sum())
print("Municípios sem biblioteca:", (~resultado["tem_biblioteca"]).sum())
print(resultado[["municipio", "uf", "populacao", "n_bibliotecas", "bibliotecas_por_100mil"]].head())

# %%
resultado.to_csv(PASTA + "nordeste_censo_bibliotecas.csv", index=False, encoding="utf-8")
