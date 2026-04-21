import pandas as pd
import numpy as np
from faker import Faker
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side, numbers
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.series import DataPoint
import random
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings("ignore")

fake = Faker("pt_BR")
random.seed(42)
np.random.seed(42)

# ── 1. GERAR DATASET FICTÍCIO ─────────────────────────────────────────────────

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

REGIOES = {
    "Sudeste": 0.38,
    "Sul":     0.22,
    "Nordeste": 0.18,
    "Centro-Oeste": 0.13,
    "Norte":   0.09,
}

CANAIS = ["E-commerce", "Loja Física", "Marketplace", "Televendas"]

# Sazonalidade mensal (índice multiplicador de vendas)
SAZONALIDADE = {
    1: 0.70,  # Janeiro — pós-festas, desaceleração
    2: 0.75,
    3: 0.60,  # Março — queda histórica (crédito retraído pós-carnaval)
    4: 0.80,
    5: 0.90,
    6: 1.00,
    7: 1.05,  # Julho — férias escolares
    8: 0.95,
    9: 1.00,
    10: 1.10,
    11: 1.45, # Novembro — Black Friday
    12: 1.30, # Dezembro — Natal
}

# Choque regional: Nordeste sofreu queda extra em março (seca + inflação)
CHOQUE_NORDESTE_MARCO = 0.40

clientes = [fake.name() for _ in range(300)]
records = []

for _ in range(5000):
    data = fake.date_between(start_date=datetime(2024, 1, 1), end_date=datetime(2024, 12, 31))
    mes = data.month
    produto = random.choice(list(PRODUTOS.keys()))
    info = PRODUTOS[produto]
    regiao = random.choices(list(REGIOES.keys()), weights=list(REGIOES.values()))[0]

    # Sazonalidade + choque
    saz = SAZONALIDADE[mes]
    if mes == 3 and regiao == "Nordeste":
        saz *= CHOQUE_NORDESTE_MARCO

    if random.random() > saz * 0.9:
        continue  # Simula menor volume em meses fracos

    preco = info["preco_base"] * random.uniform(0.92, 1.08)
    qtd = random.choices([1, 2, 3, 4, 5], weights=[55, 25, 12, 5, 3])[0]
    desconto = random.choices([0, 0.05, 0.10, 0.15], weights=[60, 20, 15, 5])[0]
    custo = preco * random.uniform(0.50, 0.65)

    records.append({
        "data": data,
        "cliente": random.choice(clientes),
        "produto": produto,
        "categoria": info["categoria"],
        "quantidade": qtd,
        "preco_unitario": round(preco, 2),
        "desconto_pct": desconto,
        "custo_unitario": round(custo, 2),
        "regiao": regiao,
        "canal": random.choice(CANAIS),
        "id_pedido": fake.uuid4()[:8].upper(),
    })

df_raw = pd.DataFrame(records)

# Injetar sujeira intencional para demonstrar limpeza
df_raw.loc[df_raw.sample(frac=0.02).index, "preco_unitario"] = None
df_raw.loc[df_raw.sample(frac=0.01).index, "quantidade"] = None
df_raw = pd.concat([df_raw, df_raw.sample(frac=0.03)], ignore_index=True)  # duplicados

print(f"Dataset bruto: {len(df_raw)} linhas | {df_raw.duplicated().sum()} duplicados | {df_raw.isnull().sum().sum()} nulos")

# ── 2. LIMPEZA DE DADOS ───────────────────────────────────────────────────────

df = df_raw.copy()

# Remover duplicados exatos
antes = len(df)
df.drop_duplicates(inplace=True)
print(f"Duplicados removidos: {antes - len(df)}")

# Tratar nulos
nulos_antes = df.isnull().sum().sum()
df["preco_unitario"].fillna(df["preco_unitario"].median(), inplace=True)
df["quantidade"].fillna(1, inplace=True)
print(f"Nulos tratados: {nulos_antes}")

