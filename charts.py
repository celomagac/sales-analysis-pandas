import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from faker import Faker
import random
from datetime import datetime
import warnings
warnings.filterwarnings("ignore")

# ── Recriar dataset (mesmo seed do sales_analysis.py) ────────────────────────
fake = Faker("pt_BR")
random.seed(42)
np.random.seed(42)

PRODUTOS = {
    "Notebook Pro X":    {"categoria": "Eletrônicos",   "preco_base": 4200},
    "Mouse Gamer RGB":   {"categoria": "Periféricos",   "preco_base": 280},
    "Teclado Mecânico":  {"categoria": "Periféricos",   "preco_base": 450},
    "Monitor 27\" 4K":   {"categoria": "Eletrônicos",   "preco_base": 2800},
    "Headset BT 500":    {"categoria": "Áudio",         "preco_base": 320},
    "SSD 1TB NVMe":      {"categoria": "Armazenamento", "preco_base": 380},
    "Webcam Full HD":    {"categoria": "Periféricos",   "preco_base": 220},
    "Hub USB-C 7 em 1":  {"categoria": "Acessórios",    "preco_base": 150},
    "Cadeira Gamer":     {"categoria": "Mobiliário",    "preco_base": 1800},
    "Mesa Gamer L":      {"categoria": "Mobiliário",    "preco_base": 1200},
}
REGIOES = {"Sudeste": 0.38, "Sul": 0.22, "Nordeste": 0.18, "Centro-Oeste": 0.13, "Norte": 0.09}
CANAIS  = ["E-commerce", "Loja Física", "Marketplace", "Televendas"]
SAZONALIDADE = {1:0.70,2:0.75,3:0.60,4:0.80,5:0.90,6:1.00,7:1.05,8:0.95,9:1.00,10:1.10,11:1.45,12:1.30}
clientes = [fake.name() for _ in range(300)]
records = []
for _ in range(5000):
    data = fake.date_between(start_date=datetime(2024,1,1), end_date=datetime(2024,12,31))
    mes  = data.month
    produto = random.choice(list(PRODUTOS.keys()))
    info    = PRODUTOS[produto]
    regiao  = random.choices(list(REGIOES.keys()), weights=list(REGIOES.values()))[0]
    saz = SAZONALIDADE[mes]
    if mes == 3 and regiao == "Nordeste":
        saz *= 0.40
    if random.random() > saz * 0.9:
        continue
    preco   = info["preco_base"] * random.uniform(0.92, 1.08)
    qtd     = random.choices([1,2,3,4,5], weights=[55,25,12,5,3])[0]
    desconto = random.choices([0,0.05,0.10,0.15], weights=[60,20,15,5])[0]
    custo   = preco * random.uniform(0.50, 0.65)
    records.append({
        "data": data, "cliente": random.choice(clientes),
        "produto": produto, "categoria": info["categoria"],
        "quantidade": qtd, "preco_unitario": round(preco,2),
        "desconto_pct": desconto, "custo_unitario": round(custo,2),
        "regiao": regiao, "canal": random.choice(CANAIS),
        "id_pedido": fake.uuid4()[:8].upper(),
    })

df = pd.DataFrame(records)
df.drop_duplicates(inplace=True)
df["preco_unitario"].fillna(df["preco_unitario"].median(), inplace=True)
df["quantidade"].fillna(1, inplace=True)
df["receita_bruta"]   = df["preco_unitario"] * df["quantidade"]
df["desconto_valor"]  = df["receita_bruta"] * df["desconto_pct"]
df["receita_liquida"] = df["receita_bruta"] - df["desconto_valor"]
df["custo_total"]     = df["custo_unitario"] * df["quantidade"]
df["lucro"]           = df["receita_liquida"] - df["custo_total"]
df["margem_pct"]      = (df["lucro"] / df["receita_liquida"]).round(4)
df["mes"]             = pd.to_datetime(df["data"]).dt.month
MESES = ["Jan","Fev","Mar","Abr","Mai","Jun","Jul","Ago","Set","Out","Nov","Dez"]
df["mes_nome"] = df["mes"].apply(lambda x: MESES[x-1])

