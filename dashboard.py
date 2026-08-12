import streamlit as st
import sqlite3
import pandas as pd

DB_PATH = "jobs.db"

st.set_page_config(
    page_title="Seraphina 求职仪表盘",
    page_icon="💼",
    layout="wide"
)

st.title("💼 Seraphina 的专属求职仪表盘")
st.markdown("每天自动更新 · 点击链接直接投递")

# 读取数据库
conn = sqlite3.connect(DB_PATH)
df = pd.read_sql_query(
    "SELECT company, title, ai_score as 星级, url as 投递链接, date_found as 发现日期 FROM jobs ORDER BY ai_score DESC, date_found DESC",
    conn
)
conn.close()

if df.empty:
    st.warning("数据库里还没有数据，请先运行 module1_scraper.py！")
else:
    # 顶部数据概览
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("📋 总岗位数", len(df))
    col2.metric("⭐⭐⭐ 三星岗位", len(df[df['星级'] == '⭐⭐⭐']))
    col3.metric("⭐⭐ 二星岗位", len(df[df['星级'] == '⭐⭐']))
    col4.metric("🏢 覆盖公司数", df['company'].nunique())
    
    st.divider()
    
    # 筛选器
    col_filter1, col_filter2 = st.columns(2)
    with col_filter1:
        star_filter = st.multiselect(
            "按星级筛选",
            options=['⭐⭐⭐', '⭐⭐', '⭐'],
            default=['⭐⭐⭐', '⭐⭐']  # 默认只显示二星以上
        )
    with col_filter2:
        company_filter = st.multiselect(
            "按公司筛选",
            options=sorted(df['company'].unique().tolist()),
            default=[]
        )
    
    # 过滤数据
    filtered_df = df[df['星级'].isin(star_filter)] if star_filter else df
    if company_filter:
        filtered_df = filtered_df[filtered_df['company'].isin(company_filter)]
    
    st.markdown(f"### 📊 共找到 {len(filtered_df)} 个匹配岗位")
    
    # 展示岗位表格，链接可以直接点击
    st.dataframe(
        filtered_df,
        column_config={
            "投递链接": st.column_config.LinkColumn(
                "🔗 投递链接",
                display_text="点击投递"
            ),
            "星级": st.column_config.TextColumn("⭐ 匹配度"),
            "company": st.column_config.TextColumn("🏢 公司"),
            "title": st.column_config.TextColumn("📝 岗位名称"),
            "发现日期": st.column_config.TextColumn("📅 发现日期"),
        },
        use_container_width=True,
        hide_index=True
    )