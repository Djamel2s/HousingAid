#AL - Répartition des allocataires étudiants ou non selon le type de logement [Département]
#https://www.data.gouv.fr/datasets/al-repartition-des-allocataires-etudiants-ou-non-selon-le-type-de-logement-departement/
# app.py
import streamlit as st
import pandas as pd
from utils.io import load_data, fetch_geojson_if_missing, load_geojson_dict
from utils.prep import preprocess, make_tables, enrich_features
from utils.viz import pydeck_choropleth, small_multiples_aid_types, bar_by_category, stacked_by_type, per_household_comparison
from sections.intro import show_intro
from sections.overview import show_overview
from sections.deep_dives import show_deep_dives
from sections.conclusions import show_conclusions

st.set_page_config(page_title="Housing Aid - Dashboard", layout="wide", initial_sidebar_state="expanded")

@st.cache_data(show_spinner=False)
def get_data(path="data/raw.csv"):
    raw = load_data(path)
    df = preprocess(raw)
    tables = make_tables(df)
    return raw, df, tables

raw, df, tables = get_data()

with st.sidebar:
    st.image("assets/logo.png", width=100, caption="Housing Aid Dashboard", use_container_width=True)
    st.title("Filters & Scenario")
    # region select
    regions = sorted(df['Nom région'].dropna().unique().tolist()) if 'Nom région' in df.columns else []
    selected_regions = st.multiselect("Region(s)", options=regions, default=[])
    # student status filter
    student_opts = sorted(df['Statut étudiant'].dropna().unique().tolist()) if 'Statut étudiant' in df.columns else []
    selected_student_status = st.multiselect("Student status", options=student_opts, default=[])
    # housing type filter
    logement_opts = sorted(df['Type logement'].dropna().unique().tolist()) if 'Type logement' in df.columns else []
    selected_logement = st.multiselect("Housing type", options=logement_opts, default=[])
    # place of residence filter
    lieu_opts = sorted(df['Lieu résidence'].dropna().unique().tolist()) if 'Lieu résidence' in df.columns else []
    selected_lieu = st.multiselect("Place of residence", options=lieu_opts, default=[])
    # date range
    if 'Date référence' in df.columns:
        try:
            min_date = pd.to_datetime(df['Date référence'].astype(str).min() + "-01", errors='coerce')
            max_date = pd.to_datetime(df['Date référence'].astype(str).max() + "-01", errors='coerce')
        except Exception:
            min_date = None; max_date = None
    else:
        min_date = max_date = None
    date_range = st.date_input("Date range (start / end)", value=[min_date, max_date] if min_date is not None else [])
    # metric selection (include all types)
    metric_options = [
        "Montant total APL", "Nombre foyers APL",
        "Montant total ALS", "Nombre foyers ALS",
        "Montant total ALF", "Nombre foyers ALF",
        "Montant total NDURAL", "Nombre foyers NDURAL"
    ]
    metric = st.selectbox("Primary metric for map & KPI", metric_options, index=0)
    st.markdown("---")
    st.markdown("**What-if scenario** (applies to monetary metrics)")
    whatif_pct = st.slider("Simulate +% change on monetary metrics", 0, 50, 0, step=5)

show_intro(df)
# Apply filters to df
df_filtered = df.copy()
if selected_regions:
    df_filtered = df_filtered[df_filtered['Nom région'].isin(selected_regions)]
if selected_student_status:
    df_filtered = df_filtered[df_filtered['Statut étudiant'].isin(selected_student_status)]
if selected_logement:
    df_filtered = df_filtered[df_filtered['Type logement'].isin(selected_logement)]
if selected_lieu:
    df_filtered = df_filtered[df_filtered['Lieu résidence'].isin(selected_lieu)]
if date_range and len(date_range) == 2 and date_range[0] is not None and date_range[1] is not None:
    start, end = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
    if 'Date référence' in df_filtered.columns:
        df_filtered['__date'] = pd.to_datetime(df_filtered['Date référence'].astype(str) + "-01", errors='coerce')
        df_filtered = df_filtered[(df_filtered['__date'] >= start) & (df_filtered['__date'] <= end)]
        df_filtered = df_filtered.drop(columns=['__date'])

# Apply what-if scenario
metric_col = metric
if whatif_pct != 0 and metric.startswith("Montant total"):
    scen_col = metric + f" (scenario +{whatif_pct}%)"
    df_filtered[scen_col] = df_filtered[metric] * (1 + whatif_pct/100.0)
    metric_col = scen_col

# Dynamic storylines
headline_statements = enrich_features(df_filtered)