# ── Agregações ────────────────────────────────────────────────────────────────
mensal = (df.groupby("mes").agg(
    receita=("receita_liquida","sum"),
    lucro=("lucro","sum"),
    pedidos=("id_pedido","count"),
).reset_index())
mensal["margem"]      = (mensal["lucro"] / mensal["receita"] * 100).round(1)
mensal["variacao"]    = mensal["receita"].pct_change() * 100
mensal["mes_nome"]    = mensal["mes"].apply(lambda x: MESES[x-1])

produtos_rank = (df.groupby("produto").agg(
    receita=("receita_liquida","sum"),
    lucro=("lucro","sum"),
    unidades=("quantidade","sum"),
).sort_values("receita", ascending=False).reset_index())
produtos_rank["share"] = (produtos_rank["receita"] / produtos_rank["receita"].sum() * 100).round(1)

regiao_mes = (df.groupby(["regiao","mes"])["receita_liquida"].sum().reset_index())
regiao_mes["mes_nome"] = regiao_mes["mes"].apply(lambda x: MESES[x-1])

canal_agg = (df.groupby("canal").agg(
    receita=("receita_liquida","sum"),
    lucro=("lucro","sum"),
    pedidos=("id_pedido","count"),
).reset_index())
canal_agg["margem"] = (canal_agg["lucro"] / canal_agg["receita"] * 100).round(1)

categoria_agg = (df.groupby("categoria").agg(
    receita=("receita_liquida","sum"),
    lucro=("lucro","sum"),
).reset_index())

# ── Paleta de cores ───────────────────────────────────────────────────────────
VERDE   = "#2E7D32"
VERDE2  = "#43A047"
VERDE3  = "#A5D6A7"
CINZA   = "#546E7A"
VERMELHO = "#C62828"
AMARELO = "#F9A825"
BG      = "#0F1117"
BG2     = "#1A1D27"
TEXT    = "#ECEFF1"
GRID    = "#263238"

CORES_REGIOES = {
    "Sudeste": "#42A5F5", "Sul": "#66BB6A", "Nordeste": "#FFA726",
    "Centro-Oeste": "#AB47BC", "Norte": "#26C6DA",
}

layout_base = dict(
    paper_bgcolor=BG, plot_bgcolor=BG2,
    font=dict(color=TEXT, family="Arial"),
    title_font=dict(size=16, color=TEXT),
    legend=dict(bgcolor=BG2, bordercolor=GRID, borderwidth=1),
    margin=dict(t=60, b=50, l=60, r=30),
)

# ══════════════════════════════════════════════════════════════════════════════
# GRÁFICO 1 — Receita & Lucro Mensal (dual axis)
# ══════════════════════════════════════════════════════════════════════════════
fig1 = make_subplots(specs=[[{"secondary_y": True}]])

cores_barras = [VERMELHO if v < 0 else VERDE for v in mensal["variacao"].fillna(0)]

fig1.add_trace(go.Bar(
    x=mensal["mes_nome"], y=mensal["receita"],
    name="Receita", marker_color=VERDE3, opacity=0.85,
    hovertemplate="<b>%{x}</b><br>Receita: R$ %{y:,.0f}<extra></extra>",
), secondary_y=False)

fig1.add_trace(go.Scatter(
    x=mensal["mes_nome"], y=mensal["lucro"],
    name="Lucro", mode="lines+markers",
    line=dict(color=AMARELO, width=3),
    marker=dict(size=8, color=AMARELO),
    hovertemplate="<b>%{x}</b><br>Lucro: R$ %{y:,.0f}<extra></extra>",
), secondary_y=False)

fig1.add_trace(go.Scatter(
    x=mensal["mes_nome"], y=mensal["margem"],
    name="Margem %", mode="lines+markers",
    line=dict(color="#80DEEA", width=2, dash="dot"),
    marker=dict(size=6),
    hovertemplate="<b>%{x}</b><br>Margem: %{y:.1f}%<extra></extra>",
), secondary_y=True)

fig1.update_layout(
    title="📅 Receita, Lucro e Margem Mensal — 2024",
    **layout_base,
    barmode="group",
    hovermode="x unified",
)
fig1.update_yaxes(title_text="R$", gridcolor=GRID, secondary_y=False)
fig1.update_yaxes(title_text="Margem (%)", gridcolor=GRID, secondary_y=True)
fig1.update_xaxes(gridcolor=GRID)

