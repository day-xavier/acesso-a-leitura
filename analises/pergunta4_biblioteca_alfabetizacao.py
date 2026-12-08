# %% [markdown]
# # Pergunta 4: ter biblioteca está ligado a mais alfabetização?
#
# Comparamos a taxa de alfabetização (pessoas de 15 anos ou mais) dos municípios
# do Nordeste que têm pelo menos uma biblioteca no cadastro do SNBP com a dos
# municípios que não têm nenhuma.
#
# Gráfico: boxplot, que mostra a mediana, a faixa onde estão 50% dos municípios
# (a caixa) e os valores mais extremos de cada grupo.

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu

from analises.paleta import CORES

PASTA = "data/"

dados = pd.read_csv(PASTA + "nordeste_censo_bibliotecas.csv", dtype={"cod_ibge": str})

com = dados.loc[dados["tem_biblioteca"], "taxa_alfabetizacao"]
sem = dados.loc[~dados["tem_biblioteca"], "taxa_alfabetizacao"]

# %% [markdown]
# ## Resumo dos dois grupos

# %%
resumo = dados.groupby("tem_biblioteca")["taxa_alfabetizacao"].describe()
resumo.index = resumo.index.map({True: "Com biblioteca", False: "Sem biblioteca"})
print(resumo.round(1))

diferenca = com.median() - sem.median()
print(f"\nDiferença entre as medianas: {diferenca:.1f} pontos percentuais")

# %% [markdown]
# ## A diferença é estatisticamente significativa?
# Usamos o teste de Mann-Whitney, que compara dois grupos sem supor que os
# dados seguem uma distribuição normal. Um p-valor abaixo de 0,05 indica que a
# diferença dificilmente é obra do acaso, mas não diz se ela é grande.

# %%
teste = mannwhitneyu(com, sem, alternative="two-sided")
print(f"p-valor: {teste.pvalue:.2g}")

# %% [markdown]
# ## Gráfico

# %%
ROXO, ROSADO, CREME = CORES["roxo"], CORES["rosado"], CORES["creme"]

fig, ax = plt.subplots(figsize=(9, 6), facecolor=CREME)
ax.set_facecolor(CREME)

grupos = [com, sem]
cores = [ROXO, ROSADO]
nomes = [f"Com biblioteca\n({len(com)} municípios)", f"Sem biblioteca\n({len(sem)} municípios)"]

# Pontos de cada município ao fundo, espalhados na horizontal para não se sobreporem
gerador = np.random.default_rng(42)
for posicao, (valores, cor) in enumerate(zip(grupos, cores), start=1):
    x = posicao + gerador.uniform(-0.18, 0.18, len(valores))
    ax.scatter(x, valores, s=8, color=cor, alpha=0.18, linewidths=0, zorder=1)

caixas = ax.boxplot(
    grupos,
    positions=[1, 2],
    widths=0.5,
    patch_artist=True,
    showfliers=False,
    zorder=2,
    medianprops={"color": CREME, "linewidth": 2.5},
    whiskerprops={"linewidth": 1.5},
    capprops={"linewidth": 1.5},
)
for caixa, cor in zip(caixas["boxes"], cores):
    caixa.set_facecolor(cor)
    caixa.set_edgecolor(cor)
    caixa.set_alpha(0.6)
for i, cor in enumerate(cores):
    for linha in caixas["whiskers"][2 * i:2 * i + 2] + caixas["caps"][2 * i:2 * i + 2]:
        linha.set_color(cor)

for posicao, valores, cor in zip([1, 2], grupos, cores):
    ax.text(posicao + 0.3, valores.median(), f"mediana\n{valores.median():.1f}%".replace(".", ","),
            va="center", ha="left", fontsize=11, color=cor, fontweight="bold")

ax.set_xticks([1, 2], nomes, fontsize=12, color=ROXO)
ax.set_xlim(0.5, 2.85)
ax.set_ylabel("Taxa de alfabetização (15 anos ou mais, %)", fontsize=12, color=ROXO)
ax.tick_params(axis="y", colors=ROXO)
ax.grid(axis="y", color=ROXO, alpha=0.12)
for lado in ["top", "right", "left"]:
    ax.spines[lado].set_visible(False)
ax.spines["bottom"].set_color(ROXO)

ax.set_title("Taxa de alfabetização nos municípios com e sem biblioteca",
             fontsize=15, color=ROXO, loc="left", pad=30)
ax.text(0, 1.025, "Nordeste, Censo 2022 e cadastro do SNBP 2025-2026", transform=ax.transAxes,
        fontsize=11, color=ROSADO)

plt.tight_layout()
fig.savefig("analises/pergunta4_boxplot.png", dpi=200, facecolor=CREME)
plt.show()

# %% [markdown]
# ## Leitura do resultado
# - A mediana dos municípios com biblioteca é um pouco maior, mas as caixas se
#   sobrepõem quase inteiras: há muitos municípios sem biblioteca com alfabetização
#   alta e muitos com biblioteca com alfabetização baixa.
# - O teste mostra se a diferença é estatisticamente significativa; o tamanho dela
#   (poucos pontos percentuais) mostra que é pequena.
# - Ter uma biblioteca no cadastro não garante que ela funcione, tenha acervo ou
#   seja usada. A alfabetização depende mais de escola e renda (pergunta 2).
