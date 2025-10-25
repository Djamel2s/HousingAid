import streamlit as st
import pandas as pd
import pydeck as pdk
import altair as alt
import plotly.express as px
import uuid

def line_chart_plotly(timeseries_df):
    st.subheader("Time series — aggregated amounts")
    if timeseries_df is None or timeseries_df.empty:
        st.write("No timeseries data available.")
        return
    df = timeseries_df.copy()
    df_m = df.melt(id_vars=['Date_ref_dt'], value_vars=[c for c in df.columns if c.startswith('Montant total')], var_name='aid', value_name='amount')
    fig = px.line(df_m, x='Date_ref_dt', y='amount', color='aid', markers=True)
    fig.update_layout(legend_title_text='Aid type', xaxis_title='Date', yaxis_title='Amount (€)')
    st.plotly_chart(fig, use_container_width=True, key="plotly_timeseries")


def bar_chart_altair(df_by_region):
    st.subheader("Regional distribution (APLs by region)")
    if df_by_region is None or df_by_region.empty:
        st.write("No region-level aggregates.")
        return
    chart = alt.Chart(df_by_region).mark_bar().encode(
        x=alt.X('Nom région:N', sort='-y', title='Region'),
        y=alt.Y('Montant total APL:Q', title='Total APL (€)'),
        tooltip=['Nom région', 'Montant total APL', 'Nombre foyers APL']
    ).properties(width=800)
    st.altair_chart(chart, use_container_width=True)

def compute_color(value, min_v, max_v):
    if max_v <= min_v:
        norm = 0.0
    else:
        norm = (value - min_v) / (max_v - min_v)
        norm = max(0.0, min(1.0, norm))
    r = int(255 * norm)
    g = int(60 * (1 - norm))
    b = int(255 * (1 - norm))
    return [r, g, b, 200]

def pydeck_choropleth(df, geojson_dict, value_col="Montant total APL"):
    st.subheader("Choropleth map — Departments")
    if df.empty or 'Numéro département' not in df.columns:
        st.warning("Department code column missing - map cannot be rendered.")
        return

    agg = df.groupby('Numéro département', as_index=False)[value_col].sum()
    agg['dept_code'] = agg['Numéro département'].astype(str).str.zfill(2)
    val_map = {row['dept_code']: float(row[value_col]) for _, row in agg.iterrows()}

    vals = list(val_map.values()) if val_map else [0.0]
    min_v, max_v = (min(vals), max(vals)) if vals else (0.0, 0.0)
    if min_v == max_v:
        max_v = min_v + 1e-9

    for feature in geojson_dict.get('features', []):
        props = feature.setdefault('properties', {})
        code = None
        for key in ['code', 'code_dept', 'code_dep', 'insee', 'codeDepartement']:
            if key in props:
                code = str(props.get(key)).zfill(2)
                break
        if not code:
            code = str(props.get('code', '')).zfill(2) if 'code' in props else None
        value = val_map.get(code, 0.0)
        props['value'] = value
        props['fill_color'] = compute_color(value, min_v, max_v)

    layer = pdk.Layer(
        "GeoJsonLayer",
        data=geojson_dict,
        pickable=True,
        stroked=True,
        filled=True,
        extruded=False,
        get_fill_color="properties.fill_color",
        get_line_color=[255,255,255],
        line_width_min_pixels=1,
    )
    view_state = pdk.ViewState(latitude=46.6, longitude=2.5, zoom=5)
    r = pdk.Deck(layers=[layer], initial_view_state=view_state, tooltip={"text": "{nom}\nMontant: {value} €"})
    st.pydeck_chart(r)
    st.markdown(f"Legend: low = {min_v:,.0f} €, high = {max_v:,.0f} €")

