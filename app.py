import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np

st.set_page_config(
    layout="wide",
    page_title="Business Story Dashboard",
    page_icon="📊",
)

PALETTE = {
    "Electronics": "#EF553B",
    "Clothing":    "#636EFA",
    "Home":        "#00CC96",
    "Books":       "#AB63FA",
    "Sports":      "#FFA15A",
    "Premium":     "#19D3F3",
    "Standard":    "#FF6692",
    "Budget":      "#B6E880",
    "North":       "#1F77B4",
    "South":       "#FF7F0E",
    "East":        "#2CA02C",
    "West":        "#D62728",
}

@st.cache_data
def load_data():
    try:
        df = pd.read_csv("business_data.csv", parse_dates=["date"])
    except FileNotFoundError:
        # Генерируем данные на лету, если файл не найден
        from generate_business_data import generate_business_data
        df = generate_business_data()
    df["margin"] = df["profit"] / df["revenue"] * 100  # маржа в %
    df["year"]   = df["date"].dt.year
    df["month"]  = df["date"].dt.to_period("M").astype(str)
    return df


df = load_data()

if "step" not in st.session_state:
    st.session_state.step = 0

STEPS = [
    "🌐 Обзор бизнеса",
    "🔍 Аномалия",
    "🧩 Сегменты",
    "🔎 Причина",
    "💡 What-if сценарий",
    "✅ Рекомендации",
]

with st.sidebar:
    st.image(
        "https://img.icons8.com/fluency/96/combo-chart.png",
        width=80,
    )
    st.title("Навигация")

    step_choice = st.radio(
        "Выберите шаг истории:",
        STEPS,
        index=st.session_state.step,
    )
    st.session_state.step = STEPS.index(step_choice)

    st.divider()
    st.subheader("🔧 Глобальные фильтры")

    all_cats  = sorted(df["category"].unique().tolist())
    all_regs  = sorted(df["region"].unique().tolist())
    all_segs  = sorted(df["segment"].unique().tolist())

    sel_cats = st.multiselect("Категории", all_cats, default=all_cats)
    sel_regs = st.multiselect("Регионы",   all_regs, default=all_regs)
    sel_segs = st.multiselect("Сегменты",  all_segs, default=all_segs)

    st.divider()
    st.caption("Данные: синтетические продажи интернет-магазина, 2023–2024")

#  фильтры
mask = (
    df["category"].isin(sel_cats) &
    df["region"].isin(sel_regs) &
    df["segment"].isin(sel_segs)
)
dff = df[mask].copy()

# вспомогательные функции 
def metric_row(revenue, profit, satisfaction, units):
    """Выводит 4 KPI-метрики в строку."""
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("💰 Выручка",      f"${revenue:,.0f}")
    c2.metric("📈 Прибыль",      f"${profit:,.0f}")
    c3.metric("⭐ Удовл. (avg)", f"{satisfaction:.2f} / 5")
    c4.metric("📦 Единиц продано", f"{units:,}")


def apply_theme(fig, title=""):
    fig.update_layout(
        title=dict(text=title, font=dict(size=18)),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", size=13),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
        margin=dict(l=20, r=20, t=50, b=20),
    )
    fig.update_xaxes(showgrid=True, gridcolor="#e5e5e5", zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor="#e5e5e5", zeroline=False)
    return fig