# Colunas derivadas
df["receita_bruta"]  = df["preco_unitario"] * df["quantidade"]
df["desconto_valor"] = df["receita_bruta"] * df["desconto_pct"]
df["receita_liquida"] = df["receita_bruta"] - df["desconto_valor"]
df["custo_total"]    = df["custo_unitario"] * df["quantidade"]
df["lucro"]          = df["receita_liquida"] - df["custo_total"]
df["margem_pct"]     = (df["lucro"] / df["receita_liquida"]).round(4)
df["mes"]            = pd.to_datetime(df["data"]).dt.month
df["mes_nome"]       = pd.to_datetime(df["data"]).dt.strftime("%b/%Y")
df["ano_mes"]        = pd.to_datetime(df["data"]).dt.to_period("M")

print(f"\nDataset limpo: {len(df)} linhas prontas para análise\n")

# ── 3. ANÁLISES ───────────────────────────────────────────────────────────────

# 3.1 Faturamento por mês
mensal = (
    df.groupby("mes")
    .agg(
        receita=("receita_liquida", "sum"),
        lucro=("lucro", "sum"),
        pedidos=("id_pedido", "count"),
    )
    .reset_index()
)
mensal["margem_media"] = (mensal["lucro"] / mensal["receita"]).round(4)
mensal["variacao_mom"] = mensal["receita"].pct_change().round(4)
MESES = ["Jan","Fev","Mar","Abr","Mai","Jun","Jul","Ago","Set","Out","Nov","Dez"]
mensal["mes_nome"] = mensal["mes"].apply(lambda x: MESES[x-1])

# 3.2 Produtos mais vendidos
produtos_rank = (
    df.groupby("produto")
    .agg(
        receita=("receita_liquida", "sum"),
        lucro=("lucro", "sum"),
        unidades=("quantidade", "sum"),
        pedidos=("id_pedido", "count"),
    )
    .sort_values("receita", ascending=False)
    .reset_index()
)
produtos_rank["rank"] = range(1, len(produtos_rank) + 1)
produtos_rank["share_receita"] = (produtos_rank["receita"] / produtos_rank["receita"].sum()).round(4)

# 3.3 Clientes mais lucrativos
clientes_rank = (
    df.groupby("cliente")
    .agg(
        receita=("receita_liquida", "sum"),
        lucro=("lucro", "sum"),
        pedidos=("id_pedido", "count"),
    )
    .sort_values("lucro", ascending=False)
    .head(20)
    .reset_index()
)
clientes_rank["rank"] = range(1, len(clientes_rank) + 1)
clientes_rank["ticket_medio"] = (clientes_rank["receita"] / clientes_rank["pedidos"]).round(2)

# 3.4 Faturamento por região e mês (pivot para insight)
regiao_mes = (
    df.groupby(["regiao", "mes"])["receita_liquida"]
    .sum()
    .unstack(fill_value=0)
    .round(2)
)
regiao_mes.columns = [MESES[c-1] for c in regiao_mes.columns]

# 3.5 Insights automáticos
insights = []

# Pior mês
pior_mes = mensal.loc[mensal["receita"].idxmin()]
melhor_mes = mensal.loc[mensal["receita"].idxmax()]
insights.append(f"📉 Pior mês: {pior_mes['mes_nome']} (R$ {pior_mes['receita']:,.0f}) — {pior_mes['variacao_mom']*100:.1f}% vs mês anterior")
insights.append(f"📈 Melhor mês: {melhor_mes['mes_nome']} (R$ {melhor_mes['receita']:,.0f})")

# Queda em março por região
marco_regiao = df[df["mes"] == 3].groupby("regiao")["receita_liquida"].sum()
nordeste_marco = marco_regiao.get("Nordeste", 0)
outros_marco = marco_regiao.drop("Nordeste", errors="ignore").mean()
insights.append(f"🔍 Queda em Março: Nordeste faturou R$ {nordeste_marco:,.0f} vs média outras regiões R$ {outros_marco:,.0f} — impacto estimado do choque de crédito pós-carnaval")

# Top produto
top_prod = produtos_rank.iloc[0]
insights.append(f"🏆 Produto líder: {top_prod['produto']} — R$ {top_prod['receita']:,.0f} ({top_prod['share_receita']*100:.1f}% da receita total)")

