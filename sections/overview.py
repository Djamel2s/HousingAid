import streamlit as st
from utils.viz import line_chart_plotly, bar_chart_altair

def show_overview(df, tables, headlines):
    st.header("Overview — Evidence")
    st.markdown("One-sentence headline and high-level visuals to orient the audience.")
    if headlines.get('headline'):
        st.info(headlines['headline'])
    if 'timeseries' in tables and not tables['timeseries'].empty:
        line_chart_plotly(tables['timeseries'])
        if headlines.get('trend_apl'):
            st.write("Trend insight: " + headlines['trend_apl'])
    else:
        st.write("No time series available for the selected filters.")
    
    if headlines.get('student_insight'):
        st.write("Student insight — " + headlines['student_insight'])
    if headlines.get('logement_insight'):
        st.write("Housing type insight — " + headlines['logement_insight'])
    if headlines.get('lieu_insight'):
        st.write("Place of residence insight — " + headlines['lieu_insight'])

    st.write("""1. Evolution Over Time
             
    Over the years, APL (Aide Personnalisée au Logement) consistently remains the dominant housing aid, with total disbursements exceeding €63.2 billion and 288 million households supported.
    Its trend is relatively stable, showing how deeply integrated it is in the French social safety net.

    In comparison, NDURAL shows the largest overall volume (€140 billion) across all programs, highlighting its broad coverage among French households.

    Insight: While total aid fluctuates slightly year to year, the stability of APL indicates the structural importance of housing support programs. 
    """)
    if 'by_region' in tables and not tables['by_region'].empty:
        bar_chart_altair(tables['by_region'])
    else:
        st.write("No region aggregates available.")