if st.session_state.step == 0:
    st.title("📊 Шаг 1: Общий обзор бизнеса")
    st.markdown(
        "> **Завязка истории.** Перед тем как искать проблемы — посмотрим на картину целиком. "
        "Компания росла два года подряд, но в деталях скрывается неожиданный сюрприз."
    )

    # KPI
    metric_row(
        dff["revenue"].sum(),
        dff["profit"].sum(),
        dff["customer_satisfaction"].mean(),
        dff["units_sold"].sum(),
    )
    st.divider()

    # динамика выручки и прибыли по месяцам
    monthly = (
        dff.groupby(pd.Grouper(key="date", freq="ME"))
        .agg(revenue=("revenue", "sum"), profit=("profit", "sum"))
        .reset_index()
    )

    fig_line = go.Figure()
    fig_line.add_trace(go.Scatter(
        x=monthly["date"], y=monthly["revenue"],
        name="Выручка", line=dict(color="#636EFA", width=2.5),
        fill="tozeroy", fillcolor="rgba(99,110,250,0.08)",
        hovertemplate="Дата: %{x|%b %Y}<br>Выручка: $%{y:,.0f}<extra></extra>",
    ))
    fig_line.add_trace(go.Scatter(
        x=monthly["date"], y=monthly["profit"],
        name="Прибыль", line=dict(color="#00CC96", width=2.5),
        fill="tozeroy", fillcolor="rgba(0,204,150,0.08)",
        hovertemplate="Дата: %{x|%b %Y}<br>Прибыль: $%{y:,.0f}<extra></extra>",
    ))

    # аннотация сезонного пика
    peak = monthly.loc[monthly["revenue"].idxmax()]
    fig_line.add_annotation(
        x=peak["date"], y=peak["revenue"],
        text="🎄 Сезонный пик",
        showarrow=True, arrowhead=2, arrowcolor="#EF553B",
        font=dict(color="#EF553B", size=12),
        bgcolor="rgba(255,255,255,0.8)", bordercolor="#EF553B", borderwidth=1,
    )
    apply_theme(fig_line, "Динамика выручки и прибыли по месяцам")
    fig_line.update_layout(hovermode="x unified")
    st.plotly_chart(fig_line, use_container_width=True)

    # выручка по категориям
    yearly_cat = (
        dff.groupby(["year", "category"])["revenue"]
        .sum()
        .reset_index()
    )
    fig_bar = px.bar(
        yearly_cat, x="category", y="revenue", color="category",
        facet_col="year", barmode="group",
        color_discrete_map=PALETTE,
        labels={"revenue": "Выручка, $", "category": "Категория"},
        hover_data={"revenue": ":,.0f"},
    )
    apply_theme(fig_bar, "Выручка по категориям (2023 vs 2024)")
    st.plotly_chart(fig_bar, use_container_width=True)

    st.info(
        "🔍 **Инсайт:** Выручка растёт год к году во всех категориях, "
        "однако темп роста неодинаков. Продолжим — ищем аномалию."
    )

elif st.session_state.step == 1:
    st.title("🔍 Шаг 2: Обнаружение аномалии")
    st.markdown(
        "> **Проблема.** На общем графике всё выглядело неплохо. "
        "Но если посмотреть на маржу прибыли по категориям — "
        "категория **Electronics** ведёт себя подозрительно."
    )

    # тепловая карта маржи
    heat_data = (
        dff.groupby(["category", pd.Grouper(key="date", freq="ME")])
        .agg(revenue=("revenue", "sum"), profit=("profit", "sum"))
        .reset_index()
    )
    heat_data["margin"] = heat_data["profit"] / heat_data["revenue"] * 100
    heat_pivot = heat_data.pivot_table(
        index="category",
        columns=heat_data["date"].dt.strftime("%b %Y"),
        values="margin",
    )

    fig_heat = go.Figure(data=go.Heatmap(
        z=heat_pivot.values,
        x=heat_pivot.columns.tolist(),
        y=heat_pivot.index.tolist(),
        colorscale="RdYlGn",
        zmin=25, zmax=45,
        hovertemplate="Категория: %{y}<br>Месяц: %{x}<br>Маржа: %{z:.1f}%<extra></extra>",
        colorbar=dict(title="Маржа, %"),
    ))
    apply_theme(fig_heat, "Тепловая карта маржи прибыли (%) по категории и месяцу")
    fig_heat.update_layout(xaxis_tickangle=-45)
    st.plotly_chart(fig_heat, use_container_width=True)

    heat_data["is_elec"] = heat_data["category"].map(
        lambda c: "Electronics" if c == "Electronics" else "Другие категории"
    )
    avg_margin = (
        heat_data.groupby(["date", "is_elec"])["margin"]
        .mean()
        .reset_index()
    )

    fig_compare = px.line(
        avg_margin, x="date", y="margin",
        color="is_elec",
        color_discrete_map={"Electronics": "#EF553B", "Другие категории": "#636EFA"},
        labels={"margin": "Маржа, %", "date": "Дата", "is_elec": ""},
        markers=False,
    )
    mid_start = pd.Timestamp("2023-05-01")
    mid_end   = pd.Timestamp("2023-09-30")
    fig_compare.add_vrect(
        x0=mid_start, x1=mid_end,
        fillcolor="rgba(239,85,59,0.12)", line_width=0,
        annotation_text="⚠️ Зона просадки маржи",
        annotation_position="top left",
        annotation_font_color="#EF553B",
    )
    apply_theme(fig_compare, "Маржа прибыли: Electronics vs Другие категории")
    fig_compare.update_layout(hovermode="x unified")
    st.plotly_chart(fig_compare, use_container_width=True)

    st.warning(
        "⚠️ **Аномалия найдена:** Маржа Electronics стабильно ниже среднего "
        "по рынку и демонстрирует дополнительный провал в середине 2023 года. "
        "В следующем шаге разберём это по сегментам."
    )