# KPI header
st.markdown("## Key Performance Indicators")
c1, c2, c3 = st.columns(3)
k_total_households = int(df_filtered['Nombre foyers APL'].sum()) if 'Nombre foyers APL' in df_filtered.columns else 0
k_total_amount_apl = int(df_filtered['Montant total APL'].sum()) if 'Montant total APL' in df_filtered.columns else 0
k_avg_per_household = (k_total_amount_apl / k_total_households) if k_total_households else 0
c1.metric("Total APL households (filtered)", f"{k_total_households:,}")
c2.metric("Total APL amount (filtered, €)", f"{k_total_amount_apl:,}")
c3.metric("Approx. amount per household", f"{k_avg_per_household:,.0f} €")

st.markdown("""
### 2) How Has Housing Aid Evolved Over Time?

This section explores the evolution of the main housing aid programs.  
We expect **APL** (Personalized Housing Aid) to dominate, as it targets a wider population,  
while **ALS** and **ALF** are more specific, often linked to family or social situations.

Each line below represents the total amount distributed per month for each aid type.  
A consistent or growing trend indicates stability in national housing support policies.
""")
# Quick auto-generated headline (data-driven)
if headline_statements.get("headline"):
    st.info(f"Headline — {headline_statements['headline']}")

# Overview visualizations
show_overview(df_filtered, tables, headline_statements)

st.markdown("""
### 3)  Where in France Are These Aids Most Concentrated?

Geography reveals inequality.  
Some departments receive much higher total amounts, often correlated with **urban density**, **higher rents**, or **student presence**.

On the map below, darker shades indicate higher total amounts of the selected aid type.
""")

# Deep dives
show_deep_dives(df_filtered, tables, headline_statements)

# Map: load geojson and render choropleth (geojson dict)
geojson_text = fetch_geojson_if_missing()
geojson_dict = load_geojson_dict(geojson_text)
pydeck_choropleth(df_filtered, geojson_dict, value_col=metric_col)

st.markdown("""
### 4) Who Benefits Most? (Students, Families, or Others)

Let’s now explore how **student status** and **housing type** influence the total aid received.  
These factors can reveal social priorities: for example, students in university cities may receive proportionally more support.
""")

# Small multiples by aid type
small_multiples_aid_types(df_filtered)

if 'Statut étudiant' in df_filtered.columns:
    st.subheader("APL by Student Status")

    # Bar chart: total APL by student status
    bar_by_category(
        df_filtered,
        cat_col='Statut étudiant',
        value_col='Montant total APL',
        title="Total APL Amount by Student Status"
    )

    # Per-household comparison
    per_household_comparison(
        df_filtered,
        group_col='Statut étudiant',
        monetary_col='Montant total APL',
        households_col='Nombre foyers APL'
    )
    if headline_statements.get('student_insight'):
        st.info("**Insight:** " + headline_statements['student_insight'])
else:
    st.warning("No 'Statut étudiant' data available in this dataset.")

st.subheader("APL by Housing Type")

if 'Type logement' in df_filtered.columns:
    # Stacked bar chart showing aid composition by housing type
    aid_cols = [
        c for c in [
            'Montant total APL',
            'Montant total ALS',
            'Montant total ALF',
            'Montant total NDURAL'
        ] if c in df_filtered.columns
    ]
    stacked_by_type(
        df_filtered,
        cat_col='Type logement',
        aid_cols=aid_cols,
        title="Composition of Housing Aid by Housing Type"
    )

    # Per-household APL comparison by housing type
    per_household_comparison(
        df_filtered,
        group_col='Type logement',
        monetary_col='Montant total APL',
        households_col='Nombre foyers APL'
    )

    if headline_statements.get('logement_insight'):
        st.info("**Insight:** " + headline_statements['logement_insight'])
else:
    st.warning("No 'Type logement' data available in this dataset.")

st.markdown("""
### 5) Urban vs. Rural Disparities

Finally, the “Place of residence” column helps highlight how urbanization influences the scale of aid.  
Urban centers tend to receive **larger total amounts**, while rural areas display **lower but steadier distributions**.
""")

if 'Lieu résidence' in df_filtered.columns:
    # Total APL by place of residence
    bar_by_category(
        df_filtered,
        cat_col='Lieu résidence',
        value_col='Montant total APL',
        top_n=15,
        title="Total APL by Place of Residence"
    )

    # Per-household comparison
    per_household_comparison(
        df_filtered,
        group_col='Lieu résidence',
        monetary_col='Montant total APL',
        households_col='Nombre foyers APL'
    )

    if headline_statements.get('lieu_insight'):
        st.info("**Insight:** " + headline_statements['lieu_insight'])
else:
    st.warning("No 'Lieu résidence' data available in this dataset.")

# Conclusions
show_conclusions(df_filtered, headline_statements)

# Footer / provenance
st.markdown("---")
st.caption("Created by Djamel Nafisse")
