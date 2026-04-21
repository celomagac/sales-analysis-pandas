import streamlit as st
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

# ── Config da página ──────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Dashboard de Vendas 2024",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
  [data-testid="stAppViewContainer"] { background: #0F1117; }
  [data-testid="stSidebar"] { background: #1A1D27; }
  .metric-card {
    background: #1A1D27; border: 1px solid #2E7D32;
    border-radius: 10px; padding: 16px; text-align: center;
  }
  .metric-label { font-size: 0.75rem; color: #78909C; text-transform: uppercase; letter-spacing: 1px; }
  .metric-value { font-size: 1.5rem; font-weight: bold; color: #A5D6A7; margin-top: 4px; }
  div[data-testid="stMetric"] { background: #1A1D27; border: 1px solid #2E7D32; border-radius: 10px; padding: 12px; }
</style>
""", unsafe_allow_html=True)

# ── Gerar / cachear dataset ───────────────────────────────────────────────────
@st.cache_data
def load_data():
    fake = Faker("pt_BR")
    random.seed(42)
    np.random.seed(42)

    PRODUTOS = {
        "Notebook Pro X":   {"categoria": "Eletrônicos",   "preco_base": 4200},
        "Mouse Gamer RGB":  {"categoria": "Periféricos",   "preco_base": 280},
        "Teclado Mecânico": {"categoria": "Periféricos",   "preco_base": 450},
        'Monitor 27" 4K':   {"categoria": "Eletrônicos",   "preco_base": 2800},
        "Headset BT 500":   {"categoria": "Áudio",         "preco_base": 320},
        "SSD 1TB NVMe":     {"categoria": "Armazenamento", "preco_base": 380},
        "Webcam Full HD":   {"categoria": "Periféricos",   "preco_base": 220},
        "Hub USB-C 7 em 1": {"categoria": "Acessórios",    "preco_base": 150},
        "Cadeira Gamer":    {"categoria": "Mobiliário",    "preco_base": 1800},
        "Mesa Gamer L":     {"categoria": "Mobiliário",    "preco_base": 1200},
    }
    REGIOES = {"Sudeste":0.38,"Sul":0.22,"Nordeste":0.18,"Centro-Oeste":0.13,"Norte":0.09}
    CANAIS  = ["E-commerce","Loja Física","Marketplace","Televendas"]
    SAZON   = {1:0.70,2:0.75,3:0.60,4:0.80,5:0.90,6:1.00,7:1.05,8:0.95,9:1.00,10:1.10,11:1.45,12:1.30}
    clientes = [fake.name() for _ in range(300)]
    records  = []

    for _ in range(5000):
        data   = fake.date_between(start_date=datetime(2024,1,1), end_date=datetime(2024,12,31))
        mes    = data.month
        produto = random.choice(list(PRODUTOS.keys()))
        info   = PRODUTOS[produto]
        regiao = random.choices(list(REGIOES.keys()), weights=list(REGIOES.values()))[0]
        saz    = SAZON[mes]
        if mes == 3 and regiao == "Nordeste":
            saz *= 0.40
        if random.random() > saz * 0.9:
            continue
        preco   = info["preco_base"] * random.uniform(0.92, 1.08)
        qtd     = random.choices([1,2,3,4,5], weights=[55,25,12,5,3])[0]
        desc    = random.choices([0,0.05,0.10,0.15], weights=[60,20,15,5])[0]
        custo   = preco * random.uniform(0.50, 0.65)
        records.append({
            "data": data, "cliente": random.choice(clientes),
            "produto": produto, "categoria": info["categoria"],
            "quantidade": qtd, "preco_unitario": round(preco,2),
            "desconto_pct": desc, "custo_unitario": round(custo,2),
            "regiao": regiao, "canal": random.choice(CANAIS),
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
    df["mes_nome"]        = df["mes"].apply(lambda x: MESES[x-1])
    df["data"]            = pd.to_datetime(df["data"])
    return df

df_full = load_data()
MESES   = ["Jan","Fev","Mar","Abr","Mai","Jun","Jul","Ago","Set","Out","Nov","Dez"]
BG      = "#0F1117"
BG2     = "#1A1D27"
VERDE   = "#2E7D32"
VERDE3  = "#A5D6A7"
GRID    = "#263238"
TEXT    = "#ECEFF1"
AMARELO = "#F9A825"
VERMELHO = "#C62828"
CORES_REGIOES = {
    "Sudeste":"#42A5F5","Sul":"#66BB6A","Nordeste":"#FFA726",
    "Centro-Oeste":"#AB47BC","Norte":"#26C6DA",
}

# ── Sidebar — Filtros ─────────────────────────────────────────────────────────
st.sidebar.title("🎛️ Filtros")

regioes_disp = sorted(df_full["regiao"].unique())
regioes_sel  = st.sidebar.multiselect("Região", regioes_disp, default=regioes_disp)

canais_disp  = sorted(df_full["canal"].unique())
canais_sel   = st.sidebar.multiselect("Canal", canais_disp, default=canais_disp)

meses_sel    = st.sidebar.slider("Período (meses)", 1, 12, (1, 12))

cats_disp    = sorted(df_full["categoria"].unique())
cats_sel     = st.sidebar.multiselect("Categoria", cats_disp, default=cats_disp)

st.sidebar.markdown("---")
st.sidebar.caption("📊 Análise de Vendas 2024 · Python + Pandas + Streamlit")

# ── Aplicar filtros ───────────────────────────────────────────────────────────
df = df_full[
    df_full["regiao"].isin(regioes_sel) &
    df_full["canal"].isin(canais_sel) &
    df_full["mes"].between(meses_sel[0], meses_sel[1]) &
    df_full["categoria"].isin(cats_sel)
].copy()

# ── Header ────────────────────────────────────────────────────────────────────
st.title("📊 Dashboard de Vendas 2024")
st.caption(f"Exibindo **{len(df):,}** pedidos com os filtros selecionados")
st.divider()

# ── KPIs ──────────────────────────────────────────────────────────────────────
k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("💰 Receita Total",   f"R$ {df['receita_liquida'].sum()/1e6:.2f}M")
k2.metric("📈 Lucro Total",     f"R$ {df['lucro'].sum()/1e6:.2f}M")
k3.metric("📊 Margem Média",    f"{df['margem_pct'].mean()*100:.1f}%")
k4.metric("🧾 Total Pedidos",   f"{len(df):,}")
k5.metric("🎫 Ticket Médio",    f"R$ {df['receita_liquida'].mean():,.0f}")
k6.metric("👥 Clientes Únicos", f"{df['cliente'].nunique():,}")

st.divider()

# ── Linha 1: Receita Mensal + Treemap ────────────────────────────────────────
col1, col2 = st.columns([3, 2])

with col1:
    mensal = (df.groupby("mes").agg(
        receita=("receita_liquida","sum"),
        lucro=("lucro","sum"),
    ).reset_index())
    mensal["margem"]   = (mensal["lucro"] / mensal["receita"] * 100).round(1)
    mensal["variacao"] = mensal["receita"].pct_change() * 100
    mensal["mes_nome"] = mensal["mes"].apply(lambda x: MESES[x-1])

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(
        x=mensal["mes_nome"], y=mensal["receita"], name="Receita",
        marker_color=VERDE3, opacity=0.85,
        hovertemplate="<b>%{x}</b><br>R$ %{y:,.0f}<extra></extra>",
    ), secondary_y=False)
    fig.add_trace(go.Scatter(
        x=mensal["mes_nome"], y=mensal["lucro"], name="Lucro",
        mode="lines+markers", line=dict(color=AMARELO, width=3),
        marker=dict(size=7),
        hovertemplate="<b>%{x}</b><br>R$ %{y:,.0f}<extra></extra>",
    ), secondary_y=False)
    fig.add_trace(go.Scatter(
        x=mensal["mes_nome"], y=mensal["margem"], name="Margem %",
        mode="lines+markers", line=dict(color="#80DEEA", width=2, dash="dot"),
        marker=dict(size=5),
        hovertemplate="%{y:.1f}%<extra></extra>",
    ), secondary_y=True)
    fig.update_layout(
        title="📅 Receita, Lucro e Margem Mensal",
        paper_bgcolor=BG2, plot_bgcolor=BG2,
        font=dict(color=TEXT), hovermode="x unified",
        legend=dict(bgcolor=BG2), margin=dict(t=50,b=30,l=50,r=30),
    )
    fig.update_xaxes(gridcolor=GRID)
    fig.update_yaxes(gridcolor=GRID, secondary_y=False, title_text="R$")
    fig.update_yaxes(gridcolor=GRID, secondary_y=True, title_text="Margem %")
    st.plotly_chart(fig, use_container_width=True)

with col2:
    df_tree = df.groupby(["categoria","produto"])["receita_liquida"].sum().reset_index()
    fig_tree = px.treemap(
        df_tree, path=["categoria","produto"], values="receita_liquida",
        color="receita_liquida", color_continuous_scale="Greens",
        title="🌳 Receita por Categoria",
    )
    fig_tree.update_layout(
        paper_bgcolor=BG2, font=dict(color=TEXT),
        margin=dict(t=50,b=10,l=10,r=10),
        coloraxis_showscale=False,
    )
    fig_tree.update_traces(hovertemplate="<b>%{label}</b><br>R$ %{value:,.0f}<extra></extra>")
    st.plotly_chart(fig_tree, use_container_width=True)

# ── Linha 2: Regiões + Produtos ───────────────────────────────────────────────
col3, col4 = st.columns(2)

with col3:
    reg_mes = df.groupby(["regiao","mes"])["receita_liquida"].sum().reset_index()
    reg_mes["mes_nome"] = reg_mes["mes"].apply(lambda x: MESES[x-1])
    fig_reg = go.Figure()
    for reg in regioes_sel:
        d = reg_mes[reg_mes["regiao"] == reg].sort_values("mes")
        fig_reg.add_trace(go.Scatter(
            x=d["mes_nome"], y=d["receita_liquida"], name=reg,
            mode="lines+markers",
            line=dict(color=CORES_REGIOES.get(reg, "#fff"), width=2),
            marker=dict(size=6),
            hovertemplate=f"<b>{reg}</b><br>%{{x}}: R$ %{{y:,.0f}}<extra></extra>",
        ))
    fig_reg.update_layout(
        title="🗺️ Receita por Região",
        paper_bgcolor=BG2, plot_bgcolor=BG2,
        font=dict(color=TEXT), hovermode="x unified",
        legend=dict(bgcolor=BG2), margin=dict(t=50,b=30,l=50,r=30),
    )
    fig_reg.update_xaxes(gridcolor=GRID)
    fig_reg.update_yaxes(gridcolor=GRID, title_text="R$")
    st.plotly_chart(fig_reg, use_container_width=True)

with col4:
    prod = (df.groupby("produto").agg(
        receita=("receita_liquida","sum"),
        lucro=("lucro","sum"),
    ).sort_values("receita", ascending=True).reset_index())
    fig_prod = go.Figure()
    fig_prod.add_trace(go.Bar(
        y=prod["produto"], x=prod["receita"], orientation="h",
        name="Receita", marker=dict(color=prod["receita"], colorscale="Greens"),
        hovertemplate="<b>%{y}</b><br>R$ %{x:,.0f}<extra></extra>",
    ))
    fig_prod.update_layout(
        title="🛒 Receita por Produto",
        paper_bgcolor=BG2, plot_bgcolor=BG2,
        font=dict(color=TEXT), showlegend=False,
        margin=dict(t=50,b=30,l=160,r=30),
    )
    fig_prod.update_xaxes(gridcolor=GRID)
    fig_prod.update_yaxes(gridcolor=GRID)
    st.plotly_chart(fig_prod, use_container_width=True)

# ── Linha 3: Canal + Top Clientes ────────────────────────────────────────────
col5, col6 = st.columns(2)

with col5:
    canal_agg = df.groupby("canal").agg(
        receita=("receita_liquida","sum"),
        lucro=("lucro","sum"),
        pedidos=("canal","count"),
    ).reset_index()
    canal_agg["margem"] = (canal_agg["lucro"] / canal_agg["receita"] * 100).round(1)
    fig_canal = px.bar(
        canal_agg.sort_values("receita", ascending=False),
        x="canal", y="receita", color="margem",
        color_continuous_scale="Greens",
        text=canal_agg.sort_values("receita",ascending=False)["margem"].apply(lambda v: f"{v}%"),
        title="💡 Receita e Margem por Canal",
    )
    fig_canal.update_layout(
        paper_bgcolor=BG2, plot_bgcolor=BG2,
        font=dict(color=TEXT), margin=dict(t=50,b=30,l=50,r=30),
        coloraxis_showscale=False,
    )
    fig_canal.update_xaxes(gridcolor=GRID)
    fig_canal.update_yaxes(gridcolor=GRID, title_text="R$")
    fig_canal.update_traces(textposition="outside", textfont_color=TEXT)
    st.plotly_chart(fig_canal, use_container_width=True)

with col6:
    top_cli = (df.groupby("cliente").agg(
        receita=("receita_liquida","sum"),
        lucro=("lucro","sum"),
        pedidos=("canal","count"),
    ).sort_values("lucro", ascending=False).head(10).reset_index())
    top_cli["ticket"] = (top_cli["receita"] / top_cli["pedidos"]).round(0)

    st.markdown("#### 👥 Top 10 Clientes por Lucro")
    st.dataframe(
        top_cli[["cliente","receita","lucro","pedidos","ticket"]].rename(columns={
            "cliente":"Cliente","receita":"Receita (R$)","lucro":"Lucro (R$)",
            "pedidos":"Pedidos","ticket":"Ticket Médio",
        }).style
        .format({"Receita (R$)":"R$ {:,.0f}","Lucro (R$)":"R$ {:,.0f}","Ticket Médio":"R$ {:,.0f}"})
        .background_gradient(subset=["Lucro (R$)"], cmap="Greens"),
        use_container_width=True, hide_index=True,
    )

# ── Insights automáticos ──────────────────────────────────────────────────────
st.divider()
st.subheader("🔍 Insights Automáticos")

if len(mensal) > 0:
    pior  = mensal.loc[mensal["receita"].idxmin()]
    melhor = mensal.loc[mensal["receita"].idxmax()]
    i1, i2, i3 = st.columns(3)
    i1.info(f"📉 **Pior mês:** {pior['mes_nome']} — R$ {pior['receita']:,.0f}")
    i2.success(f"📈 **Melhor mês:** {melhor['mes_nome']} — R$ {melhor['receita']:,.0f}")

    if "Nordeste" in regioes_sel:
        nordeste_mar = df[(df["mes"]==3) & (df["regiao"]=="Nordeste")]["receita_liquida"].sum()
        outros_mar   = df[(df["mes"]==3) & (df["regiao"]!="Nordeste")]["receita_liquida"].mean() if len(df[df["mes"]==3]) > 0 else 0
        i3.warning(f"🔍 **Março/Nordeste:** R$ {nordeste_mar:,.0f} vs média R$ {outros_mar:,.0f} das outras regiões")
