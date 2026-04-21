# 📊 Sales Analysis Pipeline — Python & Pandas

A professional-grade sales data analysis pipeline built with Python, featuring automated data cleaning, business insights generation, and a formatted Excel report export.

## 🚀 Overview

This project simulates a real-world ETL and analytics workflow for an e-commerce company. It generates a realistic fictional dataset, performs data cleaning, runs multi-dimensional analyses, and exports a fully formatted Excel report with charts and KPIs — ready to be delivered to stakeholders.

## 📸 Preview

> Excel report with 6 sheets: Executive Dashboard, Monthly Revenue, Products, Top Customers, Region × Month breakdown, and Clean Data export.

## 🛠️ Tech Stack

| Tool | Purpose |
|------|---------|
| `pandas` | Data manipulation, aggregation, cleaning |
| `openpyxl` | Excel report generation with formatting and charts |
| `faker` | Realistic Brazilian fictional data generation |
| `numpy` | Numerical operations and random seeding |

## ✅ Features

### Data Cleaning
- Removes exact duplicate rows
- Handles null values (price → median imputation, quantity → default 1)
- Derives calculated columns: `net_revenue`, `profit`, `margin_pct`, `discount_value`

### Analyses
- **Monthly revenue** with MoM variation (highlighted in red/green)
- **Top products** ranked by revenue, profit, units sold and revenue share
- **Top 20 customers** ranked by profit with average ticket
- **Region × Month pivot** to spot geographic trends

### Automatic Insights
The pipeline generates business insights programmatically — no hardcoded values:
- Worst and best months with % variation
- Regional anomalies (e.g. March drop in the Northeast region)
- Product concentration (revenue share of top product)
- Customer concentration (Pareto-style analysis)
- Most profitable sales channel by average margin

### Report Export
- **Excel (.xlsx)** — 6 formatted sheets with KPI cards, line/bar charts, color coding and insights embedded in the Dashboard tab
- **CSV** — clean dataset ready for BI tools (Power BI, Tableau, etc.)

## 📁 Project Structure

```
sales-analysis-pandas/
├── sales_analysis.py       # Main pipeline script
├── analise_vendas_2024.xlsx # Generated Excel report
├── vendas_2024_limpo.csv    # Cleaned dataset export
└── README.md
```

## ▶️ How to Run

**1. Clone the repository**
```bash
git clone https://github.com/your-username/sales-analysis-pandas
cd sales-analysis-pandas
```

**2. Install dependencies**
```bash
pip install pandas openpyxl faker numpy
```

**3. Run the pipeline**
```bash
python sales_analysis.py
```

The Excel report and CSV will be generated in the same directory.

## 📊 Sample Insights Generated

```
📉 Worst month: Mar (R$ 439,310) — -6.2% vs previous month
📈 Best month: Dec (R$ 873,704)
🔍 March drop: Northeast revenue R$ 43,887 vs R$ 98,856 avg of other regions
🏆 Top product: Notebook Pro X — R$ 2,483,191 (32.3% of total revenue)
👥 Top 10 customers represent 8.0% of total profit
💡 Most profitable channel: Telesales (avg margin 39.0%)
```

## 🔄 Next Steps / Roadmap

- [ ] Interactive charts with `plotly`
- [ ] Web dashboard with `Streamlit`
- [ ] Integration with a real Kaggle dataset
- [ ] Automated scheduling with `APScheduler`

## 👨‍💻 Author

**Marcelo** — Back-end Developer | Systems Analysis & Development student  
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-blue)](https://www.linkedin.com/in/marcelo-magalh%C3%A3es-848652333/)
[![GitHub](https://img.shields.io/badge/GitHub-Follow-black)](https://github.com/celomagac)