elif st.session_state.step == 2:
    st.title("🧩 Шаг 3: Анализ сегментов")
    st.markdown(
        "> **Разбивка.** Посмотрим, какой сегмент клиентов «тащит» бизнес вверх "
        "и где скрыты потери."
    )

    bubble_data = (
        dff.groupby(["category", "segment"])
        .agg(
            revenue=("revenue", "sum"),
            profit=("profit", "sum"),
            satisfaction=("customer_satisfaction", "mean"),
            units=("units_sold", "sum"),
        )
        .reset_index()
    )
    bubble_data["margin"] = bubble_data["profit"] / bubble_data["revenue"] * 100

    fig_bubble = px.scatter(
        bubble_data,
        x="revenue", y="profit",
        size="satisfaction",
        color="segment",
        symbol="category",
        hover_name="category",
        hover_data={
            "revenue": ":,.0f",
            "profit": ":,.0f",
            "satisfaction": ":.2f",
            "margin": ":.1f",
            "segment": True,
        },
        color_discrete_map={k: PALETTE[k] for k in ["Premium", "Standard", "Budget"]},
        labels={"revenue": "Выручка, $", "profit": "Прибыль, $", "segment": "Сегмент"},
        size_max=40,
    )

    # аннотация для Electronics/Premium
    elec_prem = bubble_data[
        (bubble_data["category"] == "Electronics") &
        (bubble_data["segment"] == "Premium")
    ]
    if not elec_prem.empty:
        fig_bubble.add_annotation(
            x=elec_prem["revenue"].values[0],
            y=elec_prem["profit"].values[0],
            text="Electronics Premium<br>⚠️ низкая удовл.",
            showarrow=True, arrowhead=2,
            font=dict(color="#EF553B", size=11),
            bgcolor="rgba(255,255,255,0.85)",
            bordercolor="#EF553B",
        )
    apply_theme(fig_bubble, "Выручка vs Прибыль по категориям и сегментам (размер = удовлетворённость)")
    st.plotly_chart(fig_bubble, use_container_width=True)

    # доля сегментов в выручке по категориям
    seg_cat = (
        dff.groupby(["category", "segment"])["revenue"]
        .sum()
        .reset_index()
    )
    fig_stacked = px.bar(
        seg_cat, x="category", y="revenue",
        color="segment",
        color_discrete_map={k: PALETTE[k] for k in ["Premium", "Standard", "Budget"]},
        barmode="stack",
        labels={"revenue": "Выручка, $", "category": "Категория", "segment": "Сегмент"},
        hover_data={"revenue": ":,.0f"},
    )
    apply_theme(fig_stacked, "Структура выручки по категориям и сегментам")
    st.plotly_chart(fig_stacked, use_container_width=True)

    st.info(
        "🔍 **Инсайт:** Premium-сегмент обеспечивает наибольшую выручку. "
        "Однако для Electronics пузырёк Premium **меньше** остальных — "
        "это сигнал о низкой удовлетворённости ключевых клиентов."
    )

