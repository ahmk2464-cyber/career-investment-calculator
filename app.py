import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Career Investment Calculator",
    page_icon="🎓",
    layout="wide",
)


def calculate_career_investment(
    items_df: pd.DataFrame,
    current_annual_income: float,
    expected_annual_income: float,
    monthly_opportunity_cost: float,
    study_months: int,
    horizon_years: int,
) -> dict:
    """Calculates total career investment, payback period, cumulative cashflow, and ROI."""
    df = items_df.copy()
    if not df.empty:
        df["cost"] = pd.to_numeric(df["cost"], errors="coerce").fillna(0.0).clip(lower=0.0)
        df["months"] = (
            pd.to_numeric(df["months"], errors="coerce").fillna(1).clip(lower=1).astype(int)
        )
        df["effective_months"] = df.apply(
            lambda r: r["months"] if r["invest_type"] == "monthly" else 1, axis=1
        )
        df["total_cost"] = df["cost"] * df["effective_months"]
    else:
        df = pd.DataFrame(
            columns=["category", "name", "invest_type", "cost", "months", "effective_months", "total_cost"]
        )

    direct_investment = float(df["total_cost"].sum()) if not df.empty else 0.0
    opportunity_cost_total = float(monthly_opportunity_cost * study_months)
    total_investment = direct_investment + opportunity_cost_total

    annual_gain = expected_annual_income - current_annual_income
    monthly_gain = annual_gain / 12.0

    payback_months = (
        round(total_investment / monthly_gain, 1) if monthly_gain > 0 else None
    )

    horizon_months = horizon_years * 12
    earning_months = max(horizon_months - study_months, 0)
    gross_income_gain = monthly_gain * earning_months
    net_profit = gross_income_gain - total_investment
    roi_pct = (
        round((net_profit / total_investment) * 100.0, 2)
        if total_investment > 0
        else 0.0
    )

    # منحنى التدفق النقدي التراكمي شهر بشهر
    timeline_rows = []
    cumulative_net = -direct_investment
    for m in range(1, horizon_months + 1):
        if m <= study_months:
            cumulative_net -= monthly_opportunity_cost
        else:
            cumulative_net += monthly_gain
        timeline_rows.append(
            {
                "Month": m,
                "Cumulative Net Return": round(cumulative_net, 2),
            }
        )
    timeline_df = pd.DataFrame(timeline_rows)

    category_summary = (
        df.groupby("category", as_index=False)["total_cost"]
        .sum()
        .sort_values(by="total_cost", ascending=False)
        if not df.empty
        else pd.DataFrame(columns=["category", "total_cost"])
    )

    return {
        "items_df": df,
        "category_summary_df": category_summary,
        "timeline_df": timeline_df,
        "direct_investment": round(direct_investment, 2),
        "opportunity_cost_total": round(opportunity_cost_total, 2),
        "total_investment": round(total_investment, 2),
        "annual_income_gain": round(annual_gain, 2),
        "monthly_income_gain": round(monthly_gain, 2),
        "payback_months": payback_months,
        "gross_income_gain": round(gross_income_gain, 2),
        "net_profit": round(net_profit, 2),
        "roi_pct": roi_pct,
    }


st.title("🎓 Career Investment Calculator")
st.write(
    "احسب التكلفة الحقيقية للاستثمار في مسارك المهني (الدورات، الشهادات، الأدوات، وتكلفة الفرصة البديلة) وقارنها بالزيادة المتوقعة في الدخل وفترة استرداد رأس المال."
)

# إعدادات الدخل والأفق الزمني في الشريط الجانبي
with st.sidebar:
    st.header("💼 معطيات الدخل والمدة")
    currency = st.selectbox("العملة", ["$", "€", "DZD"], index=0)
    current_income = st.number_input(
        f"الدخل السنوي الحالي ({currency})",
        min_value=0.0,
        value=18000.0,
        step=1000.0,
    )
    expected_income = st.number_input(
        f"الدخل السنوي المتوقع بعد التأهيل ({currency})",
        min_value=0.0,
        value=36000.0,
        step=1000.0,
    )
    study_months = st.slider(
        "مدة الدراسة / التفرغ (أشهر)",
        min_value=0,
        max_value=24,
        value=3,
    )
    monthly_opp_cost = st.number_input(
        f"تكلفة الفرصة البديلة شهرياً ({currency})",
        min_value=0.0,
        value=200.0,
        step=50.0,
        help="الدخل المفقود شهرياً أثناء فترة الدراسة أو تقليل ساعات العمل.",
    )
    horizon_years = st.slider(
        "أفق حساب العائد (سنوات)",
        min_value=1,
        max_value=10,
        value=3,
    )

