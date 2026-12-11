import os
import hmac
from pathlib import Path
import pandas as pd
import streamlit as st
from data_tools import validate, REQUIRED
ROOT=Path(__file__).resolve().parent
KAGGLE="https://www.kaggle.com/datasets/vincentgupo/dengue-cases-in-the-philippines"
LOCAL="https://mindanaodailynews.com/agusan-del-sur-logs-2018-dengue-cases-14-deaths/"
OFFICIAL="https://agusandelsur.gov.ph/2026/10/02/agusan-del-sur-declares-province-wide-dengue-outbreak/"
st.set_page_config(page_title="DengueWatch",page_icon="🛡️",layout="wide")
st.markdown("""<style>
.block-container{padding-top:2rem;max-width:1250px}
[data-testid="stMetric"]{background:#f0f8f7;border:1px solid #d9e8e6;padding:16px;border-radius:12px}
[data-testid="stMetricValue"]{color:#12665d}
</style>""",unsafe_allow_html=True)
@st.cache_data
def load():
    return validate(pd.read_csv(ROOT/"data/ph_dengue_cases2016-2020.csv")),pd.read_csv(ROOT/"data/agusan_del_sur_2026.csv").sort_values("Reported_cases",ascending=False)
base,local=load()
if "historical" not in st.session_state: st.session_state.historical=base
if "admin" not in st.session_state: st.session_state.admin=False
if "source" not in st.session_state: st.session_state.source="Original Kaggle CSV"
d=st.session_state.historical
st.sidebar.title("🛡️ DengueWatch")
st.sidebar.caption("Community health information system")
page=st.sidebar.radio("Navigation",["Bunawan Overview","Historical Trends","Data Management","Reports","About"])
st.sidebar.divider()
st.sidebar.caption("Academic prototype | Published aggregate data only")
def section(title,sub):
    st.title(title);st.caption(sub)
def csv_button(df,name):
    st.download_button("Download CSV",df.to_csv(index=False).encode(),file_name=name,mime="text/csv")
def filters(prefix):
    years=sorted(d.Year.unique())
    regions=sorted(d.Region.unique())
    choices=st.sidebar.multiselect("Region",regions,default=["Region XIII"] if "Region XIII" in regions else regions,key=prefix+"r")
    ys=st.sidebar.multiselect("Year",years,default=years,key=prefix+"y")
    return d[d.Region.isin(choices)&d.Year.isin(ys)]
if page=="Bunawan Overview":
    section("Bunawan dengue case monitoring","Agusan del Sur | Cumulative reported cases, January 1–October 1, 2026")
    b=int(local.loc[local.Municipality.eq("Bunawan"),"Reported_cases"].iloc[0])
    a=int(local.Reported_cases.sum())
    cols=st.columns(4)
    for c,(label,v) in zip(cols,[("Bunawan cases",f"{b:,}"),("Province cases",f"{a:,}"),("Bunawan share",f"{b/a:.1%}"),("Municipalities / city",len(local))]): c.metric(label,v)
    st.subheader("Community comparison")
    st.bar_chart(local.set_index("Municipality")["Reported_cases"])
    st.dataframe(local[["Municipality","Reported_cases","As_of"]],hide_index=True,use_container_width=True)
    st.caption(f"Source: [PHO situationer via Mindanao Daily News]({LOCAL}). [Province outbreak announcement]({OFFICIAL}).")
    st.info("This is one dated report, not real-time surveillance. Historical Kaggle records are available separately under Historical Trends.")
