import os
import hmac
from pathlib import Path
import pandas as pd
import streamlit as st
import altair as alt
import html
import base64
import zlib
import io

# Integrated validation; the application can run with app.py alone.
"""Validation for historical records. Raw values are retained, not guessed."""
import pandas as pd
import calendar
MONTHS = list(calendar.month_name)[1:]
REQUIRED = ["Month","Year","Region","Dengue_Cases","Dengue_Deaths"]
KEY = ["Region","Year","Month"]
def validate(data):
    missing = set(REQUIRED)-set(data.columns)
    if missing:
        raise ValueError("Missing columns: " + ", ".join(sorted(missing)))
    d=data[REQUIRED].copy()
    for c in ["Month","Region"]:
        if d[c].isna().any(): raise ValueError(f"{c} contains missing values.")
        d[c]=d[c].astype(str).str.strip()
    if not d.Month.isin(MONTHS).all() or (d.Region=="").any(): raise ValueError("Invalid month or region.")
    for c in ["Year","Dengue_Cases","Dengue_Deaths"]:
        n=pd.to_numeric(d[c], errors="coerce")
        if n.isna().any() or (n<0).any() or (n%1!=0).any():
            raise ValueError(f"{c} must contain nonnegative integers.")
        d[c]=n.astype(int)
    if not d.Year.between(1900,2100).all(): raise ValueError("Invalid year.")
    if d.duplicated(KEY).any(): raise ValueError("Duplicate region/year/month keys.")
    if d.empty: raise ValueError("No records found.")
    d["Date"]=pd.to_datetime(dict(year=d.Year,month=d.Month.map({x:i+1 for i,x in enumerate(MONTHS)}),day=1))
    d["Quality_flag"]=d.Dengue_Deaths>d.Dengue_Cases
    return d.sort_values(["Date","Region"]).reset_index(drop=True)