elif st.session_state.step == 3:
    st.title("🔎 Шаг 4: Анализ причин")
    st.markdown(
        "> **Гипотеза:** падение маржи в Electronics связано со снижением "
        "удовлетворённости клиентов Premium-сегмента, что ведёт к их оттоку."
    )

    col_left, col_right = st.columns(2)

    # удовлетворённость по категориям
    with col_left:
        sat_cat = dff.groupby(["category", "segment"])["customer_satisfaction"].mean().reset_index()
        fig_box = px.bar(
            sat_cat, x="segment", y="customer_satisfaction",
            color="category",
            barmode="group",
            color_discrete_map=PALETTE,
            labels={
                "customer_satisfaction": "Удовл. (avg)",
                "segment": "Сегмент",
                "category": "Категория",
            },
            hover_data={"customer_satisfaction": ":.2f"},
        )
        # линия "хорошего" порога
        fig_box.add_hline(
            y=4.0, line_dash="dash", line_color="#EF553B",
            annotation_text="Порог удовлетворённости 4.0",
            annotation_position="top right",
        )
        apply_theme(fig_box, "Средняя удовлетворённость по категориям и сегментам")
        st.plotly_chart(fig_box, use_container_width=True)

    # динамика удовлетворённости Electronics vs среднее
    with col_right:
        sat_monthly = (
            dff.groupby(["category", pd.Grouper(key="date", freq="ME")])
            ["customer_satisfaction"].mean().reset_index()
        )
        avg_all = (
            dff.groupby(pd.Grouper(key="date", freq="ME"))
            ["customer_satisfaction"].mean().reset_index()
        )
        avg_all["category"] = "Среднее по всем"

        elec_monthly = sat_monthly[sat_monthly["category"] == "Electronics"].copy()
        combined = pd.concat([elec_monthly, avg_all])

        fig_sat_line = px.line(
            combined, x="date", y="customer_satisfaction",
            color="category",
            color_discrete_map={"Electronics": "#EF553B", "Среднее по всем": "#636EFA"},
            labels={
                "customer_satisfaction": "Удовл. (avg)",
                "date": "Дата",
                "category": "",
            },
            markers=True,
        )
        fig_sat_line.add_hline(
            y=4.0, line_dash="dot", line_color="gray",
            annotation_text="4.0 — целевой уровень",
            annotation_position="bottom right",
        )
        apply_theme(fig_sat_line, "Динамика удовлетворённости: Electronics vs среднее")
        fig_sat_line.update_layout(hovermode="x unified")
        st.plotly_chart(fig_sat_line, use_container_width=True)

    corr_data = (
        dff.groupby(["category", "region", "segment"])
        .agg(
            satisfaction=("customer_satisfaction", "mean"),
            revenue=("revenue", "sum"),
            profit=("profit", "sum"),
        )
        .reset_index()
    )
    corr_data["margin"] = corr_data["profit"] / corr_data["revenue"] * 100

    fig_corr = px.scatter(
        corr_data, x="satisfaction", y="margin",
        color="category",
        trendline="ols",
        color_discrete_map=PALETTE,
        labels={
            "satisfaction": "Удовлетворённость (avg)",
            "margin": "Маржа прибыли, %",
            "category": "Категория",
        },
        hover_data={"satisfaction": ":.2f", "margin": ":.1f", "region": True, "segment": True},
        size_max=12,
    )
    apply_theme(fig_corr, "Корреляция: удовлетворённость клиентов → маржа прибыли")
    st.plotly_chart(fig_corr, use_container_width=True)

    corr_val = corr_data["satisfaction"].corr(corr_data["margin"])
    st.error(
        f"📌 **Вывод:** Коэффициент корреляции удовлетворённости и маржи = **{corr_val:.2f}**. "
        "Electronics стабильно ниже порога 4.0 и имеет наименьшую маржу среди всех категорий. "
        "Это подтверждает гипотезу: **низкое качество продукта → отток Premium → падение прибыли**."
    )