# Concentração de clientes (Pareto)
top10_lucro = clientes_rank.head(10)["lucro"].sum()
total_lucro = df["lucro"].sum()
insights.append(f"👥 Top 10 clientes representam {top10_lucro/total_lucro*100:.1f}% do lucro total")

# Canal mais rentável
canal_rank = df.groupby("canal")["margem_pct"].mean().sort_values(ascending=False)
insights.append(f"💡 Canal mais rentável: {canal_rank.index[0]} (margem média {canal_rank.iloc[0]*100:.1f}%)")

print("=== INSIGHTS GERADOS ===")
for i in insights:
    print(i)

# ── 4. EXPORTAR EXCEL PROFISSIONAL ────────────────────────────────────────────

VERDE_ESCURO  = "1B5E20"
VERDE_HEADER  = "2E7D32"
VERDE_CLARO   = "C8E6C9"
CINZA_LINHA   = "F5F5F5"
AMARELO       = "FFF9C4"
BRANCO        = "FFFFFF"
VERMELHO      = "C62828"
AZUL          = "1565C0"

def header_style(cell, cor_fundo=VERDE_HEADER, cor_fonte=BRANCO, bold=True, size=10):
    cell.font = Font(bold=bold, color=cor_fonte, name="Arial", size=size)
    cell.fill = PatternFill("solid", start_color=cor_fundo)
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

def border_thin(cell):
    thin = Side(style="thin", color="BDBDBD")
    cell.border = Border(left=thin, right=thin, top=thin, bottom=thin)

def auto_width(ws, min_w=10, max_w=40):
    for col in ws.columns:
        max_len = max((len(str(c.value or "")) for c in col), default=0)
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(max(max_len + 2, min_w), max_w)

wb = Workbook()

# ── Aba 1: Dashboard / Resumo ─────────────────────────────────────────────────
ws1 = wb.active
ws1.title = "📊 Dashboard"
ws1.sheet_view.showGridLines = False
ws1.row_dimensions[1].height = 40
ws1.merge_cells("A1:F1")
ws1["A1"] = "ANÁLISE DE VENDAS 2024 — RELATÓRIO EXECUTIVO"
ws1["A1"].font = Font(bold=True, size=16, color=BRANCO, name="Arial")
ws1["A1"].fill = PatternFill("solid", start_color=VERDE_ESCURO)
ws1["A1"].alignment = Alignment(horizontal="center", vertical="center")

# KPIs
kpis = [
    ("Receita Total", f"R$ {df['receita_liquida'].sum():,.0f}"),
    ("Lucro Total",   f"R$ {df['lucro'].sum():,.0f}"),
    ("Margem Média",  f"{df['margem_pct'].mean()*100:.1f}%"),
    ("Total Pedidos", f"{len(df):,}"),
    ("Ticket Médio",  f"R$ {df['receita_liquida'].mean():,.0f}"),
    ("Qtd Clientes",  f"{df['cliente'].nunique():,}"),
]
ws1.row_dimensions[3].height = 30
ws1.row_dimensions[4].height = 30
for i, (label, valor) in enumerate(kpis):
    col = i + 1
    c_label = ws1.cell(row=3, column=col, value=label)
    c_valor = ws1.cell(row=4, column=col, value=valor)
    header_style(c_label, cor_fundo=VERDE_CLARO, cor_fonte="1B5E20", size=9)
    c_valor.font = Font(bold=True, size=12, name="Arial", color=VERDE_ESCURO)
    c_valor.alignment = Alignment(horizontal="center", vertical="center")
    c_valor.fill = PatternFill("solid", start_color=AMARELO)
    border_thin(c_label); border_thin(c_valor)

ws1["A6"] = "INSIGHTS AUTOMÁTICOS"
ws1["A6"].font = Font(bold=True, size=11, color=BRANCO, name="Arial")
ws1["A6"].fill = PatternFill("solid", start_color=VERDE_HEADER)
ws1.merge_cells("A6:F6")
ws1["A6"].alignment = Alignment(horizontal="left", vertical="center")
ws1.row_dimensions[6].height = 22

