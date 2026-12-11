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