elif st.session_state.step == 4:
    st.title("💡 Шаг 5: What-if сценарий")
    st.markdown(
        "> **Моделирование.** Что случится с прибылью, если мы улучшим "
        "удовлетворённость в Electronics и удержим Premium-клиентов?"
    )

    col_ctrl, col_vis = st.columns([1, 2])
    with col_ctrl:
        st.subheader("Параметры сценария")
        sat_boost = st.slider(
            "Рост удовлетворённости Electronics, %",
            min_value=0, max_value=30, value=10, step=1,
        )
        retention_boost = st.slider(
            "Удержание Premium-клиентов, %",
            min_value=0, max_value=20, value=5, step=1,
        )
        margin_improvement = st.slider(
            "Улучшение маржи через оптимизацию затрат, %",
            min_value=0, max_value=10, value=3, step=1,
        )

    # базовые метрики для Electronics
    elec_df = dff[dff["category"] == "Electronics"]
    base_revenue  = elec_df["revenue"].sum()
    base_profit   = elec_df["profit"].sum()
    base_margin   = base_profit / base_revenue * 100

    revenue_boost_factor  = 1 + retention_boost / 100
    margin_boost_factor   = 1 + margin_improvement / 100
    new_revenue = base_revenue * revenue_boost_factor
    new_profit  = new_revenue * (base_margin / 100) * margin_boost_factor

    delta_revenue = new_revenue - base_revenue
    delta_profit  = new_profit  - base_profit

    with col_ctrl:
        st.divider()
        st.metric("Прирост выручки",  f"${delta_revenue:,.0f}", f"+{retention_boost}%")
        st.metric("Прирост прибыли",  f"${delta_profit:,.0f}",  f"+{margin_improvement}%")
        st.metric("Новая маржа",      f"{base_margin * margin_boost_factor:.1f}%",
                  f"+{margin_improvement}%")

    # Waterfall chart
    with col_vis:
        categories_wf = [
            "Текущая прибыль",
            "Удержание Premium",
            "Оптимизация затрат",
            "Прогнозная прибыль",
        ]
        values_wf = [
            base_profit,
            base_profit * retention_boost / 100,
            new_revenue * base_margin / 100 * (margin_boost_factor - 1),
            new_profit,
        ]
        measure_wf = ["absolute", "relative", "relative", "total"]

        fig_wf = go.Figure(go.Waterfall(
            orientation="v",
            measure=measure_wf,
            x=categories_wf,
            y=values_wf,
            connector=dict(line=dict(color="rgb(63,63,63)")),
            increasing=dict(marker_color="#00CC96"),
            decreasing=dict(marker_color="#EF553B"),
            totals=dict(marker_color="#636EFA"),
            hovertemplate="%{x}<br>$%{y:,.0f}<extra></extra>",
            text=[f"${v:,.0f}" for v in values_wf],
            textposition="outside",
        ))
        apply_theme(fig_wf, "Waterfall: влияние сценарных изменений на прибыль Electronics")
        st.plotly_chart(fig_wf, use_container_width=True)

    # сравнение
    monthly_elec = (
        elec_df.groupby(pd.Grouper(key="date", freq="ME"))
        .agg(profit=("profit", "sum"), revenue=("revenue", "sum"))
        .reset_index()
    )
    monthly_elec["profit_scenario"] = (
        monthly_elec["revenue"] * revenue_boost_factor *
        (monthly_elec["profit"] / monthly_elec["revenue"]) * margin_boost_factor
    )

    fig_scenario = go.Figure()
    fig_scenario.add_trace(go.Scatter(
        x=monthly_elec["date"], y=monthly_elec["profit"],
        name="Базовый сценарий",
        line=dict(color="#636EFA", width=2, dash="dot"),
        hovertemplate="%{x|%b %Y}: $%{y:,.0f}<extra>Базовый</extra>",
    ))
    fig_scenario.add_trace(go.Scatter(
        x=monthly_elec["date"], y=monthly_elec["profit_scenario"],
        name="Улучшенный сценарий",
        line=dict(color="#00CC96", width=2.5),
        fill="tonexty", fillcolor="rgba(0,204,150,0.1)",
        hovertemplate="%{x|%b %Y}: $%{y:,.0f}<extra>Сценарий</extra>",
    ))
    apply_theme(fig_scenario, "Прогноз прибыли Electronics: базовый vs улучшенный сценарий")
    fig_scenario.update_layout(hovermode="x unified")
    st.plotly_chart(fig_scenario, use_container_width=True)

    st.success(
        f"✅ При росте удовлетворённости на **{sat_boost}%**, "
        f"удержании Premium на **{retention_boost}%** и оптимизации затрат на **{margin_improvement}%** — "
        f"прирост прибыли Electronics составит **${delta_profit:,.0f}**."
    )

