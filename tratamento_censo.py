# %% [markdown]
# # Pré-processamento dos dados censitários (Censo 2022)
#
# Os 4 arquivos baixados do SIDRA têm o mesmo formato, que não dá para usar direto:
# - cabeçalho em várias linhas e notas de rodapé no fim do arquivo;
# - `;` separando colunas e vírgula como separador decimal;
# - município e UF juntos na mesma coluna ("Recife (PE)");
# - colunas de filtro que só repetem "Total" (sexo, cor ou raça, idade);
# - no arquivo de renda, duas variáveis (média e mediana) uma embaixo da outra.
#
# Aqui tratamos tudo isso e juntamos os 4 arquivos em uma tabela só,
# com uma linha por município do Nordeste. Os arquivos originais não são alterados.

# %%
import pandas as pd

PASTA = "data/"


def ler_sidra(arquivo):
    bruto = pd.read_csv(
        PASTA + arquivo,
        sep=";",               
        header=None,           
        names=range(12),       
        dtype=str,             
        encoding="utf-8-sig",
    )

    inicio_variavel = bruto[0].str.startswith("Variável", na=False).cumsum()

    eh_municipio = bruto[0].str.fullmatch(r"\d{7}", na=False)

    blocos = []
    for _, bloco in bruto[eh_municipio].groupby(inicio_variavel[eh_municipio]):
        blocos.append(bloco.dropna(axis=1, how="all").reset_index(drop=True))
    return blocos


def para_numero(coluna):
    texto = coluna.str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
    return pd.to_numeric(texto, errors="coerce")


# %% [markdown]
# ## Leitura de cada arquivo
# Em cada tabela ficamos só com o código, o nome e o valor que interessa.
# As colunas de filtro (sexo, cor ou raça, idade) só têm "Total" e são descartadas.

# %%
pop = ler_sidra("censo2022_populacao.csv")[0]
pop = pop.rename(columns={0: "cod_ibge", 1: "municipio_uf", 2: "populacao"})
pop = pop[["cod_ibge", "municipio_uf", "populacao"]]

alf = ler_sidra("censo2022_alfabetizacao.csv")[0]
alf = alf.rename(columns={0: "cod_ibge", 3: "taxa_alfabetizacao"})[["cod_ibge", "taxa_alfabetizacao"]]

esc = ler_sidra("censo2022_escolaridade.csv")[0]
esc = esc.rename(columns={
    0: "cod_ibge",
    5: "pct_sem_instrucao_fund_incompleto",
    6: "pct_fund_completo_medio_incompleto",
    7: "pct_medio_completo_sup_incompleto",
    8: "pct_superior_completo",
})
esc = esc[["cod_ibge", "pct_sem_instrucao_fund_incompleto", "pct_fund_completo_medio_incompleto",
           "pct_medio_completo_sup_incompleto", "pct_superior_completo"]]

renda_media, renda_mediana = ler_sidra("censo2022_renda.csv")
renda_media = renda_media.rename(columns={0: "cod_ibge", 3: "renda_media"})[["cod_ibge", "renda_media"]]
renda_mediana = renda_mediana.rename(columns={0: "cod_ibge", 3: "renda_mediana"})[["cod_ibge", "renda_mediana"]]

# %% [markdown]
# ## Junção das tabelas
# O código IBGE é igual nos 4 arquivos, então ele é a chave para juntar tudo.

# %%
censo = (
    pop.merge(alf, on="cod_ibge", how="inner")
       .merge(esc, on="cod_ibge", how="inner")
       .merge(renda_media, on="cod_ibge", how="inner")
       .merge(renda_mediana, on="cod_ibge", how="inner")
)

colunas_numericas = censo.columns.drop(["cod_ibge", "municipio_uf"])
censo[colunas_numericas] = censo[colunas_numericas].apply(para_numero)
censo["populacao"] = censo["populacao"].astype(int)

# %% [markdown]
# ## Separar município e UF e filtrar o Nordeste
# "Recife (PE)" vira duas colunas: `municipio` = "Recife" e `uf` = "PE".
# Também criamos `estado` com o nome por extenso ("Pernambuco"), que é como
# o cadastro de bibliotecas do SNBP identifica os estados.
# Os municípios do Nordeste são os de código IBGE começando com 2
# (MA, PI, CE, RN, PB, PE, AL, SE e BA).

# %%
partes = censo["municipio_uf"].str.extract(r"^(?P<municipio>.+) \((?P<uf>[A-Z]{2})\)$")
censo = pd.concat([censo.drop(columns="municipio_uf"), partes], axis=1)

nordeste = censo[censo["cod_ibge"].str.startswith("2")].copy()

estados = {
    "MA": "Maranhão", "PI": "Piauí", "CE": "Ceará", "RN": "Rio Grande do Norte",
    "PB": "Paraíba", "PE": "Pernambuco", "AL": "Alagoas", "SE": "Sergipe", "BA": "Bahia",
}
nordeste["estado"] = nordeste["uf"].map(estados)

ordem = ["cod_ibge", "municipio", "uf", "estado", "populacao", "taxa_alfabetizacao",
         "renda_media", "renda_mediana",
         "pct_sem_instrucao_fund_incompleto", "pct_fund_completo_medio_incompleto",
         "pct_medio_completo_sup_incompleto", "pct_superior_completo"]
nordeste = nordeste[ordem].sort_values("cod_ibge").reset_index(drop=True)

# %% [markdown]
# ## Conferência
# Esperado: 1.794 municípios, nenhum valor vazio e as 4 categorias de
# escolaridade somando cerca de 100% em cada município.

# %%
soma_escolaridade = nordeste.filter(like="pct_").sum(axis=1)
print("Municípios:", len(nordeste))
print("Valores vazios:", int(nordeste.isna().sum().sum()))
print("Escolaridade soma entre", round(soma_escolaridade.min(), 2), "e", round(soma_escolaridade.max(), 2))
print("População do Nordeste:", f"{nordeste['populacao'].sum():,}".replace(",", "."))
print(nordeste.head())

# %%
nordeste.to_csv(PASTA + "censo2022_nordeste_limpo.csv", index=False, encoding="utf-8")