# ══════════════════════════════════════════════════════════════════════════════
# GRÁFICO 2 — Top Produtos (horizontal bar + scatter margem)
# ══════════════════════════════════════════════════════════════════════════════
fig2 = make_subplots(rows=1, cols=2,
    subplot_titles=("Receita por Produto", "Lucro por Produto"),
    horizontal_spacing=0.12)

fig2.add_trace(go.Bar(
    y=produtos_rank["produto"], x=produtos_rank["receita"],
    orientation="h", name="Receita",
    marker=dict(color=produtos_rank["receita"], colorscale="Greens"),
    hovertemplate="<b>%{y}</b><br>Receita: R$ %{x:,.0f}<extra></extra>",
    text=produtos_rank["share"].apply(lambda v: f"{v}%"),
    textposition="inside", textfont=dict(color="white"),
), row=1, col=1)

fig2.add_trace(go.Bar(
    y=produtos_rank["produto"], x=produtos_rank["lucro"],
    orientation="h", name="Lucro",
    marker=dict(color=produtos_rank["lucro"], colorscale="YlGn"),
    hovertemplate="<b>%{y}</b><br>Lucro: R$ %{x:,.0f}<extra></extra>",
), row=1, col=2)

fig2.update_layout(title="🛒 Ranking de Produtos", showlegend=False, **layout_base)
fig2.update_xaxes(gridcolor=GRID)
fig2.update_yaxes(gridcolor=GRID)

# ══════════════════════════════════════════════════════════════════════════════
# GRÁFICO 3 — Receita por Região ao longo do tempo (line chart)
# ══════════════════════════════════════════════════════════════════════════════
fig3 = go.Figure()
for regiao, cor in CORES_REGIOES.items():
    df_r = regiao_mes[regiao_mes["regiao"] == regiao].sort_values("mes")
    fig3.add_trace(go.Scatter(
        x=df_r["mes_nome"], y=df_r["receita_liquida"],
        name=regiao, mode="lines+markers",
        line=dict(color=cor, width=2),
        marker=dict(size=7),
        hovertemplate=f"<b>{regiao}</b><br>%{{x}}<br>R$ %{{y:,.0f}}<extra></extra>",
    ))

# Anotação de queda em março
fig3.add_annotation(
    x="Mar", y=31051, text="📉 Queda Nordeste<br>pós-carnaval",
    showarrow=True, arrowhead=2, arrowcolor=VERMELHO,
    font=dict(color=VERMELHO, size=11), bgcolor=BG2,
    bordercolor=VERMELHO, borderwidth=1, ax=60, ay=-40,
)

fig3.update_layout(
    title="🗺️ Receita por Região — Evolução Mensal",
    hovermode="x unified", **layout_base,
)
fig3.update_xaxes(gridcolor=GRID)
fig3.update_yaxes(gridcolor=GRID, title_text="Receita (R$)")

# ══════════════════════════════════════════════════════════════════════════════
# GRÁFICO 4 — Canal de Vendas (radar + donut)
# ══════════════════════════════════════════════════════════════════════════════
fig4 = make_subplots(rows=1, cols=2,
    specs=[[{"type": "polar"}, {"type": "pie"}]],
    subplot_titles=("Perfil por Canal (Radar)", "Share de Receita por Canal"))

# Normalizar para radar
for col in ["receita","lucro","pedidos","margem"]:
    canal_agg[f"{col}_norm"] = (canal_agg[col] / canal_agg[col].max() * 100).round(1)

CORES_CANAL = ["#42A5F5","#66BB6A","#FFA726","#EF5350"]
for i, row in canal_agg.iterrows():
    fig4.add_trace(go.Scatterpolar(
        r=[row["receita_norm"], row["lucro_norm"], row["pedidos_norm"], row["margem_norm"], row["receita_norm"]],
        theta=["Receita","Lucro","Pedidos","Margem","Receita"],
        name=row["canal"], fill="toself", opacity=0.6,
        line=dict(color=CORES_CANAL[i]),
    ), row=1, col=1)

fig4.add_trace(go.Pie(
    labels=canal_agg["canal"],
    values=canal_agg["receita"],
    hole=0.45,
    marker=dict(colors=CORES_CANAL),
    hovertemplate="<b>%{label}</b><br>R$ %{value:,.0f}<br>%{percent}<extra></extra>",
), row=1, col=2)