elif page=="Historical Trends":
    section("Historical regional dengue trends","Kaggle regional monthly data | 2016–2020 (original source)")
    f=filters("trend")
    st.caption("Active source: "+st.session_state.source)
    if f.empty: st.warning("Select one or more regions and years.");st.stop()
    a,b,c=st.columns(3)
    a.metric("Reported cases",f"{int(f.Dengue_Cases.sum()):,}")
    b.metric("Region-month records",len(f))
    c.metric("Flagged mortality values",int(f.Quality_flag.sum()))
    st.line_chart(f.groupby("Date").Dengue_Cases.sum(),x_label="Month",y_label="Reported cases")
    left,right=st.columns(2)
    with left:
        st.subheader("Annual totals")
        st.bar_chart(f.groupby("Year").Dengue_Cases.sum(),y_label="Cases")
    with right:
        st.subheader("Cases by region")
        st.bar_chart(f.groupby("Region").Dengue_Cases.sum())
    st.warning("Mortality rates are withheld because the original dataset contains inconsistent death counts. Case totals are as reported, not independently verified.")
    with st.expander("Inspect source records and mortality flags"):
        st.dataframe(f[REQUIRED+["Quality_flag"]],hide_index=True,use_container_width=True)
    csv_button(f[REQUIRED+["Quality_flag"]],"historical_filtered.csv")
elif page=="Data Management":
    section("Dataset management","Validate a replacement historical CSV without overwriting the bundled data")
    st.caption("Active source: "+st.session_state.source)
    st.metric("Original historical records",len(base))
    st.dataframe(d[REQUIRED+["Quality_flag"]],hide_index=True,use_container_width=True)
    password=os.environ.get("DENGUEWATCH_ADMIN_PASSWORD","")
    if not password:
        st.info("Read-only prototype. Set DENGUEWATCH_ADMIN_PASSWORD in the hosting environment to enable authorized import.")
    elif not st.session_state.admin:
        with st.form("login"):
            p=st.text_input("Administrator password",type="password")
            if st.form_submit_button("Sign in"):
                if hmac.compare_digest(p.encode(),password.encode()): st.session_state.admin=True;st.rerun()
                else: st.error("Incorrect password.")
    else:
        if st.button("Sign out"): st.session_state.admin=False;st.rerun()
        up=st.file_uploader("Upload historical CSV",type="csv")
        if up is not None:
            try:
                new=validate(pd.read_csv(up))
                st.success(f"Validated {len(new):,} records; {int(new.Quality_flag.sum())} mortality flags.")
                if st.button("Apply for this session"):
                    st.session_state.historical=new;st.session_state.source=f"Session upload: {up.name}";st.rerun()
            except (ValueError, TypeError, pd.errors.ParserError) as ex: st.error(str(ex))
        if st.button("Restore original dataset"):
            st.session_state.historical=base;st.session_state.source="Original Kaggle CSV";st.rerun()
        st.caption("Uploads are session-only. The source CSV remains unchanged.")
elif page=="Reports":
    section("Reports and export","Download clearly separated historical and local records")
    selection=st.radio("Report type",["Bunawan / Agusan del Sur snapshot","Historical regional records","Mortality data quality flags"])
    if selection.startswith("Bunawan"):
        st.caption("Coverage: January 1–October 1, 2026")
        result=local
    else:
        f=filters("report")
        result=f[f.Quality_flag] if selection=="Mortality data quality flags" else f
        result=result[REQUIRED+["Quality_flag"]]
    st.dataframe(result,hide_index=True,use_container_width=True)
    csv_button(result,"denguewatch_report.csv")
else:
    section("About DengueWatch","IS 108 – System Analysis and Design | Agusan del Sur State University")
    st.markdown(f"""**Proposed client:** Bunawan Municipal Health Office

**Historical dataset:** [Philippines Dengue Cases 2016–2020]({KAGGLE}), Jhon Vincent Gupo (2022), CC0. Original CSV with 1,020 region-month records from 17 regions.

**Local snapshot:** [PHO situationer, reported by Mindanao Daily News]({LOCAL}), October 1, 2026.

**Official context:** [Agusan del Sur province-wide dengue outbreak]({OFFICIAL}).

The data sources cover different periods and geographic levels and are never merged as if they were the same. Barangay or individual patient records are not available. This prototype is not a diagnostic tool, forecast, or official surveillance system.""")
    st.warning("18 original rows have deaths greater than cases. Mortality totals and rates are not interpreted.")