ROOT=Path(__file__).resolve().parent
KAGGLE="https://www.kaggle.com/datasets/vincentgupo/dengue-cases-in-the-philippines"
LOCAL="https://mindanaodailynews.com/agusan-del-sur-logs-2018-dengue-cases-14-deaths/"
OFFICIAL="https://agusandelsur.gov.ph/2026/10/02/agusan-del-sur-declares-province-wide-dengue-outbreak/"
st.set_page_config(page_title="DengueWatch",page_icon="🛡️",layout="wide")
st.markdown("""<style>
:root{--ink:#163747;--teal:#087F75;--navy:#102F42;--muted:#647D89;--line:#DCE9E9;--soft:#F3F8F8;}
.stApp{background:#F4F8FA;color:var(--ink)}
[data-testid="stMain"]{background:#F4F8FA}
[data-testid="stHeader"]{background:rgba(244,248,250,.94)}
.block-container{padding:1.65rem 2.6rem 3rem;max-width:1480px}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#143B50 0%,#102F42 55%,#0D2636 100%);border-right:0;color:#fff}
[data-testid="stSidebar"] [data-testid="stSidebarContent"]{padding-top:1.8rem}
[data-testid="stSidebar"] label, [data-testid="stSidebar"] p, [data-testid="stSidebar"] span,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"]{color:#E6F4F4!important}
[data-testid="stSidebar"] [data-testid="stRadio"] label{padding:.70rem .80rem;border-radius:10px;margin:2px 0;background:transparent;transition:background .15s ease}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover{background:#214B5C}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked){background:#147B77;border-left:3px solid #74E2C9}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p {font-weight:700}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"]{gap:3px}
[data-testid="stSidebar"] [data-baseweb="select"] span, [data-testid="stSidebar"] [data-baseweb="select"] input {color:#163747!important}
.dw-brand{display:flex;gap:12px;align-items:center;padding:0 0 23px}
.dw-logo{background:#19A89A;border-radius:15px;box-shadow:0 4px 16px #062E3655;display:flex;align-items:center;justify-content:center;width:52px;height:52px;flex-shrink:0}
.dw-brand-name{font-size:23px;font-weight:800;color:#fff;line-height:1.08;letter-spacing:-.7px}
.dw-brand-sub{font-size:11px;color:#A9D4D4;letter-spacing:1.3px;text-transform:uppercase;margin-top:6px}
.dw-sidebar-note{border:1px solid #396273;padding:14px;border-radius:11px;margin-top:8px;font-size:12px;line-height:1.55;color:#C0D8DB}
.dw-sidebar-note b{color:#72DED0}
.dw-hero{position:relative;overflow:hidden;background:linear-gradient(112deg,#102F42 0%,#15566A 60%,#087F75 100%);color:#fff;
 border-radius:20px;padding:28px 32px;margin:4px 0 18px;box-shadow:0 7px 24px #153C4C17;min-height:152px}
.dw-hero::after{content:"";position:absolute;right:-90px;top:-116px;width:340px;height:340px;border:1px solid #FFFFFF36;border-radius:50%;box-shadow:0 0 0 38px #FFFFFF0C,0 0 0 76px #FFFFFF08;pointer-events:none}
.dw-kicker{font-size:11px;text-transform:uppercase;letter-spacing:2px;font-weight:700;color:#9AF0DC;margin-bottom:9px}
.dw-hero h1{font-size:clamp(26px,3vw,38px);line-height:1.12;color:white!important;margin:0!important;padding:0!important;letter-spacing:-1px;font-weight:800;position:relative;z-index:1}
.dw-hero p{color:#D3EBEC!important;margin:11px 0 0;font-size:14px;max-width:950px;position:relative;z-index:1}
.dw-pill{display:inline-block;margin-top:17px;border:1px solid #FFFFFF3C;background:#FFFFFF15;color:#E1FFFA;padding:5px 11px;border-radius:20px;font-size:11px;font-weight:700}
[data-testid="stMetric"]{background:#fff;border:1px solid #DAE7E8;border-top:4px solid #0C8A7F;padding:18px 20px 20px;border-radius:15px;box-shadow:0 3px 12px #183D4810;min-height:114px}
[data-testid="stMetricLabel"]{font-size:13px!important;color:#4B6975!important}
[data-testid="stMetricValue"]{color:#123E4F!important;font-weight:800;font-size:clamp(27px,3vw,39px)!important;letter-spacing:-1.2px}
[data-testid="stMetricLabel"] p{font-weight:650;color:#4B6975!important}
[data-testid="stVerticalBlockBorderWrapper"]{background:#fff;border-color:#DCE9E9!important;border-radius:16px!important;box-shadow:0 3px 12px #183D480B}
[data-testid="stMarkdownContainer"] h2,[data-testid="stMarkdownContainer"] h3{color:#163747;font-size:21px;letter-spacing:-.4px}
[data-testid="stCaptionContainer"] p{color:#5A747F}
[data-testid="stDataFrame"]{border-radius:12px;border:1px solid #DCE9E9;overflow:hidden}
[data-testid="stDownloadButton"] button,[data-testid="stButton"] button,[data-testid="stFormSubmitButton"] button{border-radius:10px;border:1px solid #087F75;font-weight:650;color:#087F75;background:#fff}
[data-testid="stDownloadButton"] button:hover,[data-testid="stButton"] button:hover,[data-testid="stFormSubmitButton"] button:hover{background:#087F75;color:#fff;border-color:#087F75}
[data-testid="stAlert"]{border-radius:12px}
.dw-panel-kicker{font-size:10px;font-weight:800;color:#0A8277;text-transform:uppercase;letter-spacing:1.5px;margin-bottom:4px}
.dw-mini{background:#EFF8F7;border-radius:13px;border:1px solid #D5E9E6;padding:14px 16px;margin:9px 0}
.dw-mini b{font-size:23px;color:#087F75}
.dw-mini small{color:#55717B;display:block;font-size:12px}
.dw-action-no{display:inline-block;background:#DFF3F0;color:#087F75;padding:5px 10px;border-radius:8px;font-size:11px;font-weight:800;letter-spacing:1px;margin-bottom:8px}
.dw-bottom{border-top:1px solid #DCE9E9;margin-top:30px;padding-top:13px;color:#718C98;font-size:12px;display:flex;justify-content:space-between;gap:10px}
@media(max-width:768px){.block-container{padding:1rem 1rem 2rem}.dw-hero{padding:22px 20px}.dw-hero h1{font-size:27px}.dw-bottom{display:block}}
</style>""",unsafe_allow_html=True)