elif st.session_state.step == 5:
    st.title("✅ Шаг 6: Выводы и рекомендации")
    st.markdown(
        "> **Развязка истории.** На основе анализа данных за 2023–2024 сформулированы "
        "конкретные рекомендации для улучшения прибыльности бизнеса."
    )

    # итоговая таблица по категориям
    summary = (
        dff.groupby("category")
        .agg(
            revenue=("revenue", "sum"),
            profit=("profit", "sum"),
            satisfaction=("customer_satisfaction", "mean"),
            units=("units_sold", "sum"),
        )
        .reset_index()
        .sort_values("profit", ascending=False)
    )
    summary["margin_%"] = (summary["profit"] / summary["revenue"] * 100).round(1)
    summary["revenue"]  = summary["revenue"].map("${:,.0f}".format)
    summary["profit"]   = summary["profit"].map("${:,.0f}".format)
    summary["satisfaction"] = summary["satisfaction"].map("{:.2f}".format)
    summary["units"]    = summary["units"].map("{:,}".format)
    summary.columns     = ["Категория", "Выручка", "Прибыль", "Удовл.", "Единиц", "Маржа, %"]

    st.subheader("📋 Итоговая таблица по категориям")
    st.dataframe(summary, use_container_width=True, hide_index=True)

    st.divider()

    # радарный график по категориям
    radar_data = (
        dff.groupby("category")
        .agg(
            revenue_n=("revenue", lambda x: (x.sum() - dff["revenue"].min()) /
                       (dff["revenue"].sum()) * 5),
            profit_n=("profit",  lambda x: (x.sum() - dff["profit"].min()) /
                      (dff["profit"].sum()) * 5),
            satisfaction=("customer_satisfaction", "mean"),
            units_n=("units_sold", lambda x: x.sum() / dff["units_sold"].sum() * 5),
        )
        .reset_index()
    )

    fig_radar = go.Figure()
    dimensions = ["Выручка", "Прибыль", "Удовл.", "Объём продаж"]
    for _, row in radar_data.iterrows():
        fig_radar.add_trace(go.Scatterpolar(
            r=[row["revenue_n"], row["profit_n"], row["satisfaction"], row["units_n"]],
            theta=dimensions,
            fill="toself",
            name=row["category"],
            line=dict(color=PALETTE.get(row["category"], "#888")),
            opacity=0.6,
        ))
    apply_theme(fig_radar, "Профиль категорий по ключевым метрикам")
    fig_radar.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 5])),
        showlegend=True,
    )
    st.plotly_chart(fig_radar, use_container_width=True)

    st.divider()
    st.subheader("🎯 Рекомендации")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("""
        ### 🔴 Приоритет 1: Electronics
        - Провести аудит качества продукции
        - Улучшить послепродажный сервис
        - Запустить программу лояльности для Premium
        - **Цель:** удовлетворённость ≥ 4.0
        """)
    with col2:
        st.markdown("""
        ### 🟡 Приоритет 2: Premium-сегмент
        - Разработать эксклюзивные предложения
        - Персонализировать коммуникацию
        - Установить KPI по удержанию ≥ 85%
        - **Цель:** маржа Premium > 40%
        """)
    with col3:
        st.markdown("""
        ### 🟢 Поддержать лидеров
        - Books и Sports — высокая удовлетворённость
        - Масштабировать успешные практики
        - Использовать как benchmark для Electronics
        - **Цель:** рост выручки ≥ 15% в год
        """)

    st.divider()
    st.markdown("""
    ---
    **📊 Итог истории:**
    > Компания растёт, Premium-сегмент является ключевым драйвером прибыли.
    > Единственная угроза — категория **Electronics**, где низкая удовлетворённость клиентов
    > разрушает маржу. Целевые инвестиции в качество и сервис способны принести
    > дополнительно **+5–8% к общей прибыли** уже в следующем году.
    """)

    st.balloons()
