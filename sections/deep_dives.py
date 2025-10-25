import streamlit as st

def show_deep_dives(df, tables, headlines):
    st.header("Deep Dives — Detailed Evidence")
    st.markdown("""This section provides **analytical evidence** and **technical checks**. """)
    if 'by_dep' in tables and not tables['by_dep'].empty:
        st.subheader("Top Departments by APL Amount")
        st.table(
            tables['by_dep']
            .head(10)
            .rename(columns={
                'Numéro département': 'Dept Code',
                'Nom département': 'Dept Name',
                'Montant total APL': 'APL Amount (€)',
                'Nombre foyers APL': 'APL Households'
            })
        )

        if headlines.get('top_depts'):
            st.markdown("**Highlights:**")
            for t in headlines['top_depts']:
                st.write("- " + t)
    else:
        st.info("Department-level data unavailable for this selection.")
    
    st.write("""2. Territorial Distribution

    From the choropleth map, we observe major regional disparities.
    Departments such as Nord, Seine-Saint-Denis, Rhône, Bouches-du-Rhône, and Paris lead in total APL amounts over €2 billion each.

    These concentrations correspond to:
        -High urban density
        -Higher rent levels
        -Student populations and lower-income households

    Housing aid mirrors urban cost-of-living pressures, not only population size.
    """)

    st.subheader("Data quality checks")
    miss = df.isna().sum()
    missing_table = miss[miss>0].to_frame("missing_count")
    if missing_table.empty:
        st.write("No major missingness detected.")
    else:
        st.table(missing_table)
    dups = df.duplicated().sum()
    st.write(f"Duplicate rows: {int(dups)}")

    st.write("""
    They are some missing values: 6,718 in the “Lieu résidence” entries.
    We can notice that the dataset lacks normalization by population. 
    All data that we have are aggregated; no individual-level information is displayed.
    (per-capita or per-household income data to better contextualize aid intensity)
    """)