st.subheader("🧾 بنود الاستثمار التعليمي والمهني")
st.caption("يمكنك تعديل الأسعار أو إضافة وحذف بنود مباشرة في الجدول أدناه:")

default_items = pd.DataFrame(
    [
        {
            "category": "Course/Bootcamp",
            "name": "Data Analytics Specialization",
            "invest_type": "monthly",
            "cost": 240.0,
            "months": 3,
        },
        {
            "category": "Certification",
            "name": "SQL & Cloud Associate Exam",
            "invest_type": "one_time",
            "cost": 150.0,
            "months": 1,
        },
        {
            "category": "Books/Tools",
            "name": "Practice labs, books & datasets",
            "invest_type": "one_time",
            "cost": 120.0,
            "months": 1,
        },
    ]
)

edited_items = st.data_editor(
    default_items,
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "category": st.column_config.SelectboxColumn(
            "الفئة",
            options=["Course/Bootcamp", "Certification", "Books/Tools", "Mentorship", "Other"],
            required=True,
        ),
        "name": st.column_config.TextColumn("اسم البند", required=True),
        "invest_type": st.column_config.SelectboxColumn(
            "نوع الدفع",
            options=["one_time", "monthly"],
            required=True,
        ),
        "cost": st.column_config.NumberColumn(
            f"التكلفة ({currency})", min_value=0.0, step=10.0, required=True
        ),
        "months": st.column_config.NumberColumn(
            "عدد الأشهر (للشهري)", min_value=1, max_value=36, step=1, default=1
        ),
    },
)

report = calculate_career_investment(
    items_df=edited_items,
    current_annual_income=current_income,
    expected_annual_income=expected_income,
    monthly_opportunity_cost=monthly_opp_cost,
    study_months=study_months,
    horizon_years=horizon_years,
)

st.markdown("---")

# بطاقات المؤشرات الرئيسية
k1, k2, k3, k4 = st.columns(4)
k1.metric("إجمالي الاستثمار", f"{currency}{report['total_investment']:,.2f}")
k2.metric("الزيادة السنوية في الدخل", f"{currency}{report['annual_income_gain']:,.2f}")
payback_label = (
    f"{report['payback_months']} شهر"
    if report["payback_months"] is not None
    else "غير متاح"
)
k3.metric("فترة استرداد رأس المال", payback_label)
k4.metric(f"العائد (ROI - {horizon_years} سنوات)", f"{report['roi_pct']}%")

st.markdown("---")

# الرسوم البيانية
c_left, c_right = st.columns(2)

with c_left:
    st.subheader("📊 توزيع التكاليف حسب الفئة")
    cost_breakdown = report["category_summary_df"].copy()
    if report["opportunity_cost_total"] > 0:
        opp_row = pd.DataFrame(
            [{"category": "Opportunity Cost", "total_cost": report["opportunity_cost_total"]}]
        )
        cost_breakdown = pd.concat([cost_breakdown, opp_row], ignore_index=True)

    if not cost_breakdown.empty:
        st.bar_chart(cost_breakdown.set_index("category")["total_cost"])
        st.dataframe(cost_breakdown, use_container_width=True)

with c_right:
    st.subheader("📈 منحنى استرداد الاستثمار والأرباح التراكمية")
    if not report["timeline_df"].empty:
        st.line_chart(
            report["timeline_df"].set_index("Month")["Cumulative Net Return"]
        )
        st.caption(
            "النقطة التي يعبر فيها المنحنى الصفر (0) تمثل لحظة استرداد كامل تكاليفك وبداية الربح الصافي."
        )

# تصدير التقرير بصيغة CSV
st.markdown("---")
export_df = report["items_df"].copy()
csv_bytes = export_df.to_csv(index=False).encode("utf-8")
st.download_button(
    label="📥 تحميل تفاصيل الاستثمار المهني (CSV)",
    data=csv_bytes,
    file_name="career_investment_report.csv",
    mime="text/csv",
)
