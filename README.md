# DengueWatch
IS 108 System Analysis and Design academic prototype for Bunawan, Agusan del Sur.
## Run locally
1. Extract the ZIP, open terminal in the folder containing app.py.
2. Install Python 3.10+ and run: python -m pip install -r requirements.txt
3. Run: python -m streamlit run app.py
## Deploy to Streamlit Community Cloud
Upload app.py, data_tools.py, requirements.txt, data/ and README.md to a new GitHub repository (e.g., denguewatch-bunawan). Set main file path to app.py and deploy. The bundled datasets need no network request. 
Optional admin: set DENGUEWATCH_ADMIN_PASSWORD as an environment variable locally. On Community Cloud, use a runtime environment setting or adapt the app to Streamlit secrets. Without a configured password, the application is read-only. Imported historical data is only available to the current session; the original file is preserved.
## Data sources
- Jhon Vincent Gupo (2022). Philippines Dengue Cases 2016–2020. Kaggle. https://www.kaggle.com/datasets/vincentgupo/dengue-cases-in-the-philippines (CC0). Original ZIP downloaded via Kaggle; CSV compared byte-for-byte to https://github.com/Batchaaaaan/dengue_cases_analysis/blob/main/data/ph_dengue_cases2016-2020.csv.
- Mindanao Daily News (October 2026), Agusan del Sur logs 2,018 dengue cases, 14 deaths. https://mindanaodailynews.com/agusan-del-sur-logs-2018-dengue-cases-14-deaths/ (14 local government counts, PHO situationer Oct 1, 2026; cumulative Jan 1–Oct 1). Data transcribed from the article, not from Kaggle.
- Province of Agusan del Sur (Oct 2, 2026), https://agusandelsur.gov.ph/2026/10/02/agusan-del-sur-declares-province-wide-dengue-outbreak/
## Limitations
Historical regions are not municipalities. Local figures are a single snapshot. No barangay records, personal records, predictions or real-time feed. Eighteen raw historical rows have deaths exceeding cases; they remain in the original data, and mortality rates are withheld. Cases are reported counts and not population-adjusted.
