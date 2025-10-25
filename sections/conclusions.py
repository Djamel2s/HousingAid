import streamlit as st

def show_conclusions(df, headlines):
    st.header("Conclusions & Recommendations")
    st.markdown("""
    ### 5) Conclusion

    - **APL** remains the most dominant program, serving the largest number of households.  
    - **Regional and urban disparities** highlight where housing costs and demand are highest.
    - **Students** and **specific housing types** receive higher average aid per household.
    - Overall, housing aid programs have remained **stable over time**, showing France’s long-term commitment to affordable housing.

    As we can see though this analysis, Housing aid is not just an economic policy, it’s a mirror of how France supports its most vulnerable citizens, month after month.
    """)
    if headlines.get('conclusion'):
        st.info(f"Conclusion — {headlines['conclusion']}")
