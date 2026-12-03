
import pandas as pd
import streamlit as st
import plotly.express as px

from atlas_data import fetch_table, load_atlas_data

st.set_page_config(
    page_title="Loopster | Portfolio Growth Engine",
    page_icon="🌐",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background: #080f1d;
    color: #e2e8f0;
}
[data-testid="stHeader"] {
    background: transparent;
}
[data-testid="stSidebar"] {
    background: #101a2b;
}
[data-testid="stMetric"] {
    background: #111e30;
    border: 1px solid #293b54;
    border-radius: 14px;
    padding: 20px;
}
[data-testid="stMetricValue"] {
    color: #5eead4;
}
[data-testid="stVerticalBlockBorderWrapper"] {
    background: #111b2b;
    border-radius: 12px;
}
h1, h2, h3 {
    color: #f8fafc !important;
}
.stTabs [data-baseweb="tab"] {
    padding: 14px;
}
.hero {
    background: linear-gradient(120deg, #132b42, #101827);
    border: 1px solid #29445c;
    border-radius: 18px;
    padding: 30px;
    margin-bottom: 24px;
}
.hero h1 {
    font-size: 42px;
    margin-bottom: 6px;
}
.eyebrow {
    color: #5eead4;
    font-size: 12px;
    letter-spacing: 3px;
    font-weight: 700;
}
</style>
""", unsafe_allow_html=True)


@st.cache_data(ttl=120)
def database():
    data = load_atlas_data()
    data["loopster_research"] = fetch_table(
        "loopster_research",
        {"select": "research_type,research_data,source_file", "order": "id.asc"},
    )
    return data


def research_rows(research, research_type, source_file):
    if research.empty:
        return pd.DataFrame()

    rows = research.loc[
        (research["research_type"] == research_type)
        & research["source_file"].fillna("").astype(str).str.endswith(source_file),
        "research_data",
    ]
    return pd.DataFrame(
        [row for row in rows if isinstance(row, dict)]
    ).fillna("")


def field(row, *names):
    for name in names:
        value = row.get(name, "")
        if pd.notna(value) and str(value).strip():
            return str(value)
    return "Not available"


def display_table(df, columns):
    available = [c for c in columns if c in df.columns]
    if df.empty or not available:
        st.info("No records available.")
        return

    st.dataframe(
        df[available],
        hide_index=True,
        use_container_width=True
    )


def source(label, url):
    if str(url).startswith(("https://", "http://")):
        st.markdown(f"[{label}]({url})")


def normalize(value):
    return str(value).strip().lower()


try:
    data = database()
except Exception as e:
    print("Database error type:", type(e).__name__, flush=True)
    print("HTTP status:", getattr(getattr(e, "response", None), "status_code", None), flush=True)
    st.error("Unable to connect to the intelligence database.")
    st.stop()

firms = data["firms"]
companies = data["companies"]
signals = data["signals"]
runs = data["runs"]

research = data["loopster_research"]
validation = research_rows(
    research, "portfolio_validation", "loopster_validated_portfolio.csv"
)
market = research_rows(
    research, "market_architecture", "loopster_market_architect.csv"
)
opportunities = research_rows(
    research, "opportunity_qualification", "loopster_aztec_opportunities.csv"
)

if firms.empty:
    st.error("No PE firms found.")
    st.stop()

firm_names = sorted(firms["firm_name"].tolist())

requested_firm = normalize(st.query_params.get("firm", ""))
nexphase_index = next(
    (i for i, name in enumerate(firm_names) if "nexphase" in normalize(name)),
    0,
)
default_index = next(
    (i for i, name in enumerate(firm_names) if normalize(name) == requested_firm),
    nexphase_index,
)

with st.sidebar:
    st.title("LOOPSTER")
    st.caption("PORTFOLIO GROWTH ENGINE")

    st.divider()

    selected_firm = st.selectbox(
        "Select investment firm",
        firm_names,
        index=default_index
    )

    st.success("Supabase connected")

    if st.button("Refresh intelligence"):
        st.cache_data.clear()
        st.rerun()

    st.divider()
    st.subheader("Intelligence network")
    st.metric("PE firms", len(firms))
    st.metric("Portfolio companies", len(companies))
    st.metric("Growth signals", len(signals))
    st.metric("Pipeline runs", len(runs))

    st.caption("Research prototype | IGNITE Season 2")

firm = firms[firms["firm_name"] == selected_firm].iloc[0]
firm_id = firm["id"]

portfolio = companies[
    companies["pe_firm_id"] == firm_id
].copy()

firm_signals = (
    signals[signals["pe_firm_id"] == firm_id].copy()
    if not signals.empty else pd.DataFrame()
)

is_nexphase = "nexphase" in selected_firm.lower()

firm_validation = pd.DataFrame()

if not validation.empty and "pe_firm" in validation.columns:
    firm_validation = validation[
        validation["pe_firm"].map(normalize)
        == normalize(selected_firm)
    ].copy()

    if firm_validation.empty and is_nexphase:
        firm_validation = validation[
            validation["pe_firm"].astype(str).str.contains(
                "NexPhase", case=False, na=False
            )
        ].copy()

status = pd.Series("", index=opportunities.index)

for column in [
    "Qualification Status",
    "Qualification Status 2"
]:
    if column in opportunities.columns:
        candidate = opportunities[column].map(normalize)
        status = status.where(
            status.isin([
                "qualified",
                "manual review",
                "disqualified"
            ]),
            candidate
        )

qualified = opportunities[status == "qualified"]

completed = opportunities[
    status.isin([
        "qualified",
        "manual review",
        "disqualified"
    ])
]

tier_one = (
    portfolio["priority_tier"].eq("Tier 1").sum()
    if "priority_tier" in portfolio.columns else 0
)

st.caption("LOOPSTER / PORTFOLIO INTELLIGENCE")

st.title(selected_firm)

st.markdown("""
<div class="hero">
<div class="eyebrow">PORTFOLIO GROWTH ATLAS</div>
<h1>Turn portfolio intelligence into growth.</h1>
<p>Discover commercial opportunities, validate growth
signals and build repeatable GTM workflows across
portfolio companies.</p>
</div>
""", unsafe_allow_html=True)

st.caption(
    "Independent product demonstration. "
    "Not commissioned or endorsed by the selected firm."
)

a, b, c, d, e = st.columns(5)

a.metric("Mapped companies", len(portfolio))
b.metric("Growth signals", len(firm_signals))
c.metric("Tier 1 candidates", int(tier_one))
d.metric("Loopster researched", len(firm_validation))
e.metric(
    "Qualified market accounts",
    len(qualified) if is_nexphase else "Pending"
)

overview, intelligence, blueprint, discovery, calculator, engine, campaign = st.tabs([
    "Portfolio Overview",
    "Growth Intelligence",
    "GTM Blueprint",
    "Market Opportunities",
    "Revenue Simulator",
    "Engine & Operations",
    "Campaign Activation"
])

with overview:
    st.header("Portfolio opportunity landscape")

    left, right = st.columns([2, 1])

    with left:
        st.subheader("Investment profile")
        st.write(field(firm, "value_creation_evidence"))
        st.write("**Market segment:**", field(firm, "market_segment"))
        st.write("**Headquarters:**", field(firm, "headquarters"))

        source("Firm website", firm.get("website", ""))
        source("Portfolio source", firm.get("portfolio_page", ""))

    with right:
        if not portfolio.empty:
            chart_data = portfolio.copy()

            chart_data["priority_tier"] = (
                chart_data["priority_tier"]
                .fillna("Pending research")
                .replace("", "Pending research")
            )

            counts = (
                chart_data["priority_tier"]
                .value_counts()
                .rename_axis("Priority")
                .reset_index(name="Companies")
            )

            fig = px.pie(
                counts,
                names="Priority",
                values="Companies",
                hole=0.65,
                color="Priority",
                color_discrete_map={
                    "Tier 1": "#2dd4bf",
                    "Tier 2": "#60a5fa",
                    "Tier 3": "#f59e0b",
                    "Unconfirmed": "#64748b",
                    "Pending research": "#334155"
                }
            )

            fig.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                margin=dict(l=0, r=0, t=10, b=0),
                height=280
            )

            st.plotly_chart(fig, use_container_width=True)

    st.subheader("Mapped portfolio companies")

    if not portfolio.empty:
        portfolio = portfolio.sort_values(
            "buying_intent_score",
            ascending=False,
            na_position="last"
        )

        display = portfolio.rename(columns={
            "company_name": "Company",
            "industry": "Industry",
            "fit_score": "ICP Fit",
            "buying_intent_score": "Priority Score",
            "priority_tier": "Priority",
            "ownership_status": "Ownership Assessment"
        })

        display_table(display, [
            "Company",
            "Industry",
            "ICP Fit",
            "Priority Score",
            "Priority",
            "Ownership Assessment"
        ])

    st.caption(
        "Priority scores combine preliminary fit and "
        "public commercial signals. They are not "
        "confirmed buying intent."
    )

with intelligence:
    st.header("Commercial signals and validation")

    if not firm_validation.empty:
        st.subheader("Loopster intelligence assessments")

        for _, row in firm_validation.iterrows():
            with st.container(border=True):
                left, right = st.columns([3, 1])

                left.subheader(field(row, "company_name"))
                left.write(field(row, "growth_signal"))

                right.metric(
                    "Loopster fit",
                    field(
                        row,
                        "Loopster Fit Score",
                        "Loopster Fit Score 2"
                    )
                )

                st.write(
                    "**Ownership:**",
                    field(row, "Ownership Status")
                )

                st.write(
                    "**Signal validity:**",
                    field(row, "Signal Validity")
                )

                st.write(
                    "**Recommended use case:**",
                    field(row, "Recommended Gtm Use Case")
                )

                with st.expander("Research and evidence"):
                    st.write(field(row, "Fit Reason", "Reasoning"))

                    source(
                        "Ownership evidence",
                        row.get("Ownership Evidence Url", "")
                    )

                    source(
                        "Signal evidence",
                        row.get("Signal Evidence Url", "")
                    )
    else:
        st.info(
            "Loopster validation has not been completed "
            "for this investment firm."
        )

    st.subheader("Discovered growth signals")

    if not firm_signals.empty:
        company_lookup = portfolio.set_index(
            "id"
        )["company_name"].to_dict()

        firm_signals["Company"] = (
            firm_signals["portfolio_company_id"]
            .map(company_lookup)
        )

        firm_signals = firm_signals.sort_values(
            "signal_score",
            ascending=False
        )

        for _, signal in firm_signals.iterrows():
            with st.expander(
                f"{field(signal, 'Company')} | "
                f"{field(signal, 'signal_title')}"
            ):
                st.write(field(signal, "signal_description"))
                st.write(
                    "**Commercial relevance:**",
                    field(signal, "commercial_relevance")
                )
                st.write(
                    "**Date:**",
                    field(signal, "signal_date")
                )
                st.write(
                    "**Verification:**",
                    field(signal, "verification_status")
                )
                source(
                    "Original evidence",
                    signal.get("source_url", "")
                )
    else:
        st.info("No growth signals recorded yet.")

with blueprint:
    st.header("Company-specific GTM blueprint")

    if not is_nexphase or market.empty:
        st.info("Market architecture research is pending.")
    else:
        aztec = market[
            market["company_name"].astype(str).str.contains(
                "Aztec", case=False, na=False
            )
        ]

        if not aztec.empty:
            row = aztec.iloc[0]

            st.subheader("Aztec Software | Enrich")

            st.caption(
                "Market strategy developed by "
                "Loopster Portfolio Market Architect"
            )

            fields = [
                ("Product offering", "Product Offering"),
                ("Target market", "Primary Target Market"),
                ("Ideal company size", "Ideal Company Size"),
                ("Buyer roles", "Buyer Job Titles"),
                ("Customer pain points", "Customer Pain Points"),
                ("Buying signals to investigate", "Buying Signals"),
                ("Qualification criteria", "Qualification Criteria"),
                ("Existing customer examples", "Existing Customer Examples"),
                ("Recommended GTM strategy", "Recommended Gtm Strategy")
            ]

            for i in range(0, len(fields), 2):
                cols = st.columns(2)

                for j, (label, column) in enumerate(
                    fields[i:i+2]
                ):
                    with cols[j]:
                        with st.container(border=True):
                            st.markdown(f"**{label}**")
                            st.write(field(row, column))

            st.caption(
                "AI-generated strategy. Commercial "
                "assumptions require human review."
            )

with discovery:
    st.header("Target market opportunities")

    if not is_nexphase:
        st.info(
            "Target market discovery has not yet "
            "been completed for this firm."
        )
    else:
        st.subheader("Aztec Software | US Credit Unions")

        st.write(
            "Recommended segment: credit unions with "
            "$1B–$10B in assets and relevant financial "
            "wellness initiatives."
        )

        a, b, c, d = st.columns(4)

        a.metric("Discovered", len(opportunities))
        b.metric("Research completed", len(completed))
        c.metric("Qualified", len(qualified))
        d.metric(
            "Qualification rate",
            f"{len(qualified)/len(completed):.0%}"
            if len(completed) else "Pending"
        )

        display_table(qualified, [
            "Company Name",
            "Company Website",
            "Total Assets Usd",
            "Icp Fit Score",
            "Qualification Status",
            "Qualification Status 2"
        ])

        for _, row in qualified.iterrows():
            with st.container(border=True):
                left, right = st.columns([3, 1])

                left.subheader(field(row, "Company Name"))

                right.metric(
                    "ICP fit",
                    field(row, "Icp Fit Score")
                )

                st.write(
                    "**Reported assets:**",
                    field(row, "Total Assets Usd")
                )

                st.write(
                    "**Commercial opportunity:**",
                    field(row, "Commercial Opportunity")
                )

                with st.expander("Qualification intelligence"):
                    st.write(
                        "**Financial wellness initiatives:**",
                        field(row, "Financial Wellness Initiatives")
                    )

                    st.write(
                        "**Buyer roles:**",
                        field(row, "Recommended Buyer Roles")
                    )

                    st.write(
                        "**Existing customer assessment:**",
                        field(row, "Existing Aztec Customer Status")
                    )

                    st.write(
                        "**Asset reporting date:**",
                        field(
                            row,
                            "Asset Reporting Date",
                            "Asset Reporting Date 2"
                        )
                    )

                    st.write(field(row, "Reasoning"))

                    source(
                        "Asset evidence",
                        row.get("Asset Evidence Url", "")
                    )

                    source(
                        "Company website",
                        row.get("Company Website", "")
                    )

        with st.expander("View all discovered accounts"):
            all_accounts = opportunities.copy()
            all_accounts["Research Status"] = status.replace(
                "", "Pending"
            )

            display_table(all_accounts, [
                "Company Name",
                "Company Website",
                "Research Status",
                "Icp Fit Score"
            ])

        st.caption(
            "Preliminary AI qualification. Actual purchasing "
            "intent and customer relationships require verification."
        )

with calculator:
    st.header("Portfolio revenue scenario simulator")

    st.write(
        "Explore the potential economics of adopting "
        "a repeatable GTM workflow across the portfolio."
    )

    left, right = st.columns(2)

    with left:
        company_count = st.number_input(
            "Participating portfolio companies",
            min_value=1,
            max_value=100,
            value=max(1, min(len(portfolio), 3))
        )

        accounts = st.number_input(
            "Monthly researched accounts per company",
            min_value=10,
            value=500,
            step=50
        )

        fit_rate = st.slider(
            "Qualification rate (%)", 0, 100, 30
        )

        meeting_rate = st.slider(
            "Qualified account to meeting (%)", 0, 100, 5
        )

        close_rate = st.slider(
            "Meeting to customer (%)", 0, 100, 20
        )

    with right:
        acv = st.number_input(
            "Average contract value ($)",
            min_value=0,
            value=20000,
            step=1000
        )

        current_cost = st.number_input(
            "Current monthly tooling cost ($)",
            min_value=0,
            value=0,
            step=100
        )

        subscription = st.number_input(
            "Proposed monthly Loopster subscription cost ($)",
            min_value=0,
            value=0,
            step=100
        )

        variable_cost = st.number_input(
            "Assumed variable research cost per account ($)",
            min_value=0.0,
            value=0.02,
            step=0.01,
            format="%.2f"
        )

        other_cost = st.number_input(
            "Other monthly operating costs ($)",
            min_value=0,
            value=0,
            step=100
        )

    researched = company_count * accounts
    qualified_count = researched * fit_rate / 100
    meetings = qualified_count * meeting_rate / 100
    customers = meetings * close_rate / 100

    pipeline = meetings * acv
    contract_value = customers * acv

    total_cost = (
        subscription
        + researched * variable_cost
        + other_cost
    )

    a, b, c = st.columns(3)

    a.metric("Qualified accounts", f"{qualified_count:,.0f}")
    b.metric("Expected meetings", f"{meetings:,.1f}")
    c.metric("Expected customers", f"{customers:,.1f}")

    a, b, c = st.columns(3)

    a.metric("Illustrative pipeline", f"${pipeline:,.0f}")
    b.metric("Illustrative contract value", f"${contract_value:,.0f}")
    c.metric("Estimated monthly cost", f"${total_cost:,.2f}")

    funnel = pd.DataFrame({
        "Stage": [
            "Researched",
            "Qualified",
            "Meetings",
            "Customers"
        ],
        "Accounts": [
            researched,
            qualified_count,
            meetings,
            customers
        ]
    })

    fig = px.funnel(
        funnel,
        x="Accounts",
        y="Stage"
    )

    fig.update_traces(marker_color="#2dd4bf")

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=350
    )

    st.plotly_chart(fig, use_container_width=True)

    if current_cost > 0 and subscription > 0:
        st.metric(
            "Illustrative monthly cost difference",
            f"${current_cost-total_cost:,.2f}"
        )

    st.caption(
        "All figures are editable scenarios, not forecasts. "
        "The $0.02 default reflects a small validation test, "
        "not guaranteed end-to-end research pricing. "
        "Subscription costs and licensing require confirmation."
    )

with engine:
    st.header("Portfolio Growth Engine")

    stages = [
        (
            "01", "Portfolio Discovery",
            "Python + Exa + DeepSeek",
            "Discover PE firms and portfolio relationships.",
            "Operational"
        ),
        (
            "02", "Growth Signal Detection",
            "Python + Exa + DeepSeek",
            "Identify relevant public commercial events.",
            "Operational"
        ),
        (
            "03", "Intelligence Validation",
            "Loopster + Claude",
            "Research ownership and commercial signals.",
            "Tested"
        ),
        (
            "04", "Market Architecture",
            "Loopster + Claude",
            "Develop company-specific GTM blueprints.",
            "Tested"
        ),
        (
            "05", "Opportunity Qualification",
            "Loopster + Claude",
            "Discover and qualify target accounts.",
            "Tested"
        ),
        (
            "06", "Intelligence Database",
            "Supabase",
            "Persist relationships, signals and research.",
            "Operational"
        ),
        (
            "07", "Commercial Activation",
            "Salesforce",
            "Operationalize qualified intelligence.",
            "Pending"
        ),
        (
            "08", "Automation & Monitoring",
            "n8n + Slack + GitHub Actions",
            "Coordinate workflows and report health.",
            "Tested"
        )
    ]

    for number, title, tools, description, state in stages:
        with st.container(border=True):
            left, right = st.columns([4, 1])

            left.caption(f"STAGE {number}")
            left.subheader(title)
            left.write(description)
            left.caption(tools)

            if state == "Pending":
                right.warning(state)
            else:
                right.success(state)

    st.subheader("Live pipeline history")

    if not runs.empty:
        recent = runs.sort_values(
            "started_at", ascending=False
        ).head(20)

        display_table(recent, [
            "stage",
            "status",
            "records_processed",
            "failures",
            "started_at",
            "completed_at"
        ])

with campaign:
    st.header("Campaign Activation")
    st.caption("Internal only | Curated outreach examples | Not sent")
    if not is_nexphase:
        st.info("Campaign examples are currently available for NexPhase Capital only.")
    else:
        a, b, c = st.columns(3)
        a.metric("Target account", "NexPhase Capital")
        b.markdown("**Target persona**\n\nOperating Partner / Value Creation")
        c.markdown("**Objective**\n\nPortfolio leadership introductions")
        st.write("Lead magnet: Personalized Portfolio Growth Atlas")
        st.caption("Personalization: Aztec Enrich, credit union ICP research, ISI and Selerix. Recipient name and role require verification before sending.")
        messages = {
            "Commercial Intelligence": """Subject: Aztec's next growth opportunity

Hey Danny,

Knowing which credit unions fit the ICP for Aztec's Enrich platform is the easy part. Knowing which ones are expanding their financial wellness offerings, what's changing internally, and who owns those initiatives is where the competitive advantage lies.

Using Loopster, I mapped several credit unions that fit Aztec's buyer profile, with supporting evidence and relevant buyer roles.

The interesting part is that ISI, Selerix and other NexPhase portfolio companies could leverage the same intelligence capabilities, tailored to their respective markets and existing GTM strategies.

I've built an interactive breakdown specifically for NexPhase to illustrate what this could look like.

Mind if I share?""",
            "Portfolio Value Creation": """Subject: A growth opportunity across NexPhase's portfolio

Hey Danny,

Given how differently Aztec, ISI and Selerix operate, I imagine each has its own approach to identifying and pursuing new commercial opportunities.

I was curious whether Loopster could give these teams a competitive edge in their respective markets.

Starting with Aztec, I identified several credit unions that fit Enrich's buyer profile, backed by research and relevant buyer roles.

I've put together an interactive breakdown showing how each portfolio company could leverage the same intelligence capabilities, independently and within its own GTM strategy.

Thought it might be a useful resource for your conversations with portfolio leadership.

Worth sharing?"""
        }
        choice = st.radio("Campaign angle", list(messages), horizontal=True)
        st.text_area("Outreach preview", value=messages[choice], height=430, key="campaign_" + choice)
        st.caption("Research-backed campaign drafts, not dynamically generated or sent. Qualified accounts are not confirmed buying intent.")

st.divider()

st.caption(
    "LOOPSTER | PORTFOLIO GROWTH ENGINE "
    "• IGNITE Season 2 • Research prototype"
)
