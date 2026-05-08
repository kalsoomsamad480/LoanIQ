import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="LoanIQ — Bank Loan Calculator",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600&family=DM+Mono:wght@400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

/* Hide Streamlit default header/footer */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header {visibility: hidden;}

/* Sidebar */
[data-testid="stSidebar"] {
    background: #0A0F1E;
    border-right: 1px solid #1E2740;
}
[data-testid="stSidebar"] * {
    color: #E2E8F5 !important;
}
[data-testid="stSidebar"] .stSlider > div > div > div {
    background: #1A2444 !important;
}
[data-testid="stSidebar"] label {
    font-size: 13px !important;
    font-weight: 500 !important;
    letter-spacing: 0.03em;
    color: #8899BB !important;
}
[data-testid="stSidebar"] input {
    background: #1A2444 !important;
    border: 1px solid #2A3A60 !important;
    color: #E2E8F5 !important;
    font-family: 'DM Mono', monospace !important;
    border-radius: 6px !important;
}

/* Metric cards */
[data-testid="metric-container"] {
    background: #F8FAFF;
    border: 1px solid #E0E8FF;
    border-radius: 12px;
    padding: 1rem;
}

/* Main area */
.main .block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1200px;
}

/* Custom title */
.app-header {
    background: linear-gradient(135deg, #0A0F1E 0%, #1A2444 100%);
    color: white;
    padding: 2rem 2.5rem;
    border-radius: 16px;
    margin-bottom: 2rem;
    position: relative;
    overflow: hidden;
}
.app-header::before {
    content: '';
    position: absolute;
    top: -40px; right: -40px;
    width: 200px; height: 200px;
    background: radial-gradient(circle, rgba(59,130,246,0.2) 0%, transparent 70%);
    border-radius: 50%;
}
.app-header h1 {
    font-size: 2.2rem;
    font-weight: 600;
    margin: 0;
    letter-spacing: -0.02em;
}
.app-header p {
    color: #8899BB;
    margin: 0.4rem 0 0;
    font-size: 1rem;
}

/* Highlight card */
.highlight-card {
    background: #0A0F1E;
    color: white;
    border-radius: 14px;
    padding: 1.5rem;
    text-align: center;
    margin-bottom: 1rem;
}
.highlight-card .label {
    font-size: 12px;
    color: #8899BB;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-bottom: 8px;
}
.highlight-card .value {
    font-family: 'DM Mono', monospace;
    font-size: 2rem;
    font-weight: 500;
    color: #60A5FA;
}
.highlight-card .sub {
    font-size: 12px;
    color: #4A5A80;
    margin-top: 4px;
}

/* Info card */
.info-card {
    background: #F8FAFF;
    border: 1px solid #E0E8FF;
    border-radius: 14px;
    padding: 1.2rem 1.5rem;
    text-align: center;
    margin-bottom: 0.5rem;
}
.info-card .label {
    font-size: 11px;
    color: #6B7FA8;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    margin-bottom: 6px;
}
.info-card .value {
    font-family: 'DM Mono', monospace;
    font-size: 1.5rem;
    font-weight: 500;
    color: #0A0F1E;
}

.section-header {
    font-size: 13px;
    font-weight: 600;
    color: #6B7FA8;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin: 1.5rem 0 0.8rem;
    border-top: 1px solid #E0E8FF;
    padding-top: 1.2rem;
}

.badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 500;
}
.badge-blue { background: #DBEAFE; color: #1D4ED8; }
.badge-green { background: #DCFCE7; color: #166534; }
.badge-amber { background: #FEF3C7; color: #92400E; }
.badge-red { background: #FEE2E2; color: #991B1B; }
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# CALCULATION FUNCTIONS
# ══════════════════════════════════════════════════════════════════════════════

def calculate_fixed_emi(principal, annual_rate, months):
    """Standard flat/fixed EMI calculation."""
    r = annual_rate / 12 / 100
    if r == 0:
        return principal / months
    emi = principal * r * (1 + r)**months / ((1 + r)**months - 1)
    return emi


def build_schedule_fixed(principal, annual_rate, months, currency_sym):
    """Build amortization schedule for fixed-rate loan."""
    r = annual_rate / 12 / 100
    emi = calculate_fixed_emi(principal, annual_rate, months)
    rows = []
    balance = principal
    for m in range(1, months + 1):
        interest = balance * r
        principal_part = emi - interest
        balance = max(0, balance - principal_part)
        rows.append({
            "Month": m,
            "EMI": round(emi, 2),
            "Principal": round(principal_part, 2),
            "Interest": round(interest, 2),
            "Balance": round(balance, 2),
        })
    return pd.DataFrame(rows)


def build_schedule_reducing(principal, annual_rate, months, currency_sym):
    """Build amortization schedule for reducing balance loan."""
    r = annual_rate / 12 / 100
    principal_per_month = principal / months
    rows = []
    balance = principal
    for m in range(1, months + 1):
        interest = balance * r
        emi = principal_per_month + interest
        balance = max(0, balance - principal_per_month)
        rows.append({
            "Month": m,
            "EMI": round(emi, 2),
            "Principal": round(principal_per_month, 2),
            "Interest": round(interest, 2),
            "Balance": round(balance, 2),
        })
    return pd.DataFrame(rows)


def format_currency(amount, symbol):
    return f"{symbol}{amount:,.0f}"


# ══════════════════════════════════════════════════════════════════════════════
# CHART FUNCTIONS
# ══════════════════════════════════════════════════════════════════════════════

DARK_BG = "#0A0F1E"
CARD_BG = "#F8FAFF"
BLUE = "#3B82F6"
NAVY = "#1E3A8A"
RED_SOFT = "#F87171"
GREEN_SOFT = "#34D399"
GRID_COLOR = "#1E2740"


def chart_breakdown_donut(principal, total_interest, symbol):
    fig = go.Figure(go.Pie(
        labels=["Principal", "Interest"],
        values=[principal, total_interest],
        hole=0.65,
        marker=dict(colors=[BLUE, RED_SOFT], line=dict(color=DARK_BG, width=3)),
        textinfo="percent",
        textfont=dict(size=13, color="white"),
        hovertemplate="<b>%{label}</b><br>%{customdata}<extra></extra>",
        customdata=[
            format_currency(principal, symbol),
            format_currency(total_interest, symbol),
        ],
    ))
    fig.add_annotation(
        text=f"<b>{round(total_interest/principal*100,1)}%</b><br>interest",
        x=0.5, y=0.5, showarrow=False,
        font=dict(size=15, color="white"),
        align="center",
    )
    fig.update_layout(
        paper_bgcolor=DARK_BG, plot_bgcolor=DARK_BG,
        margin=dict(t=10, b=10, l=10, r=10),
        legend=dict(font=dict(color="white", size=12), bgcolor=DARK_BG),
        height=260,
        showlegend=True,
    )
    return fig


def chart_amort_area(df, symbol):
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["Month"], y=df["Principal"],
        name="Principal", fill="tonexty",
        mode="none",
        fillcolor="rgba(59,130,246,0.5)",
        hovertemplate="Month %{x}<br>Principal: " + symbol + "%{y:,.0f}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=df["Month"], y=df["Interest"],
        name="Interest", fill="tozeroy",
        mode="none",
        fillcolor="rgba(248,113,113,0.5)",
        hovertemplate="Month %{x}<br>Interest: " + symbol + "%{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        paper_bgcolor=DARK_BG, plot_bgcolor=DARK_BG,
        margin=dict(t=20, b=20, l=10, r=10),
        legend=dict(font=dict(color="white", size=12), bgcolor=DARK_BG),
        xaxis=dict(color="white", gridcolor=GRID_COLOR, title="Month"),
        yaxis=dict(color="white", gridcolor=GRID_COLOR, title="Amount (" + symbol + ")"),
        height=300,
        hovermode="x unified",
    )
    return fig


def chart_balance_line(df, symbol):
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["Month"], y=df["Balance"],
        mode="lines",
        line=dict(color=GREEN_SOFT, width=2.5),
        fill="tozeroy",
        fillcolor="rgba(52,211,153,0.08)",
        hovertemplate="Month %{x}<br>Balance: " + symbol + "%{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        paper_bgcolor=DARK_BG, plot_bgcolor=DARK_BG,
        margin=dict(t=20, b=20, l=10, r=10),
        xaxis=dict(color="white", gridcolor=GRID_COLOR, title="Month"),
        yaxis=dict(color="white", gridcolor=GRID_COLOR, title="Outstanding (" + symbol + ")"),
        height=300,
        showlegend=False,
    )
    return fig


def chart_emi_bar(df, symbol):
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=df["Month"], y=df["Principal"],
        name="Principal",
        marker_color=BLUE,
        hovertemplate="Month %{x}<br>Principal: " + symbol + "%{y:,.0f}<extra></extra>",
    ))
    fig.add_trace(go.Bar(
        x=df["Month"], y=df["Interest"],
        name="Interest",
        marker_color=RED_SOFT,
        hovertemplate="Month %{x}<br>Interest: " + symbol + "%{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        barmode="stack",
        paper_bgcolor=DARK_BG, plot_bgcolor=DARK_BG,
        margin=dict(t=20, b=20, l=10, r=10),
        legend=dict(font=dict(color="white", size=12), bgcolor=DARK_BG),
        xaxis=dict(color="white", gridcolor=GRID_COLOR, title="Month"),
        yaxis=dict(color="white", gridcolor=GRID_COLOR, title="EMI breakdown (" + symbol + ")"),
        height=300,
    )
    return fig


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR INPUTS
# ══════════════════════════════════════════════════════════════════════════════

with st.sidebar:
    st.markdown("## 🏦 LoanIQ")
    st.markdown("---")

    st.markdown("### Loan Parameters")

    currency_options = {"$ USD": "$", "£ GBP": "£", "€ EUR": "€", "₹ INR": "₹", "PKR ₨": "₨"}
    currency_label = st.selectbox("Currency", list(currency_options.keys()), index=0)
    sym = currency_options[currency_label]

    loan_amount = st.number_input(
        "Loan Amount", min_value=10_000, max_value=100_000_000,
        value=500_000, step=10_000,
        help="Total loan principal amount"
    )

    annual_rate = st.slider(
        "Annual Interest Rate (%)", min_value=1.0, max_value=30.0,
        value=8.5, step=0.1,
        help="Annual percentage rate (APR)"
    )

    tenure_years = st.slider(
        "Loan Tenure (Years)", min_value=1, max_value=30,
        value=20, step=1,
        help="Repayment period in years"
    )

    loan_type = st.radio(
        "Interest Type",
        ["Fixed Rate", "Reducing Balance"],
        help="Fixed: same EMI throughout. Reducing: EMI decreases over time."
    )

    st.markdown("---")
    st.markdown("### Compare Two Scenarios")
    enable_compare = st.checkbox("Enable Comparison", value=False)

    if enable_compare:
        st.markdown("**Scenario B**")
        loan_amount_b = st.number_input("Loan Amount B", min_value=10_000, max_value=100_000_000, value=loan_amount, step=10_000)
        annual_rate_b = st.slider("Interest Rate B (%)", 1.0, 30.0, annual_rate + 1.0, 0.1)
        tenure_years_b = st.slider("Tenure B (Years)", 1, 30, tenure_years, 1)

    st.markdown("---")
    st.caption("Built with Python + Streamlit · Deployed on Streamlit Cloud")


# ══════════════════════════════════════════════════════════════════════════════
# MAIN CALCULATIONS
# ══════════════════════════════════════════════════════════════════════════════

months = tenure_years * 12

if loan_type == "Fixed Rate":
    df = build_schedule_fixed(loan_amount, annual_rate, months, sym)
else:
    df = build_schedule_reducing(loan_amount, annual_rate, months, sym)

emi_first = df["EMI"].iloc[0]
emi_last = df["EMI"].iloc[-1]
total_interest = df["Interest"].sum()
total_payable = df["EMI"].sum()
interest_pct = total_interest / loan_amount * 100


# ══════════════════════════════════════════════════════════════════════════════
# HEADER
# ══════════════════════════════════════════════════════════════════════════════

st.markdown("""
<div class="app-header">
    <h1>🏦 LoanIQ — Loan Calculator</h1>
    <p>Professional bank-grade loan analysis · Amortization · Comparison</p>
</div>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# KEY METRICS ROW
# ══════════════════════════════════════════════════════════════════════════════

col1, col2, col3, col4 = st.columns(4)

with col1:
    label = "Monthly EMI" if loan_type == "Fixed Rate" else "First EMI"
    st.markdown(f"""
    <div class="highlight-card">
        <div class="label">{label}</div>
        <div class="value">{format_currency(emi_first, sym)}</div>
        <div class="sub">{loan_type}</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class="info-card">
        <div class="label">Total Payable</div>
        <div class="value">{format_currency(total_payable, sym)}</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div class="info-card">
        <div class="label">Total Interest</div>
        <div class="value">{format_currency(total_interest, sym)}</div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown(f"""
    <div class="info-card">
        <div class="label">Interest Burden</div>
        <div class="value">{interest_pct:.1f}%</div>
    </div>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# CHARTS — ROW 1
# ══════════════════════════════════════════════════════════════════════════════

st.markdown('<div class="section-header">Visual Analysis</div>', unsafe_allow_html=True)

c1, c2, c3 = st.columns([1, 1.5, 1.5])

with c1:
    st.markdown("**Cost Breakdown**")
    st.plotly_chart(chart_breakdown_donut(loan_amount, total_interest, sym), use_container_width=True)

with c2:
    st.markdown("**Principal vs Interest Over Time**")
    st.plotly_chart(chart_amort_area(df, sym), use_container_width=True)

with c3:
    st.markdown("**Outstanding Balance**")
    st.plotly_chart(chart_balance_line(df, sym), use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# CHARTS — ROW 2
# ══════════════════════════════════════════════════════════════════════════════

st.markdown("**Monthly EMI Breakdown (Stacked)**")
st.plotly_chart(chart_emi_bar(df, sym), use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# COMPARISON SECTION
# ══════════════════════════════════════════════════════════════════════════════

if enable_compare:
    months_b = tenure_years_b * 12
    if loan_type == "Fixed Rate":
        df_b = build_schedule_fixed(loan_amount_b, annual_rate_b, months_b, sym)
    else:
        df_b = build_schedule_reducing(loan_amount_b, annual_rate_b, months_b, sym)

    total_interest_b = df_b["Interest"].sum()
    total_payable_b = df_b["EMI"].sum()
    emi_b = df_b["EMI"].iloc[0]

    st.markdown('<div class="section-header">Scenario Comparison</div>', unsafe_allow_html=True)

    ca, cb = st.columns(2)

    with ca:
        st.markdown("**Scenario A (Current)**")
        st.metric("First EMI", format_currency(emi_first, sym))
        st.metric("Total Interest", format_currency(total_interest, sym))
        st.metric("Total Payable", format_currency(total_payable, sym))

    with cb:
        st.metric_delta = emi_b - emi_first
        st.markdown("**Scenario B**")
        st.metric("First EMI", format_currency(emi_b, sym), delta=f"{sym}{emi_b - emi_first:+,.0f}")
        st.metric("Total Interest", format_currency(total_interest_b, sym), delta=f"{sym}{total_interest_b - total_interest:+,.0f}")
        st.metric("Total Payable", format_currency(total_payable_b, sym), delta=f"{sym}{total_payable_b - total_payable:+,.0f}")

    fig_cmp = go.Figure()
    fig_cmp.add_trace(go.Bar(name="Scenario A", x=["Principal", "Interest", "Total Payable"],
                             y=[loan_amount, total_interest, total_payable], marker_color=BLUE))
    fig_cmp.add_trace(go.Bar(name="Scenario B", x=["Principal", "Interest", "Total Payable"],
                             y=[loan_amount_b, total_interest_b, total_payable_b], marker_color=RED_SOFT))
    fig_cmp.update_layout(
        barmode="group", paper_bgcolor=DARK_BG, plot_bgcolor=DARK_BG,
        legend=dict(font=dict(color="white"), bgcolor=DARK_BG),
        xaxis=dict(color="white"), yaxis=dict(color="white", gridcolor=GRID_COLOR),
        height=320, margin=dict(t=20, b=20, l=10, r=10),
    )
    st.plotly_chart(fig_cmp, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# AMORTIZATION TABLE
# ══════════════════════════════════════════════════════════════════════════════

st.markdown('<div class="section-header">Amortization Schedule</div>', unsafe_allow_html=True)

show_all = st.checkbox("Show full schedule", value=False)
display_df = df if show_all else df.head(24)

# Format for display
display_formatted = display_df.copy()
for col in ["EMI", "Principal", "Interest", "Balance"]:
    display_formatted[col] = display_formatted[col].apply(lambda x: format_currency(x, sym))

st.dataframe(
    display_formatted,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Month": st.column_config.NumberColumn("Month", width="small"),
        "EMI": st.column_config.TextColumn("EMI"),
        "Principal": st.column_config.TextColumn("Principal Paid"),
        "Interest": st.column_config.TextColumn("Interest Paid"),
        "Balance": st.column_config.TextColumn("Outstanding Balance"),
    }
)

# Download
csv = df.to_csv(index=False)
st.download_button(
    label="⬇️ Download Full Schedule (CSV)",
    data=csv,
    file_name=f"loan_schedule_{loan_amount}_{annual_rate}pct_{tenure_years}yrs.csv",
    mime="text/csv",
)


# ══════════════════════════════════════════════════════════════════════════════
# LOAN SUMMARY CARD
# ══════════════════════════════════════════════════════════════════════════════

st.markdown('<div class="section-header">Loan Summary</div>', unsafe_allow_html=True)

summary_data = {
    "Parameter": ["Loan Amount", "Annual Rate", "Loan Type", "Tenure", "Total Months",
                  "First EMI", "Last EMI", "Total Interest", "Total Payable", "Interest Burden"],
    "Value": [
        format_currency(loan_amount, sym),
        f"{annual_rate:.2f}%",
        loan_type,
        f"{tenure_years} years",
        f"{months} months",
        format_currency(emi_first, sym),
        format_currency(emi_last, sym),
        format_currency(total_interest, sym),
        format_currency(total_payable, sym),
        f"{interest_pct:.1f}% of principal",
    ]
}

summary_df = pd.DataFrame(summary_data)
st.dataframe(summary_df, use_container_width=True, hide_index=True)

st.caption("LoanIQ · Built with Python, Streamlit & Plotly · © 2025")
