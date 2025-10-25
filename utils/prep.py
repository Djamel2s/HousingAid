import pandas as pd
import numpy as np

def _to_numeric_safe(series):
    return pd.to_numeric(series.astype(str).str.replace(r"[^\d\-,\.]", "", regex=True).str.replace(",", "."), errors='coerce').fillna(0)

def preprocess(df):
    df = df.copy()
    df.columns = [c.strip() for c in df.columns]
    numeric_candidates = [
        'Nombre foyers NDURAL','Montant total NDURAL',
        'Nombre foyers ALF','Montant total ALF',
        'Nombre foyers ALS','Montant total ALS',
        'Nombre foyers APL','Montant total APL'
    ]
    for c in numeric_candidates:
        if c in df.columns:
            df[c] = _to_numeric_safe(df[c])
    if 'Nom région' in df.columns:
        df['Nom région'] = df['Nom région'].astype(str).str.strip()
    if 'Nom département' in df.columns:
        df['Nom département'] = df['Nom département'].astype(str).str.strip()
    if 'Numéro département' in df.columns:
        df['Numéro département'] = df['Numéro département'].astype(str).str.strip().str.replace(".0", "", regex=False)
    if 'Date référence' in df.columns:
        df['Date référence'] = df['Date référence'].astype(str).str.strip()
        df['Date_ref_dt'] = pd.to_datetime(df['Date référence'].astype(str) + "-01", errors='coerce')
    return df

def make_tables(df):
    tables = {}
    if 'Date_ref_dt' in df.columns:
        cols = [
            'Montant total APL',
            'Montant total ALS',
            'Montant total ALF',
            'Montant total NDURAL'
        ]
        cols = [c for c in cols if c in df.columns]
        times = (
            df.groupby('Date_ref_dt', as_index=False)[cols]
            .sum(min_count=1)
            .sort_values('Date_ref_dt')
        )
        tables['timeseries'] = times
    else:
        tables['timeseries'] = pd.DataFrame()
    
    if 'Nom région' in df.columns:
        agg_reg = df.groupby('Nom région', as_index=False).agg({
            'Montant total APL':'sum','Nombre foyers APL':'sum',
            'Montant total ALS':'sum','Nombre foyers ALS':'sum'
        })
        tables['by_region'] = agg_reg.sort_values('Montant total APL', ascending=False)
    else:
        tables['by_region'] = pd.DataFrame()

    if 'Numéro département' in df.columns and 'Nom département' in df.columns:
        by_dep = df.groupby(['Numéro département','Nom département'], as_index=False).agg({
            'Montant total APL':'sum','Nombre foyers APL':'sum'
        }).sort_values('Montant total APL', ascending=False)
        tables['by_dep'] = by_dep
    else:
        tables['by_dep'] = pd.DataFrame()
    return tables

def enrich_features(df):
    out = {"headline": None, "trend_apl": None, "comparative": None, "top_depts": [], "student_insight": None, "logement_insight": None, "lieu_insight": None}
    aids = ['NDURAL','ALF','ALS','APL']
    totals = {}
    for a in aids:
        mont = f"Montant total {a}"
        nb = f"Nombre foyers {a}"
        if mont in df.columns and nb in df.columns:
            totals[a] = {"amount": float(df[mont].sum()), "households": int(df[nb].sum())}
    if totals:
        sorted_by_amount = sorted(totals.items(), key=lambda kv: kv[1]['amount'], reverse=True)
        top = sorted_by_amount[0]
        out['headline'] = f"In the current selection, {top[0]} is the largest by volume: €{top[1]['amount']:,.0f} across {top[1]['households']:,} households."
        if 'APL' in totals:
            other_sum = sum(v['amount'] for k,v in totals.items() if k!='APL')
            out['comparative'] = f"APL total €{totals['APL']['amount']:,.0f} vs other aids combined €{other_sum:,.0f}."

    # trend for APL
    if 'Date_ref_dt' in df.columns and 'Montant total APL' in df.columns:
        ts = df.groupby('Date_ref_dt', as_index=False)['Montant total APL'].sum().sort_values('Date_ref_dt')
        if len(ts) >= 2:
            y = ts['Montant total APL'].values
            coeffs = np.polyfit(np.arange(len(y)), y, 1)
            slope = coeffs[0]
            last = y[-1]
            out['trend_apl'] = f"APL trend: last value €{last:,.0f}; linear trend slope {slope:.2f} (units per time-step)."

    # top departments
    if 'Numéro département' in df.columns and 'Montant total APL' in df.columns:
        top = df.groupby(['Numéro département','Nom département'], as_index=False)['Montant total APL'].sum().sort_values('Montant total APL', ascending=False).head(5)
        out['top_depts'] = [f"{row['Numéro département']} {row['Nom département']}: €{row['Montant total APL']:,.0f}" for _, row in top.iterrows()]

    # Student status insight
    if 'Statut étudiant' in df.columns and 'Montant total APL' in df.columns and 'Nombre foyers APL' in df.columns:
        agg = df.groupby('Statut étudiant', as_index=False).agg({'Montant total APL':'sum','Nombre foyers APL':'sum'})
        agg['avg_per_household'] = agg.apply(lambda r: r['Montant total APL']/r['Nombre foyers APL'] if r['Nombre foyers APL']>0 else 0, axis=1)
        # find top status by amount
        top_status = agg.sort_values('Montant total APL', ascending=False).iloc[0]
        out['student_insight'] = f"By student status, '{top_status['Statut étudiant']}' receives the largest APL volume: €{top_status['Montant total APL']:,.0f} (avg €{top_status['avg_per_household']:,.0f} per household)."

    # Housing type insight
    if 'Type logement' in df.columns and 'Montant total APL' in df.columns and 'Nombre foyers APL' in df.columns:
        agg = df.groupby('Type logement', as_index=False).agg({'Montant total APL':'sum','Nombre foyers APL':'sum'})
        agg['avg_per_household'] = agg.apply(lambda r: r['Montant total APL']/r['Nombre foyers APL'] if r['Nombre foyers APL']>0 else 0, axis=1)
        top_log = agg.sort_values('Montant total APL', ascending=False).iloc[0]
        out['logement_insight'] = f"Housing type '{top_log['Type logement']}' concentrates the most APL: €{top_log['Montant total APL']:,.0f} (avg €{top_log['avg_per_household']:,.0f} per household)."

    # Lieu residence insight
    if 'Lieu résidence' in df.columns and 'Montant total APL' in df.columns and 'Nombre foyers APL' in df.columns:
        agg = df.groupby('Lieu résidence', as_index=False).agg({'Montant total APL':'sum','Nombre foyers APL':'sum'})
        top_lieu = agg.sort_values('Montant total APL', ascending=False).iloc[0]
        out['lieu_insight'] = f"Place of residence '{top_lieu['Lieu résidence']}' has the highest APL total: €{top_lieu['Montant total APL']:,.0f}."

    return out

