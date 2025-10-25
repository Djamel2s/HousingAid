import streamlit as st
#AL - Répartition des allocataires étudiants ou non selon le type de logement [Département]
def show_intro(df):
    st.title("Housing Aid in France")
    st.markdown(""" ### 1) Hook & Context
                
    Housing aid programs are a cornerstone of France social policy.  
    They provide crucial financial support to millions of households to make housing more affordable.  
    This dataset combines information by **region**, **department**, **housing type**, and **student status** —  
    covering the main programs: **NDURAL**, **ALF**, **ALS**, and **APL**.

    Through this dashboard, we aim to answer:
        - *How much housing aid is distributed across France?*  
        - *Which regions and housing types benefit the most?*  
        - *Does student status significantly influence the amount received?*  
        - *How have these aids evolved over time?*

    Let's explore this story step by step.
    """)
    st.markdown("**Source**: [data.gouv.fr - Répartition des allocataires étudiants ou non selon le type de logement [Département]](https://www.data.gouv.fr/datasets/al-repartition-des-allocataires-etudiants-ou-non-selon-le-type-de-logement-departement/)")
    if st.checkbox("Show dataset"):
        st.write(df)
    st.markdown("---")
    st.markdown("### 📊 Key Highlights")
    col1, col2, col3 = st.columns(3)
    col1.metric("Total APL Amount (€)", f"{df['Montant total APL'].sum():,.0f}")
    col2.metric("Total ALS Amount (€)", f"{df['Montant total ALS'].sum():,.0f}")
    col3.metric("Total ALF Amount (€)", f"{df['Montant total ALF'].sum():,.0f}")

    st.info("APL represents the **major share of total aid** across France.")
    st.markdown("---")