for i, insight in enumerate(insights, start=7):
    ws1.merge_cells(f"A{i}:F{i}")
    c = ws1.cell(row=i, column=1, value=insight)
    c.font = Font(size=10, name="Arial")
    c.fill = PatternFill("solid", start_color=CINZA_LINHA if i % 2 == 0 else BRANCO)
    c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    ws1.row_dimensions[i].height = 20

ws1.column_dimensions["A"].width = 18
for col_letter in ["B","C","D","E","F"]:
    ws1.column_dimensions[col_letter].width = 18

# ── Aba 2: Faturamento Mensal ─────────────────────────────────────────────────
ws2 = wb.create_sheet("📅 Faturamento Mensal")
ws2.sheet_view.showGridLines = False

headers = ["Mês", "Receita (R$)", "Lucro (R$)", "Pedidos", "Margem (%)", "Variação MoM (%)"]
for j, h in enumerate(headers, 1):
    c = ws2.cell(row=1, column=j, value=h)
    header_style(c)
    ws2.row_dimensions[1].height = 22

for i, row in mensal.iterrows():
    r = i + 2
    vals = [
        row["mes_nome"],
        round(row["receita"], 2),
        round(row["lucro"], 2),
        int(row["pedidos"]),
        round(row["margem_media"] * 100, 2),
        round(row["variacao_mom"] * 100, 2) if pd.notna(row["variacao_mom"]) else "",
    ]
    for j, v in enumerate(vals, 1):
        c = ws2.cell(row=r, column=j, value=v)
        c.font = Font(name="Arial", size=10)
        c.fill = PatternFill("solid", start_color=CINZA_LINHA if r % 2 == 0 else BRANCO)
        c.alignment = Alignment(horizontal="center")
        border_thin(c)
        # Vermelho para queda, verde para alta
        if j == 6 and isinstance(v, float):
            c.font = Font(name="Arial", size=10, color=(VERMELHO if v < 0 else "1B5E20"), bold=True)

# Gráfico de linha — receita mensal
chart = LineChart()
chart.title = "Receita Mensal 2024"
chart.style = 10
chart.y_axis.title = "Receita (R$)"
chart.x_axis.title = "Mês"
data_ref = Reference(ws2, min_col=2, max_col=2, min_row=1, max_row=13)
cats  = Reference(ws2, min_col=1, min_row=2, max_row=13)
chart.add_data(data_ref, titles_from_data=True)
chart.set_categories(cats)
chart.shape = 4
ws2.add_chart(chart, "H2")

auto_width(ws2)

# ── Aba 3: Produtos ───────────────────────────────────────────────────────────
ws3 = wb.create_sheet("🛒 Produtos")
ws3.sheet_view.showGridLines = False

headers3 = ["Rank","Produto","Receita (R$)","Lucro (R$)","Unidades","Pedidos","Share Receita (%)"]
for j, h in enumerate(headers3, 1):
    c = ws3.cell(row=1, column=j, value=h)
    header_style(c)

for i, row in produtos_rank.iterrows():
    r = i + 2
    vals = [
        int(row["rank"]),
        row["produto"],
        round(row["receita"], 2),
        round(row["lucro"], 2),
        int(row["unidades"]),
        int(row["pedidos"]),
        round(row["share_receita"] * 100, 2),
    ]
    for j, v in enumerate(vals, 1):
        c = ws3.cell(row=r, column=j, value=v)
        c.font = Font(name="Arial", size=10, bold=(j == 1))
        c.fill = PatternFill("solid", start_color=AMARELO if i == 0 else (CINZA_LINHA if r % 2 == 0 else BRANCO))
        c.alignment = Alignment(horizontal="center" if j != 2 else "left")
        border_thin(c)

# Gráfico de barras — top produtos
chart2 = BarChart()
chart2.type = "bar"
chart2.title = "Top Produtos por Receita"
chart2.y_axis.title = "Produto"
chart2.x_axis.title = "Receita (R$)"
data_ref2 = Reference(ws3, min_col=3, max_col=3, min_row=1, max_row=len(produtos_rank)+1)
cats2 = Reference(ws3, min_col=2, min_row=2, max_row=len(produtos_rank)+1)
chart2.add_data(data_ref2, titles_from_data=True)
chart2.set_categories(cats2)
ws3.add_chart(chart2, "I2")

