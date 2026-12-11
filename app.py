
"""DWG Quantity Take-Off | Professional Light UI
Run: streamlit run app.py
"""

import io
import json
import tempfile
from collections import OrderedDict
from pathlib import Path
import logging
import time
import tempfile
from pathlib import Path
import streamlit as st
import pandas as pd
import streamlit as st

from export.excel import write_workbook
from export.template import fill_template
from ingest.convert import IngestError
from ingest.pipeline import ingest
from pipeline import UNIT_M, analyse_drawing, pick_unit, pick_view


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="DWG Quantity Take-Off",
    page_icon="📐",
    layout="wide",
    initial_sidebar_state="expanded"
)


# --------------------------------------------------
# CUSTOM LIGHT THEME
# --------------------------------------------------

st.markdown("""
<style>

/* =================================
   GLOBAL LIGHT THEME
================================= */

.stApp,
[data-testid="stAppViewContainer"] {
    background: #F5F7FB !important;
    color: #172554 !important;
}

.main .block-container {
    max-width: 1450px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* Main text */

h1, h2, h3, h4, p, label {
    color: #172554;
}

/* =================================
   SIDEBAR
================================= */

[data-testid="stSidebar"] {
    background: #FFFFFF !important;
    border-right: 1px solid #E2E8F0;
}

[data-testid="stSidebar"] * {
    color: #334155;
}

/* =================================
   TEXT INPUTS
================================= */

.stTextInput input,
.stNumberInput input,
.stTextArea textarea,
[data-baseweb="input"] input,
[data-baseweb="textarea"] textarea {
    background-color: #FFFFFF !important;
    color: #172554 !important;
    -webkit-text-fill-color: #172554 !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 8px !important;
    caret-color: #2563EB !important;
}

.stTextInput input::placeholder,
.stNumberInput input::placeholder,
.stTextArea textarea::placeholder {
    color: #94A3B8 !important;
    -webkit-text-fill-color: #94A3B8 !important;
}

/* Number input controls */

[data-testid="stNumberInput"] button {
    background: #EFF6FF !important;
    color: #1D4ED8 !important;
    border-color: #CBD5E1 !important;
}

/* =================================
   SELECTBOX
================================= */

[data-baseweb="select"] > div {
    background-color: #FFFFFF !important;
    border-color: #CBD5E1 !important;
    color: #172554 !important;
}

[data-baseweb="select"] input {
    color: #172554 !important;
    -webkit-text-fill-color: #172554 !important;
}

[data-baseweb="select"] span {
    color: #172554 !important;
}

/* Dropdown menu */

[data-baseweb="popover"],
[data-baseweb="menu"],
[data-baseweb="menu"] ul {
    background-color: #FFFFFF !important;
}

[data-baseweb="menu"] li {
    color: #172554 !important;
}

/* =================================
   MULTISELECT
================================= */

[data-testid="stMultiSelect"] [data-baseweb="tag"] {
    background-color: #DBEAFE !important;
}

[data-testid="stMultiSelect"] [data-baseweb="tag"] span {
    color: #1D4ED8 !important;
}

/* =================================
   CHECKBOXES
================================= */

[data-testid="stCheckbox"] label {
    color: #334155 !important;
}

[data-testid="stCheckbox"] input {
    accent-color: #2563EB !important;
}

/* =================================
   FILE UPLOADER
================================= */

[data-testid="stFileUploader"] {
    background: #FFFFFF !important;
    border: 1.5px dashed #93B4F5 !important;
    border-radius: 12px !important;
    padding: 15px !important;
}

[data-testid="stFileUploader"] section {
    background: #FFFFFF !important;
}

[data-testid="stFileUploader"] button {
    background: #EFF6FF !important;
    color: #1D4ED8 !important;
    border: 1px solid #BFDBFE !important;
}

/* =================================
   BUTTONS
================================= */

.stButton > button,
.stDownloadButton > button {
    background: #2563EB !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    padding: 10px 18px !important;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    background: #1D4ED8 !important;
    color: #FFFFFF !important;
}

/* =================================
   METRIC CARDS
================================= */

[data-testid="stMetric"] {
    background: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 12px !important;
    padding: 18px !important;
    box-shadow: 0 2px 8px rgba(15,23,42,0.04);
}

[data-testid="stMetricLabel"] {
    color: #64748B !important;
}

[data-testid="stMetricValue"] {
    color: #172554 !important;
}

/* =================================
   EXPANDERS
================================= */

[data-testid="stExpander"] {
    background: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 12px !important;
}

[data-testid="stExpander"] summary {
    color: #172554 !important;
}

/* =================================
   DATAFRAMES
================================= */

[data-testid="stDataFrame"],
[data-testid="stDataEditor"] {
    background: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 10px !important;
}

/* =================================
   TABS
================================= */

.stTabs [data-baseweb="tab-list"] {
    gap: 12px;
    border-bottom: 1px solid #E2E8F0;
}

.stTabs [data-baseweb="tab"] {
    color: #64748B !important;
}

.stTabs [aria-selected="true"] {
    color: #2563EB !important;
}

/* =================================
   ALERTS
================================= */

[data-testid="stAlert"] {
    border-radius: 10px;
}

/* =================================
   FOOTER
================================= */

.app-footer {
    text-align: center;
    color: #94A3B8;
    font-size: 12px;
    padding: 25px 0;
}
/* ==========================================
   FINAL OVERRIDES - REMOVE DARK/GREEN COLORS
========================================== */

/* 1. SUCCESS / NOTIFICATION MESSAGES */

[data-testid="stAlert"],
[data-testid="stNotification"] {
    background: #EFF6FF !important;
    border: 1px solid #BFDBFE !important;
    border-radius: 10px !important;
    color: #1E40AF !important;
}

[data-testid="stAlert"] *,
[data-testid="stNotification"] * {
    color: #1E40AF !important;
}

/* 2. UPLOADED FILE CHIPS */

[data-testid="stFileUploaderFile"] {
    background: #F1F5F9 !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 8px !important;
    color: #172554 !important;
}

[data-testid="stFileUploaderFile"] * {
    color: #172554 !important;
}

[data-testid="stFileUploader"] [data-baseweb="tag"] {
    background: #DBEAFE !important;
    color: #1E40AF !important;
}

/* 3. FILE UPLOADER AREA */

[data-testid="stFileUploader"] section {
    background: #FFFFFF !important;
    border: 1px dashed #93B4F5 !important;
}

[data-testid="stFileUploader"] button {
    background: #EFF6FF !important;
    color: #1D4ED8 !important;
    border: 1px solid #BFDBFE !important;
}

/* 4. SUCCESS BOXES AND STATUS CONTAINERS */

.stAlert,
div[role="alert"] {
    background-color: #EFF6FF !important;
    color: #1E40AF !important;
}

/* 5. GENERAL TEXT VISIBILITY */

[data-testid="stAppViewContainer"] {
    color: #172554 !important;
}

[data-testid="stMarkdownContainer"] p {
    color: #475569;
}

/* 6. DOWNLOAD BUTTON */

.stDownloadButton button {
    background: #2563EB !important;
    color: #FFFFFF !important;
    border: none !important;
}

.stDownloadButton button:hover {
    background: #1D4ED8 !important;
}

/* 7. REMOVE DARK BACKGROUNDS FROM EXPANDERS */

[data-testid="stExpander"],
[data-testid="stExpander"] details {
    background: #FFFFFF !important;
    color: #172554 !important;
}

/* 8. CLEAN WHITE SIDEBAR */

[data-testid="stSidebar"] {
    background: #FFFFFF !important;
}
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# HEADER
# --------------------------------------------------

# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.markdown(
    """
    <div style="color:#2563EB;
                font-size:12px;
                font-weight:700;
                letter-spacing:1.5px;">
        CONSTRUCTION INTELLIGENCE PLATFORM
    </div>
    """,
    unsafe_allow_html=True
)

st.title("📐 DWG Quantity Take-Off")

st.markdown(
    "Upload CAD drawings, analyze geometry, configure measurements "
    "and generate structured BOQ Excel reports."
)

st.divider()


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:

    st.markdown("""
    <div style="padding-bottom: 15px;">
        <div style="font-size: 23px; font-weight: 750; color: #172554;">
            📐 DWG Analyzer
        </div>
        <div style="font-size: 12px; color: #64748B;">
            Quantity Take-Off System
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    st.markdown("### BOQ Configuration")

    tpl = st.file_uploader(
        "Company BOQ template",
        type=["xlsx"],
        help="Upload your company BOQ workbook. The output preserves its layout, item list and rates."
    )

    if tpl:
        st.success("BOQ template uploaded")

    st.divider()

    st.markdown("### Workflow")

    st.markdown("""
    <div style="font-size: 13px; line-height: 2.2; color: #475569;">
        <div>① &nbsp; Upload CAD drawings</div>
        <div>② &nbsp; Review drawing geometry</div>
        <div>③ &nbsp; Configure measurements</div>
        <div>④ &nbsp; Analyze quantities</div>
        <div>⑤ &nbsp; Export Excel BOQ</div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    st.caption("DWG Quantity Take-Off | POC")
    st.caption("Automated drawing analysis and BOQ generation")


# --------------------------------------------------
# FILE UPLOAD
# --------------------------------------------------

st.markdown("### Drawing Upload")

st.caption(
    "Upload one or multiple AutoCAD drawings or previously ingested JSON files."
)

files = st.file_uploader(
    "Drag and drop your drawings here",
    type=["dwg", "dxf", "json"],
    accept_multiple_files=True,
    help="Supported formats: DWG, DXF and JSON"
)

if files:
    st.success(f"{len(files)} drawing(s) selected")

else:
    st.info("Upload your drawing files to begin the quantity take-off process.")


# --------------------------------------------------
# DRAWING LOADER
# --------------------------------------------------
'''
@st.cache_data(
    show_spinner="Reading drawing: converting, extracting and splitting into views..."
)
def load(name, content):

    if name.lower().endswith(".json"):
        return json.loads(content)

    tmp = Path(tempfile.mkdtemp()) / name
    tmp.write_bytes(content)

    return ingest(tmp)

'''

logger = logging.getLogger("dwg_pipeline")
logger.setLevel(logging.INFO)


@st.cache_data(show_spinner=False)
def load(name, content):

    started = time.time()

    logger.info("PIPELINE START | file=%s | size=%s",
                name, len(content))

    try:
        if name.lower().endswith(".json"):
            logger.info("JSON parsing started")
            import json
            data = json.loads(content)
            logger.info("JSON parsing completed")
            return data

        tmp = Path(tempfile.mkdtemp()) / name
        tmp.write_bytes(content)

        logger.info("TEMP FILE CREATED | path=%s", tmp)

        logger.info("INGEST STARTED")
        from ingest.pipeline import ingest

        data = ingest(tmp)

        logger.info(
            "INGEST COMPLETED | elapsed=%.2fs",
            time.time() - started
        )

        return data

    except Exception:
        logger.exception(
            "PIPELINE FAILED | elapsed=%.2fs",
            time.time() - started
        )
        raise

# --------------------------------------------------
# DRAWING ANALYSIS
# --------------------------------------------------

results = []

for up in files or []:

    try:
        data = load(up.name, up.getvalue())

    except IngestError as e:
        st.error(f"{up.name}: {e}")
        continue

    except Exception as e:
        st.error(
            f"{up.name}: could not be read "
            f"({type(e).__name__}: {e})"
        )
        continue

    with st.expander(
        f"📄 {up.name}",
        expanded=True
    ):

        st.markdown("#### Drawing Overview")

        u0, _, why = pick_unit(data, {})
        views = data.get("views", [])

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Total Entities",
            len(data["entities"])
        )

        c2.metric(
            "Views Detected",
            len(views)
        )

        c3.metric(
            "Layers Identified",
            len(data["layers"])
        )

        st.divider()

        # Drawing configuration

        st.markdown("#### Drawing Configuration")

        a, b = st.columns(2)

        unit = a.selectbox(
            "Drawing unit (confirm)",
            list(UNIT_M),
            index=list(UNIT_M).index(u0),
            key=up.name + "u",
            help=why
        )

        vopts = {
            f"#{v['id']}  {v['layout']}  [{v['kind']}]  "
            f"({v['entity_count']} objects)": v["id"]
            for v in views
        }

        dv = pick_view(data, {})
        labels = list(vopts)

        vsel = (
            b.selectbox(
                "Plan view to measure",
                labels,
                index=labels.index(
                    next(k for k, i in vopts.items() if i == dv)
                )
            )
            if vopts else None
        )

        base = {
            "unit": unit,
            "view": vopts[vsel] if vsel else None
        }

        r0 = analyse_drawing(data, base, up.name)

        # Wall configuration

        st.divider()

        st.markdown("#### Wall Measurement Configuration")

        layers_in_view = sorted({
            e["layer"]
            for e in data["entities"]
            if e["type"] in ("LINE", "LWPOLYLINE")
            and (
                base["view"] is None
                or base["view"] in e.get("views", [])
            )
        })

        wl_opts = sorted(
            set(layers_in_view) | set(r0["wall_layers"] or [])
        )

        wl = st.multiselect(
            "Select layers containing walls",
            wl_opts,
            default=list(r0["wall_layers"] or []),
            key=up.name + "w"
        )

        d, e, f_ = st.columns(3)

        H = d.number_input(
            "Wall height (m)",
            1.0,
            30.0,
            4.0,
            0.1,
            key=up.name + "h"
        )

        plaster = e.checkbox(
            "Plaster both faces",
            True,
            key=up.name + "p"
        )

        paint = f_.checkbox(
            "Painting",
            True,
            key=up.name + "c"
        )

        gopts = {
            f"{g['thickness'] * r0['f'] * 1000:.0f} mm "
            f"({g['pieces']} pieces)":
            g["thickness"] * r0["f"] * 1000
            for g in r0["wall_groups"]
        }

        gsel = (
            st.selectbox(
                "Wall thickness group",
                list(gopts),
                key=up.name + "g"
            )
            if gopts else None
        )

        # Area configuration

        st.divider()

        st.markdown("#### Area Measurement")

        amap = {}

        for r in r0["areas"]:

            selected = st.checkbox(
                f"Report area of '{r['layer']}' "
                f"({r['n']} outlines, "
                f"{r['area'] * r0['f'] ** 2:,.0f} Sq.M)",
                value="canopy" in r["layer"].lower(),
                key=up.name + "a" + r["layer"]
            )

            if selected:
                amap[r["layer"]] = (
                    "Area of layer " + r["layer"]
                )

        amap = {
            k: (
                "Canopy roofing (plan area)"
                if "canopy" in k.lower()
                else v
            )
            for k, v in amap.items()
        }

        # Floor / slab configuration

        with st.expander(
            "🏗️ Floor / Slab Configuration",
            expanded=False
        ):

            st.caption(
                "Configure slab dimensions, joint spacing and dowel spacing."
            )

            g1, g2, g3 = st.columns(3)

            thick = g1.number_input(
                "Slab thickness (m)",
                0.05,
                1.0,
                0.175,
                0.005,
                key=up.name + "ft"
            )

            jsp = g2.number_input(
                "Joint spacing (m)",
                1.0,
                12.0,
                4.0,
                0.5,
                key=up.name + "fj"
            )

            dsp = g3.number_input(
                "Dowel spacing (m)",
                0.1,
                2.0,
                0.6,
                0.05,
                key=up.name + "fd"
            )

            det = [
                (r["name"], float(r["L"]), float(r["B"]))
                for r in r0["floor_rects"]
            ]

            ed = st.data_editor(
                pd.DataFrame(
                    det,
                    columns=["name", "L", "B"]
                ),
                num_rows="dynamic",
                key=up.name + "fr",
                use_container_width=True,
                column_config={
                    "name": "Block name",
                    "L": st.column_config.NumberColumn(
                        "Length (m)",
                        min_value=0.0
                    ),
                    "B": st.column_config.NumberColumn(
                        "Breadth (m)",
                        min_value=0.0
                    )
                }
            )

            rects = [
                {
                    "name": str(r["name"] or "Floor block"),
                    "L": float(r["L"]),
                    "B": float(r["B"]),
                    "source": (
                        "detected"
                        if (
                            r["name"],
                            float(r["L"]),
                            float(r["B"])
                        ) in det
                        else "input"
                    )
                }
                for _, r in ed.iterrows()
                if (
                    pd.notna(r["L"])
                    and pd.notna(r["B"])
                    and r["L"] > 0
                    and r["B"] > 0
                )
            ]

        # Analysis parameters

        params = {
            **base,
            "wall_height_m": H,
            "plaster": plaster,
            "paint": paint,
            "wall_layers": wl or None,
            "area_map": amap,
            "wall_thickness_mm": gopts.get(gsel),
            "floor_rects": rects,
            "floor_thickness_m": thick,
            "joint_spacing_m": jsp,
            "dowel_spacing_m": dsp
        }

        res = analyse_drawing(
            data,
            params,
            up.name
        )

        results.append(res)

        # Quantity summary

        st.divider()

        st.markdown("### Quantity Summary")

        net = OrderedDict()

        for l in res["lines"]:

            n = net.setdefault(
                l["item"],
                {
                    "Item": "",
                    "Unit": l["unit"],
                    "Quantity": 0.0,
                    "Status": l["status"]
                }
            )

            n["Quantity"] += l["qty"]
            n["Item"] = n["Item"] or l["item_name"]

        quantity_df = pd.DataFrame(net.values()).round(2)

        if not quantity_df.empty:

            st.dataframe(
                quantity_df,
                use_container_width=True,
                hide_index=True
            )

        else:
            st.info("No measurable quantities were generated.")

        # Detailed results

        st.markdown("### Detailed Analysis")

        t1, t2, t3 = st.tabs([
            "🚪 Openings",
            "📋 Schedule Found",
            "⚠️ Validation Flags"
        ])

        with t1:

            openings_df = pd.DataFrame([
                {
                    "Type": o["kind"],
                    "Width (m)": round(
                        o["width"] * res["f"], 2
                    ),
                    "Confidence": o["confidence"],
                    "Evidence": "; ".join(o["evidence"])
                }
                for o in res["openings"]
            ])

            st.dataframe(
                openings_df,
                use_container_width=True,
                hide_index=True
            )

        with t2:

            schedule_df = pd.DataFrame(
                (res["schedule"] or {"rows": []})["rows"]
            )

            st.dataframe(
                schedule_df,
                use_container_width=True,
                hide_index=True
            )

        with t3:

            if res["flags"]:

                for fl in res["flags"]:
                    st.warning(fl)

            else:
                st.success("No validation flags detected.")


# --------------------------------------------------
# EXCEL EXPORT
# --------------------------------------------------

if results:

    st.divider()

    st.markdown("## Export Quantity Take-Off")

    st.caption(
        "Your drawing analysis is complete. "
        "Generate the consolidated Excel workbook below."
    )

    buf = io.BytesIO()
    name = "quantity_takeoff.xlsx"

    if tpl is not None:

        tp = Path(tempfile.mkdtemp()) / "template.xlsx"
        tp.write_bytes(tpl.getvalue())

        try:

            info = fill_template(
                tp,
                buf,
                results
            )

            name = "quantity_takeoff_boq_template.xlsx"

            st.success(
                f"BOQ template applied successfully: "
                f"{info['item_rows']} item rows kept, "
                f"{len(info['linked'])} filled from drawings."
            )

            if info["missing"]:
                st.warning(
                    f"Not found in your template: {info['missing']}"
                )

        except Exception as e:

            st.error(
                f"Template could not be used "
                f"({type(e).__name__}: {e}). "
                f"A standard workbook is offered instead."
            )

            buf = io.BytesIO()

            write_workbook(
                buf,
                results,
                "Quantity take-off (proof of concept)"
            )

    else:

        write_workbook(
            buf,
            results,
            "Quantity take-off (proof of concept)"
        )

    st.markdown("""
    <div style="
        background: #FFFFFF;
        border: 1px solid #BFDBFE;
        border-radius: 12px;
        padding: 20px;
        margin: 15px 0;
    ">
        <div style="
            color: #172554;
            font-size: 17px;
            font-weight: 700;
        ">
            Excel Report Ready
        </div>
        <div style="
            color: #64748B;
            font-size: 13px;
            margin-top: 6px;
        ">
            Your quantity take-off workbook is ready for download.
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.download_button(
        "⬇ Download Excel Report",
        buf.getvalue(),
        name,
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary",
        use_container_width=True
    )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.markdown("""
<div class="app-footer">
    DWG Quantity Take-Off System · Proof of Concept
    <br>
    Automated CAD Analysis | Measurement | BOQ Generation
</div>
""", unsafe_allow_html=True)