TEAL="#087F75"; NAVY="#164558"; MUTED="#5A747F"; PALE="#B2DAD5"; ORANGE="#E0A452"
def finish_chart(chart,height=310):
    return (chart.properties(height=height,background="white")
      .configure_view(stroke=None)
      .configure_axis(labelColor=MUTED,titleColor=MUTED,labelFontSize=11,titleFontSize=12,gridColor="#E7EFF0",domain=False,ticks=False)
      .configure_legend(labelColor=MUTED,titleColor=MUTED)
      .configure_title(color=NAVY,fontSize=14))
def line_plot(data):
    c=alt.Chart(data).mark_line(color=TEAL,strokeWidth=3,point=alt.OverlayMarkDef(filled=True,size=36)).encode(
      x=alt.X("Date:T",title="Month"),y=alt.Y("Dengue_Cases:Q",title="Reported cases",scale=alt.Scale(zero=True)),
      tooltip=[alt.Tooltip("Date:T",title="Month",format="%b %Y"),alt.Tooltip("Dengue_Cases:Q",title="Reported cases",format=",")])
    st.altair_chart(finish_chart(c,340),use_container_width=True)
def vertical_plot(data,x,y,xtitle,ytitle,order=None):
    c=alt.Chart(data).mark_bar(color=TEAL,cornerRadiusTopLeft=5,cornerRadiusTopRight=5).encode(
        x=alt.X(f"{x}:N",title=xtitle,sort=order if order else "ascending",axis=alt.Axis(labelAngle=0)),
        y=alt.Y(f"{y}:Q",title=ytitle,scale=alt.Scale(zero=True)),
        tooltip=[alt.Tooltip(f"{x}:N",title=xtitle),alt.Tooltip(f"{y}:Q",title=ytitle,format=",.1f" if "Average" in y else ",")])
    st.altair_chart(finish_chart(c,270),use_container_width=True)
def horizontal_plot(data,category,value,title,highlight=None):
    color=alt.condition(alt.datum[category]==highlight,alt.value(TEAL),alt.value(PALE)) if highlight else alt.value(TEAL)
    bar=alt.Chart(data).mark_bar(cornerRadiusEnd=5,size=17).encode(
      y=alt.Y(f"{category}:N",sort="-x",title=None,axis=alt.Axis(labelLimit=190)),
      x=alt.X(f"{value}:Q",title=title,scale=alt.Scale(zero=True)),
      color=color,tooltip=[alt.Tooltip(f"{category}:N",title="Location"),alt.Tooltip(f"{value}:Q",title=title,format=",")])
    st.altair_chart(finish_chart(bar,max(310,24*len(data))),use_container_width=True)
# Exact compressed copies of the source CSVs, used only when no local file exists.
# No synthetic data, API requests, or external download required.
BUNDLED_CSV = {
    "ph_dengue_cases2016-2020.csv": (
        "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"
    ),
    "agusan_del_sur_2026.csv": (
        "eNqVkktugzAURedZhRfgSEACpMOmH1UVaVFSdRrdmhf0JGQjfxqR1beZ4ZlZwDnvXl8fgmbFIwb2k3x0Z3ORRxqN9dSdFRw5eTLB"
        "KlodjYNlI4usqNZ5ts5yWW43sn37FI59gGejyYpfhjiw7qBhxDN4mMQHXd3qBC1eLbRipyJJUefJkj2m0P+Lnu5h547iIdnRGEs+"
        "TpBt0xMEjSv0HM93WTLeWuNGstyhixR5eoIGosVtTi+4/4UByvQmKlBXi1ZsArsIT9/v5V4e+oY5X+3S41vS8XZV+sN9kw00RKfL"
        "Rc09xLtxdIkUmzpdwT/o4aOvVybTf09fLlI="
    ),
}
def read_dataset(filename):
    for path in (ROOT / "data" / filename, ROOT / filename):
        if path.is_file():
            return pd.read_csv(path)
    return pd.read_csv(io.BytesIO(zlib.decompress(base64.b64decode(BUNDLED_CSV[filename]))))

