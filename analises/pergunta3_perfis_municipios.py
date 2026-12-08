# %% [markdown]
# # Pergunta 3: existem perfis diferentes de municípios no Nordeste?
#
# Em vez de olhar uma variável por vez, usamos o **K-means** para juntar
# municípios parecidos em grupos, considerando ao mesmo tempo:
# - taxa de alfabetização (15 anos ou mais);
# - renda mediana per capita;
# - % de adultos com ensino superior completo;
# - bibliotecas por 100 mil habitantes.

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from analises.paleta import CORES

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", None)

PASTA = "data/"
ROXO, ROSADO, CREME = CORES["roxo"], CORES["rosado"], CORES["creme"]

dados = pd.read_csv(PASTA + "nordeste_censo_bibliotecas.csv", dtype={"cod_ibge": str})

variaveis = ["taxa_alfabetizacao", "renda_mediana", "pct_superior_completo", "bibliotecas_por_100mil"]
nomes_variaveis = {
    "taxa_alfabetizacao": "Alfabetização (%)",
    "renda_mediana": "Renda mediana (R$)",
    "pct_superior_completo": "Superior completo (%)",
    "bibliotecas_por_100mil": "Bibliotecas por 100 mil hab.",
}

print(dados[variaveis].describe().round(1))
print("\nAssimetria:", dados[variaveis].skew().round(2).to_dict())

# %% [markdown]
# ## Preparação das variáveis
# - **Logaritmo:** renda, % com superior e bibliotecas por 100 mil são muito
#   assimétricas (poucos municípios com valores muito altos). Sem o logaritmo,
#   esses poucos casos extremos dominariam os grupos. Nas bibliotecas usamos
#   log(1 + x), porque há muitos zeros.
# - **Padronização:** as variáveis estão em escalas diferentes (reais, %,
#   bibliotecas). O StandardScaler coloca todas com média 0 e desvio 1, para
#   que nenhuma pese mais só por ter números maiores.

# %%
X = dados[variaveis].copy()
X["renda_mediana"] = np.log(X["renda_mediana"])
X["pct_superior_completo"] = np.log(X["pct_superior_completo"])
X["bibliotecas_por_100mil"] = np.log1p(X["bibliotecas_por_100mil"])

X_padronizado = StandardScaler().fit_transform(X)

# %% [markdown]
# ## Quantos grupos?
# Testamos de 2 a 8 grupos e olhamos duas medidas:
# - **Inércia (método do cotovelo):** quanto os municípios estão longe do centro
#   do seu grupo. Sempre cai com mais grupos; procuramos o ponto em que a queda
#   fica pequena.
# - **Silhueta:** de -1 a 1, mede se cada município está mais perto do seu
#   grupo do que dos outros. Quanto maior, melhor.

# %%
testes = []
for k in range(2, 9):
    modelo = KMeans(n_clusters=k, n_init=20, random_state=42).fit(X_padronizado)
    testes.append({"k": k, "inercia": modelo.inertia_, "silhueta": silhouette_score(X_padronizado, modelo.labels_)})
testes = pd.DataFrame(testes)
print(testes.round(3))

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4), facecolor=CREME)
for ax, coluna, titulo in [(ax1, "inercia", "Inércia (método do cotovelo)"), (ax2, "silhueta", "Silhueta")]:
    ax.set_facecolor(CREME)
    ax.plot(testes["k"], testes[coluna], color=ROXO, marker="o", linewidth=2)
    ax.plot(3, testes.loc[testes["k"] == 3, coluna], marker="o", markersize=12, color=ROSADO)
    ax.set_title(titulo, fontsize=13, color=ROXO, loc="left")
    ax.set_xlabel("Número de grupos (k)", color=ROXO)
    ax.tick_params(colors=ROXO)
    ax.grid(color=ROXO, alpha=0.12)
    for lado in ["top", "right"]:
        ax.spines[lado].set_visible(False)
plt.tight_layout()
fig.savefig("analises/pergunta3_escolha_k.png", dpi=200, facecolor=CREME)
plt.show()

# %% [markdown]
# Escolhemos **k = 3**: é onde a silhueta é maior e a partir daí a inércia
# cai bem menos a cada grupo novo.