fig4.update_layout(title="💡 Análise por Canal de Vendas", **layout_base)
fig4.update_polars(bgcolor=BG2, radialaxis=dict(gridcolor=GRID), angularaxis=dict(gridcolor=GRID))

# ══════════════════════════════════════════════════════════════════════════════
# GRÁFICO 5 — Treemap Categoria > Produto
# ══════════════════════════════════════════════════════════════════════════════
df_tree = df.groupby(["categoria","produto"])["receita_liquida"].sum().reset_index()

fig5 = px.treemap(
    df_tree, path=["categoria","produto"], values="receita_liquida",
    color="receita_liquida", color_continuous_scale="Greens",
    title="🌳 Receita por Categoria e Produto (Treemap)",
)
fig5.update_layout(**layout_base)
fig5.update_traces(hovertemplate="<b>%{label}</b><br>R$ %{value:,.0f}<extra></extra>")

# ══════════════════════════════════════════════════════════════════════════════
# EXPORTAR — Dashboard HTML único
# ══════════════════════════════════════════════════════════════════════════════
html_parts = []
for fig in [fig1, fig2, fig3, fig4, fig5]:
    html_parts.append(fig.to_html(full_html=False, include_plotlyjs=False))

html_full = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Dashboard de Vendas 2024</title>
  <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ background: #0F1117; color: #ECEFF1; font-family: Arial, sans-serif; padding: 24px; }}
    h1 {{ text-align: center; font-size: 1.8rem; margin-bottom: 8px; color: #A5D6A7; }}
    p.sub {{ text-align: center; color: #78909C; margin-bottom: 32px; font-size: 0.95rem; }}
    .kpis {{ display: flex; gap: 16px; justify-content: center; flex-wrap: wrap; margin-bottom: 32px; }}
    .kpi {{ background: #1A1D27; border: 1px solid #2E7D32; border-radius: 10px;
            padding: 16px 28px; text-align: center; min-width: 140px; }}
    .kpi .label {{ font-size: 0.75rem; color: #78909C; text-transform: uppercase; letter-spacing: 1px; }}
    .kpi .value {{ font-size: 1.4rem; font-weight: bold; color: #A5D6A7; margin-top: 4px; }}
    .chart {{ background: #1A1D27; border-radius: 12px; margin-bottom: 24px;
              padding: 8px; border: 1px solid #263238; }}
    .grid2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 24px; margin-bottom: 24px; }}
    @media (max-width: 768px) {{ .grid2 {{ grid-template-columns: 1fr; }} }}
  </style>
</head>
<body>
  <h1>📊 Dashboard de Vendas 2024</h1>
  <p class="sub">Análise completa · Python + Pandas + Plotly</p>

  <div class="kpis">
    <div class="kpi"><div class="label">Receita Total</div><div class="value">R$ {df['receita_liquida'].sum()/1e6:.2f}M</div></div>
    <div class="kpi"><div class="label">Lucro Total</div><div class="value">R$ {df['lucro'].sum()/1e6:.2f}M</div></div>
    <div class="kpi"><div class="label">Margem Média</div><div class="value">{df['margem_pct'].mean()*100:.1f}%</div></div>
    <div class="kpi"><div class="label">Total Pedidos</div><div class="value">{len(df):,}</div></div>
    <div class="kpi"><div class="label">Ticket Médio</div><div class="value">R$ {df['receita_liquida'].mean():,.0f}</div></div>
    <div class="kpi"><div class="label">Clientes Únicos</div><div class="value">{df['cliente'].nunique():,}</div></div>
  </div>

  <div class="chart">{html_parts[0]}</div>
  <div class="chart">{html_parts[1]}</div>
  <div class="chart">{html_parts[2]}</div>
  <div class="grid2">
    <div class="chart">{html_parts[3]}</div>
    <div class="chart">{html_parts[4]}</div>
  </div>
</body>
</html>"""

OUTPUT = "dashboard_vendas_2024.html"
with open(OUTPUT, "w", encoding="utf-8") as f:
    f.write(html_full)

print(f"✅ Dashboard exportado: {OUTPUT}")
print("   Abra o arquivo no navegador para visualizar os gráficos interativos.")
