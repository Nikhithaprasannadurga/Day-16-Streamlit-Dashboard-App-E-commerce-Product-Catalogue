import json
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from src.data_pipeline import generate_sales_data, prepare_sales_data, validate_sales_data

ROOT = Path(__file__).resolve().parent
cfg = json.loads((ROOT / "config" / "settings.json").read_text(encoding="utf-8"))

st.set_page_config(page_title="E-commerce Sales Intelligence", page_icon="📊",
                   layout="wide", initial_sidebar_state="expanded")

@st.cache_data(show_spinner="Loading and preparing sales data...")
def load_data():
    path = ROOT / "data" / "historical_sales.csv"
    if path.exists():
        raw = pd.read_csv(path)
    else:
        raw = generate_sales_data(cfg["record_count"], cfg["random_seed"],
                                  cfg["date_start"], cfg["date_end"])
    return prepare_sales_data(raw)

st.title("E-commerce Sales Intelligence")
st.caption("Historical sales analysis • Interactive dashboard • Synthetic demonstration data")

try:
    data = load_data()
    validate_sales_data(data)
except Exception as exc:
    st.error(f"Unable to load valid sales data: {exc}")
    st.stop()

with st.sidebar:
    st.header("Dashboard filters")
    categories = sorted(data["product_category"].unique().tolist())
    regions = sorted(data["region"].unique().tolist())
    selected_categories = st.multiselect("Product category", categories, default=categories)
    selected_regions = st.multiselect("Region", regions, default=regions)
    min_date = data["order_date"].min().date()
    max_date = data["order_date"].max().date()
    date_range = st.date_input("Order date range", value=(min_date, max_date),
                               min_value=min_date, max_value=max_date)
    st.caption(f"Dataset records: {len(data):,}")

filtered = data[data["product_category"].isin(selected_categories) &
                data["region"].isin(selected_regions)].copy()
if isinstance(date_range, tuple) and len(date_range) == 2:
    filtered = filtered[filtered["order_date"].dt.date.between(date_range[0], date_range[1])]

if filtered.empty:
    st.warning("No records match the selected filters. Change the filters to view results.")
    st.stop()

total_sales = filtered["sales"].sum()
total_orders = filtered["order_id"].nunique()
total_units = filtered["quantity"].sum()
avg_order_value = total_sales / total_orders if total_orders else 0

m1, m2, m3, m4 = st.columns(4)
m1.metric("Total sales", f"₹{total_sales:,.0f}")
m2.metric("Orders", f"{total_orders:,}")
m3.metric("Units sold", f"{total_units:,}")
m4.metric("Average order value", f"₹{avg_order_value:,.0f}")

monthly = filtered.groupby("year_month", as_index=False).agg(
    sales=("sales", "sum"), orders=("order_id", "nunique"))
category_sales = filtered.groupby("product_category", as_index=False)["sales"].sum().sort_values("sales", ascending=False)
region_sales = filtered.groupby("region", as_index=False)["sales"].sum().sort_values("sales", ascending=False)
product_sales = filtered.groupby("product_name", as_index=False).agg(
    sales=("sales", "sum"), units=("quantity", "sum")).sort_values("sales", ascending=False).head(10)

left, right = st.columns(2)
with left:
    st.subheader("Monthly sales trend")
    fig = px.line(monthly, x="year_month", y="sales", markers=True,
                  labels={"year_month": "Month", "sales": "Sales (₹)"})
    fig.update_layout(xaxis_tickangle=-45, margin=dict(l=10, r=10, t=25, b=10))
    st.plotly_chart(fig, use_container_width=True)
with right:
    st.subheader("Sales by product category")
    fig = px.bar(category_sales, x="product_category", y="sales", color="product_category",
                 labels={"product_category": "Category", "sales": "Sales (₹)"})
    fig.update_layout(showlegend=False, margin=dict(l=10, r=10, t=25, b=10))
    st.plotly_chart(fig, use_container_width=True)

left, right = st.columns(2)
with left:
    st.subheader("Regional sales contribution")
    fig = px.pie(region_sales, names="region", values="sales", hole=0.45)
    st.plotly_chart(fig, use_container_width=True)
with right:
    st.subheader("Top 10 products")
    fig = px.bar(product_sales.sort_values("sales"), x="sales", y="product_name",
                 orientation="h", hover_data=["units"],
                 labels={"sales": "Sales (₹)", "product_name": "Product"})
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Filtered historical sales data")
st.dataframe(filtered.sort_values("order_date", ascending=False), use_container_width=True, hide_index=True)
st.download_button("Download filtered data (CSV)", filtered.to_csv(index=False).encode("utf-8"),
                   file_name="filtered_historical_sales.csv", mime="text/csv")