auto_width(ws3)

# ── Aba 4: Clientes ───────────────────────────────────────────────────────────
ws4 = wb.create_sheet("👥 Top Clientes")
ws4.sheet_view.showGridLines = False

headers4 = ["Rank","Cliente","Receita (R$)","Lucro (R$)","Pedidos","Ticket Médio (R$)"]
for j, h in enumerate(headers4, 1):
    c = ws4.cell(row=1, column=j, value=h)
    header_style(c)

for i, row in clientes_rank.iterrows():
    r = i + 2
    vals = [
        int(row["rank"]),
        row["cliente"],
        round(row["receita"], 2),
        round(row["lucro"], 2),
        int(row["pedidos"]),
        round(row["ticket_medio"], 2),
    ]
    for j, v in enumerate(vals, 1):
        c = ws4.cell(row=r, column=j, value=v)
        c.font = Font(name="Arial", size=10)
        c.fill = PatternFill("solid", start_color=CINZA_LINHA if r % 2 == 0 else BRANCO)
        c.alignment = Alignment(horizontal="center" if j != 2 else "left")
        border_thin(c)

auto_width(ws4)

# ── Aba 5: Região x Mês ───────────────────────────────────────────────────────
ws5 = wb.create_sheet("🗺️ Região x Mês")
ws5.sheet_view.showGridLines = False

ws5.cell(row=1, column=1, value="Região \\ Mês")
header_style(ws5.cell(row=1, column=1))

for j, mes in enumerate(regiao_mes.columns, 2):
    c = ws5.cell(row=1, column=j, value=mes)
    header_style(c)

for i, (regiao, row_data) in enumerate(regiao_mes.iterrows(), 2):
    c = ws5.cell(row=i, column=1, value=regiao)
    c.font = Font(bold=True, name="Arial", size=10)
    c.fill = PatternFill("solid", start_color=VERDE_CLARO)
    c.alignment = Alignment(horizontal="center")
    border_thin(c)
    for j, val in enumerate(row_data, 2):
        cell = ws5.cell(row=i, column=j, value=round(val, 2))
      
        is_marco = (j == 4)  
        cell.font = Font(name="Arial", size=10)
        cell.fill = PatternFill("solid", start_color=(AMARELO if is_marco else (CINZA_LINHA if i % 2 == 0 else BRANCO)))
        cell.alignment = Alignment(horizontal="center")
        cell.number_format = "#,##0"
        border_thin(cell)

ws5.freeze_panes = "B2"
auto_width(ws5)

ws6 = wb.create_sheet("📋 Dados Limpos")
ws6.sheet_view.showGridLines = False

export_cols = ["data","cliente","produto","categoria","quantidade",
               "preco_unitario","desconto_pct","receita_liquida","lucro","margem_pct","regiao","canal"]
df_export = df[export_cols].copy()
df_export["data"] = df_export["data"].astype(str)

for j, col in enumerate(export_cols, 1):
    c = ws6.cell(row=1, column=j, value=col.upper().replace("_", " "))
    header_style(c, size=9)

for i, row in df_export.head(500).iterrows(): 
    r = i + 2
    for j, col in enumerate(export_cols, 1):
        v = row[col]
        c = ws6.cell(row=r, column=j, value=v)
        c.font = Font(name="Arial", size=9)
        c.fill = PatternFill("solid", start_color=CINZA_LINHA if r % 2 == 0 else BRANCO)
        c.alignment = Alignment(horizontal="center")

auto_width(ws6, min_w=8, max_w=25)

OUTPUT = "analise_vendas_2024.xlsx"
wb.save(OUTPUT)


df[export_cols].to_csv("vendas_2024_limpo.csv", index=False)

print(f"\n✅ Relatório exportado: {OUTPUT}")
print(f"✅ CSV exportado: vendas_2024_limpo.csv")