def small_multiples_aid_types(df):
    st.subheader("Small multiples — distribution per aid type")
    cols = []
    if 'Montant total APL' in df.columns and 'Nombre foyers APL' in df.columns:
        df['APL_per_household'] = df.apply(
            lambda r: r['Montant total APL']/r['Nombre foyers APL'] if r['Nombre foyers APL'] > 0 else 0, axis=1)
        cols.append(('APL', 'APL_per_household'))

    if 'Montant total ALS' in df.columns and 'Nombre foyers ALS' in df.columns:
        df['ALS_per_household'] = df.apply(
            lambda r: r['Montant total ALS']/r['Nombre foyers ALS'] if r['Nombre foyers ALS'] > 0 else 0, axis=1)
        cols.append(('ALS', 'ALS_per_household'))

    if 'Montant total ALF' in df.columns and 'Nombre foyers ALF' in df.columns:
        df['ALF_per_household'] = df.apply(
            lambda r: r['Montant total ALF']/r['Nombre foyers ALF'] if r['Nombre foyers ALF'] > 0 else 0, axis=1)
        cols.append(('ALF', 'ALF_per_household'))

    if 'Montant total NDURAL' in df.columns and 'Nombre foyers NDURAL' in df.columns:
        df['NDURAL_per_household'] = df.apply(
            lambda r: r['Montant total NDURAL']/r['Nombre foyers NDURAL'] if r['Nombre foyers NDURAL'] > 0 else 0, axis=1)
        cols.append(('NDURAL', 'NDURAL_per_household'))

    if not cols:
        st.write("Not enough data to show small multiples.")
        return
    cat_dfs = []
    for label, col in cols:
        cat_dfs.append(pd.DataFrame({'aid': label, 'value': df[col]}))
    catdf = pd.concat(cat_dfs, ignore_index=True)
    fig = px.box(
        catdf,
        x='aid',
        y='value',
        points='outliers',
        labels={'value': 'Amount per household (€)', 'aid': 'Aid type'},
        title="Per-household distribution across aid types"
    )
    unique_key = f"plotly_smallmultiples_{uuid.uuid4().hex}"
    st.plotly_chart(fig, use_container_width=True, key=unique_key)

    st.write(""" 3. Comparing Aid Types

    While all four programs serve similar purposes, they differ in target population and financial scope.
    A boxplot comparison shows:
        APL: Highest average amount per household.
        ALS: Focused on students and specific cases.
        ALF: Smaller group with family-related eligibility.
    
    The APL remains the most universal and impactful form of aid, while ALS and ALF are niche but essential programs.
    """)

def bar_by_category(df, cat_col, value_col="Montant total APL", top_n=20, title=None):
    st.subheader(title or f"{value_col} by {cat_col}")
    if cat_col not in df.columns:
        st.write(f"No column {cat_col}")
        return
    agg = df.groupby(cat_col, as_index=False)[value_col].sum().sort_values(value_col, ascending=False).head(top_n)
    if agg.empty:
        st.write("No data")
        return
    chart = alt.Chart(agg).mark_bar().encode(
        x=alt.X(f"{value_col}:Q", title=value_col),
        y=alt.Y(f"{cat_col}:N", sort='-x', title=cat_col),
        tooltip=[cat_col, value_col]
    ).properties(height=40*min(top_n, len(agg)))
    st.altair_chart(chart, use_container_width=True, key=f"bar_{cat_col}_{uuid.uuid4().hex}")

def stacked_by_type(df, cat_col, aid_cols, title=None):
    st.subheader(title or f"Aid composition by {cat_col}")
    if cat_col not in df.columns:
        st.write(f"No column {cat_col}")
        return
    agg = df.groupby(cat_col, as_index=False)[aid_cols].sum().fillna(0)
    if agg.empty:
        st.write("No data")
        return
    long = agg.melt(id_vars=cat_col, value_vars=aid_cols, var_name='aid', value_name='amount')
    fig = px.bar(long, x=cat_col, y='amount', color='aid', title=title or f"Aid composition by {cat_col}", labels={'amount':'Amount (€)'})
    st.plotly_chart(fig, use_container_width=True, key=f"stack_{cat_col}_{uuid.uuid4().hex}")

def per_household_comparison(df, group_col, monetary_col, households_col):
    st.subheader(f"Per-household ({monetary_col}) by {group_col}")
    if group_col not in df.columns or monetary_col not in df.columns or households_col not in df.columns:
        st.write("Required columns not present")
        return
    agg = df.groupby(group_col, as_index=False).agg({
        monetary_col: 'sum',
        households_col: 'sum'
    })
    agg['amount_per_household'] = agg.apply(lambda r: r[monetary_col] / r[households_col] if r[households_col] > 0 else 0, axis=1)
    agg_sorted = agg.sort_values('amount_per_household', ascending=False)
    st.table(agg_sorted[[group_col, 'amount_per_household']].head(10).round(2))
    chart = alt.Chart(agg_sorted.head(20)).mark_bar().encode(
        x=alt.X('amount_per_household:Q', title='Amount per household (€)'),
        y=alt.Y(f"{group_col}:N", sort='-x', title=group_col),
        tooltip=[group_col, alt.Tooltip('amount_per_household:Q', format=',.2f')]
    )
    st.altair_chart(chart, use_container_width=True, key=f"ph_{group_col}_{uuid.uuid4().hex}")