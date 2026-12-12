# Supplier Selection DSS (AHP + TOPSIS)

Run:
    pip install -r requirements.txt
    streamlit run app.py

Files: app.py (interface), dashboard.py (dashboard tab), importer.py (Excel upload), core.py (calculations), Manual_Calculations.xlsx (manual solution and verification).
Data can be loaded from Excel/CSV (download the template in tab B).
Criteria can be renamed, added or deleted (2 to 10). Typed weights must total exactly 1.
All company and supplier data are illustrative assumptions.

## Deploy on Streamlit Community Cloud
1. Open https://share.streamlit.io and sign in with GitHub.
2. Create app, choose this repository, branch `main`, main file `app.py`.
3. Press Deploy.