# %%
K = 3
modelo = KMeans(n_clusters=K, n_init=20, random_state=42).fit(X_padronizado)

# Numera os grupos do menor para o maior em alfabetização, para a ordem não mudar entre execuções
ordem = dados.assign(g=modelo.labels_).groupby("g")["taxa_alfabetizacao"].median().sort_values().index
dados["grupo"] = pd.Series(modelo.labels_).map({g: i + 1 for i, g in enumerate(ordem)})

# %% [markdown]
# ## Perfil de cada grupo
# Usamos a mediana, que não é puxada por municípios extremos.

# %%
perfil = dados.groupby("grupo").agg(
    municipios=("cod_ibge", "size"),
    populacao_mediana=("populacao", "median"),
    sem_biblioteca_pct=("tem_biblioteca", lambda s: (~s).mean() * 100),
    **{v: (v, "median") for v in variaveis},
)
print(perfil.round(1))

capitais = ["São Luís", "Teresina", "Fortaleza", "Natal", "João Pessoa", "Recife", "Maceió", "Aracaju", "Salvador"]
print("\nGrupo de cada capital:")
print(dados[dados["municipio"].isin(capitais)].set_index("municipio")["grupo"].to_dict())

# %% [markdown]
# ## Gráficos

# %%
cores_grupos = {1: CORES["rosa"], 2: CORES["azul"], 3: ROXO}
rotulos = {g: f"Grupo {g} ({n} municípios)" for g, n in perfil["municipios"].items()}

fig, ax = plt.subplots(figsize=(9, 6), facecolor=CREME)
ax.set_facecolor(CREME)
for g, cor in cores_grupos.items():
    parte = dados[dados["grupo"] == g]
    ax.scatter(parte["renda_mediana"], parte["taxa_alfabetizacao"], s=14, color=cor, alpha=0.65,
               linewidths=0, label=rotulos[g])
ax.set_xscale("log")
ax.set_xticks([300, 500, 700, 1000, 1500], ["300", "500", "700", "1.000", "1.500"])
ax.minorticks_off()
ax.set_xlabel("Renda mediana per capita (R$, escala logarítmica)", fontsize=12, color=ROXO)
ax.set_ylabel("Taxa de alfabetização (%)", fontsize=12, color=ROXO)
ax.tick_params(colors=ROXO)
ax.grid(color=ROXO, alpha=0.12)
for lado in ["top", "right"]:
    ax.spines[lado].set_visible(False)
ax.legend(frameon=False, labelcolor=ROXO, loc="lower right")
ax.set_title("Grupos de municípios formados pelo K-means", fontsize=15, color=ROXO, loc="left", pad=30)
ax.text(0, 1.025, "Nordeste · cada ponto é um município · cores pelos 4 critérios do agrupamento",
        transform=ax.transAxes, fontsize=11, color=ROSADO)
plt.tight_layout()
fig.savefig("analises/pergunta3_dispersao_grupos.png", dpi=200, facecolor=CREME)
plt.show()

# %%
fig, eixos = plt.subplots(1, 4, figsize=(13, 4.2), facecolor=CREME)
for ax, v in zip(eixos, variaveis):
    ax.set_facecolor(CREME)
    valores = perfil[v]
    barras = ax.bar([f"Grupo {g}" for g in valores.index], valores, color=[cores_grupos[g] for g in valores.index])
    ax.bar_label(barras, labels=[f"{x:.1f}".replace(".", ",") for x in valores], color=ROXO, fontsize=10, padding=3)
    ax.set_title(nomes_variaveis[v], fontsize=12, color=ROXO, loc="left")
    ax.set_yticks([])
    ax.tick_params(colors=ROXO, labelsize=10)
    for lado in ["top", "right", "left"]:
        ax.spines[lado].set_visible(False)
    ax.margins(y=0.15)
fig.suptitle("Mediana de cada critério por grupo", x=0.01, ha="left", fontsize=15, color=ROXO)
plt.tight_layout()
fig.savefig("analises/pergunta3_perfil_grupos.png", dpi=200, facecolor=CREME)
plt.show()

# %%
dados[["cod_ibge", "municipio", "uf", "grupo"]].to_csv(PASTA + "nordeste_grupos_kmeans.csv", index=False)