@st.cache_data
def load():
    return validate(read_dataset("ph_dengue_cases2016-2020.csv")), read_dataset("agusan_del_sur_2026.csv").sort_values("Reported_cases", ascending=False)
base,local=load()
if "historical" not in st.session_state: st.session_state.historical=base
if "admin" not in st.session_state: st.session_state.admin=False
if "source" not in st.session_state: st.session_state.source="Original Kaggle CSV"
d=st.session_state.historical
st.sidebar.markdown("""
<div class="dw-brand"><div class="dw-logo">
<svg width="33" height="33" viewBox="0 0 40 40" fill="none"><path d="M20 3L34 9V20C34 28 28 34 20 37C12 34 6 28 6 20V9L20 3Z" stroke="white" stroke-width="2.5" stroke-linejoin="round"/><path d="M11 21H16L19 14L23 27L26 21H30" stroke="white" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></svg>
</div><div><div class="dw-brand-name">DengueWatch</div><div class="dw-brand-sub">Community health</div></div></div>
""",unsafe_allow_html=True)
PAGES=["Bunawan Overview","Historical Trends","Recommendations","Data Management","Reports","About"]
NAV_ICONS={"Bunawan Overview":"▦","Historical Trends":"↗","Recommendations":"✚","Data Management":"▤","Reports":"▥","About":"ⓘ"}
page=st.sidebar.radio("WORKSPACE",PAGES,format_func=lambda x:x)
st.sidebar.divider()
st.sidebar.markdown("""<div class="dw-sidebar-note"><b>● &nbsp; DATA WORKSPACE</b><br>Academic prototype<br>Bunawan, Agusan del Sur<br><br>Published aggregate data only.<br>No real-time surveillance.</div>""",unsafe_allow_html=True)
def section(title,sub):
    st.markdown(f"""<div class="dw-hero"><div class="dw-kicker">DengueWatch &nbsp; / &nbsp; {html.escape(page)}</div><h1>{html.escape(title)}</h1><p>{html.escape(sub)}</p><span class="dw-pill">● &nbsp; Published secondary data</span></div>""",unsafe_allow_html=True)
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
    left,right=st.columns([2.25,1],gap="medium")
    with left:
        with st.container(border=True):
            st.markdown('<div class="dw-panel-kicker">Community intelligence</div>',unsafe_allow_html=True)
            st.subheader("Reported cases by municipality / city")
            st.caption("Sorted by total reported cases. Bunawan is highlighted in teal.")
            horizontal_plot(local,"Municipality","Reported_cases","Reported cases","Bunawan")
    with right:
        with st.container(border=True):
            st.markdown('<div class="dw-panel-kicker">Bunawan profile</div>',unsafe_allow_html=True)
            st.subheader("Share of provincial report")
            share=pd.DataFrame({"Area":["Bunawan","Other municipalities / city"],"Cases":[b,a-b]})
            donut=alt.Chart(share).mark_arc(innerRadius=64,outerRadius=91,cornerRadius=4).encode(
               theta=alt.Theta("Cases:Q"),
               color=alt.Color("Area:N",scale=alt.Scale(domain=["Bunawan","Other municipalities / city"],range=[TEAL,"#E0EFED"]),legend=None),
               tooltip=["Area:N",alt.Tooltip("Cases:Q",format=",")])
            label=alt.Chart(pd.DataFrame({"text":[f"{b/a:.1%}" if a else "N/A"]})).mark_text(size=27,fontWeight="bold",color=NAVY).encode(text="text:N")
            st.altair_chart(finish_chart(donut+label,210),use_container_width=True)
            rank=int((local.Reported_cases>b).sum()+1)
            st.markdown(f'<div class="dw-mini"><small>Rank by reported case count</small><b>{rank} of {len(local)}</b><small>Not an incidence or risk ranking</small></div>',unsafe_allow_html=True)
            st.markdown(f'<div class="dw-mini"><small>Reporting date</small><b style="font-size:18px">{html.escape(str(local.As_of.iloc[0]))}</b><small>Single published snapshot</small></div>',unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown('<div class="dw-panel-kicker">Source records</div>',unsafe_allow_html=True)
        st.subheader("Municipality / city case ledger")
        st.dataframe(local[["Municipality","Reported_cases","As_of"]],hide_index=True,use_container_width=True)
        csv_button(local,"agusan_del_sur_snapshot.csv")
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
    with st.container(border=True):
        st.markdown('<div class="dw-panel-kicker">Time series</div>',unsafe_allow_html=True)
        st.subheader("Monthly reported dengue cases")
        line_plot(f.groupby("Date",as_index=False).Dengue_Cases.sum())
    left,right=st.columns(2)
    with left:
        with st.container(border=True):
            st.subheader("Annual totals")
            vertical_plot(f.groupby("Year",as_index=False).Dengue_Cases.sum(),"Year","Dengue_Cases","Year","Reported cases")
    with right:
        with st.container(border=True):
            st.subheader("Cases by region")
            horizontal_plot(f.groupby("Region",as_index=False).Dengue_Cases.sum(),"Region","Dengue_Cases","Reported cases")
    st.warning("Mortality rates are withheld because the original dataset contains inconsistent death counts. Case totals are as reported, not independently verified.")
    with st.expander("Inspect source records and mortality flags"):
        st.dataframe(f[REQUIRED+["Quality_flag"]],hide_index=True,use_container_width=True)
    csv_button(f[REQUIRED+["Quality_flag"]],"historical_filtered.csv")
elif page=="Recommendations":
    section("Community health recommendations","Decision-support for review by the Bunawan Municipal Health Office")
    st.info("These are evidence-based planning suggestions, not a risk prediction, clinical advice or an official alert. Local data are a dated snapshot; regional history is only a planning reference.")
    WHO="https://www.who.int/news-room/fact-sheets/detail/dengue-and-severe-dengue/"
    rows=[]
    def recommendation(topic,evidence,action,owner,source):
        rows.append({"Recommendation":topic,"Evidence":evidence,"Suggested action":action,"Suggested responsible group":owner,"Source":source})
    # Local case burden: stated as counts, not a population-adjusted risk rank.
    match=local[local.Municipality.eq("Bunawan")]
    if not match.empty:
        count=int(match.Reported_cases.iloc[0])
        snapshot=str(match.As_of.iloc[0])
        same=local[local.As_of.eq(match.As_of.iloc[0])]
        total=int(same.Reported_cases.sum())
        rank=int((same.Reported_cases>count).sum()+1)
        c1,c2,c3=st.columns(3)
        c1.metric("Bunawan reported cases",f"{count:,}")
        c2.metric("Case-count rank",f"{rank} of {len(same)}")
        c3.metric("Share of reported cases",f"{count/total:.1%}" if total else "N/A")
        st.caption(f"Snapshot as of {snapshot}. Rank and share describe case counts, not dengue incidence or risk.")
        recommendation("Review local surveillance",f"Bunawan: {count:,} reported cases; rank {rank} of {len(same)} by count as of {snapshot}.","Review the latest official municipal and barangay reports, verify case definitions, and discuss appropriate follow-up with health staff.","Municipal Health Office and barangay health workers",LOCAL)
    # Historical patterns: use only complete years so unequal coverage cannot skew the month comparison.
    st.subheader("Historical planning reference")
    regions=sorted(d.Region.unique())
    region=st.selectbox("Historical region",regions,index=regions.index("Region XIII") if "Region XIII" in regions else 0)
    regional=d[d.Region.eq(region)]
    complete=regional.groupby("Year").Month.nunique()
    complete_years=sorted(complete[complete.eq(12)].index.tolist())
    picked=st.multiselect("Complete historical years",complete_years,default=complete_years,key="recommend_years_"+region)
    if picked:
        f=regional[regional.Year.isin(picked)]
        averages=f.groupby("Month").Dengue_Cases.mean().reindex(MONTHS)
        top=averages.nlargest(3)
        label=", ".join(top.index.tolist())
        chart_df=averages.rename("Average reported cases").rename_axis("Month").reset_index()
        chart_df["Month"]=[f"{i+1:02d} {m[:3]}" for i,m in enumerate(chart_df.Month)]
        with st.container(border=True):
            st.markdown('<div class="dw-panel-kicker">Historical monthly averages</div>',unsafe_allow_html=True)
            vertical_plot(chart_df,"Month","Average reported cases","Month","Average reported cases",chart_df.Month.tolist())
        st.caption(f"{region}; selected complete years: {', '.join(map(str,picked))}. Highest historical monthly averages: {label}. This does not forecast Bunawan cases.")
        recommendation("Plan ahead of historical peak months",f"{region}, selected complete years: {', '.join(map(str,picked))}; highest average months: {label}.","Consider scheduling community awareness and prevention activities before the historically busier months; check current MHO reports before choosing dates.","Municipal Health Office, barangay officials and schools",st.session_state.source)
    else:
        st.warning("Select at least one complete year to compare historical months.")
    flagged=int(regional.Quality_flag.sum())
    if flagged:
        recommendation("Verify historical data quality",f"{region}: {flagged} records where deaths exceed cases in the active dataset.","Ask the data custodian to verify anomalous values; do not use the unverified death counts to calculate mortality rates.","Data administrator / health information officer",st.session_state.source)
    recommendation("Support community source reduction","Published provincial outbreak guidance and WHO dengue prevention guidance.","Coordinate community clean-up and weekly checks of water-holding containers; cover, empty or clean containers as appropriate.","Barangay officials, households and schools",WHO)
    recommendation("Coordinate risk communication","Local health authorities have promoted community participation and early consultation.","Share official dengue prevention messages and refer residents to the local health facility for medical concerns. Follow health-authority guidance on any vector-control activity.","Municipal Health Office and barangay health workers",OFFICIAL)
    recommendation("Refresh the local data","The local dataset is a single dated snapshot; no recent barangay-level records or population denominators are bundled.","Request updated aggregate case reports, reporting dates and relevant population denominators before estimating incidence or identifying priority barangays.","Health information officer",LOCAL)
    st.subheader("Recommended actions")
    for idx,r in enumerate(rows,1):
        with st.container(border=True):
            st.markdown(f'<span class="dw-action-no">ACTION {idx:02d}</span>',unsafe_allow_html=True)
            st.markdown(f"### {r['Recommendation']}")
            st.caption(r["Evidence"])
            st.write(r["Suggested action"])
            st.caption("Suggested responsible group: "+r["Suggested responsible group"])
    st.caption(f"Public health guidance: [Province of Agusan del Sur]({OFFICIAL}) and [World Health Organization]({WHO}).")
    st.download_button("Download recommendations (CSV)",pd.DataFrame(rows).to_csv(index=False).encode(),file_name="denguewatch_recommendations.csv",mime="text/csv")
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


st.markdown('<div class="dw-bottom"><span>DengueWatch • IS 108 System Analysis and Design</span><span>Bunawan, Agusan del Sur · Academic prototype</span></div>',unsafe_allow_html=True)
