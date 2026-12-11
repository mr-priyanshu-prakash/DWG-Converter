# DWG Quantity Take-off (proof of concept)

Upload AutoCAD drawings (DWG/DXF) and get an auditable Excel BOQ. Geometry measures, rules from the textbook apply, and a vision model only labels symbols the rules cannot type. Every quantity is traceable to its source.

## Run locally
    python -m venv venv && source venv/bin/activate
    pip install -r requirements.txt
    brew install libredwg          # DWG -> DXF converter (macOS); Linux: apt install libredwg-tools
    python rules/build_knowledge.py
    python -m pytest -q
    python -m streamlit run app.py

## Privacy
Do not commit drawings, company BOQ workbooks (they contain rates), or the book PDF. The `.gitignore` blocks them.
Upload them in the running app instead. The optional Gemini free tier may use submitted data to improve Google products: use non-confidential drawings only.

## Deploy
Streamlit Community Cloud: main file `app.py`, Python 3.12. `packages.txt` installs the DWG converter. If a DWG fails to convert, upload a DXF or an ingested `.json` instead.