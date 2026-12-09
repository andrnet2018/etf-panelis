from datetime import datetime, timezone
from os import getenv
from urllib.parse import quote
from zoneinfo import ZoneInfo
import streamlit as st
from instruments import WEBN, MSFT, search
from demo import demo_history
from webn import ISIN, market_history, read_csv, technical

DEMO = getenv("ETF_DATA_MODE") != "live"

st.set_page_config(page_title="Akciju un ETF panelis", layout="centered")
for key, default in {"instrument": None, "snapshot": None, "results": [], "refresh": False}.items():
    st.session_state.setdefault(key, default)

def open_instrument(item):
    st.session_state.instrument = item
    st.session_state.snapshot = None
    st.session_state.refresh = True
    st.session_state.pop("source", None)
    st.session_state.pop("upload", None)
    st.rerun()

def lv(num, suffix=""):
    return "—" if num is None else f"{num:.2f}".replace(".", ",") + suffix

st.caption("MĀCĪBU PROTOTIPS  ·  AKCIJAS UN ETF")
if DEMO:
    st.info("Demonstrācijas režīms. WEBN un MSFT cenas ir sintētiskas, nevis tirgus dati.")
item = st.session_state.instrument
if item is None:
    st.title("Atrodi akciju vai ETF")
    st.write("Ievadi nosaukumu vai biržas simbolu un izvēlies, ko analizēt.")
    with st.form("search"):
        query = st.text_input("Nosaukums vai biržas simbols", placeholder="Piemēram, WEBN, Amundi vai Microsoft", max_chars=90)
        submit = st.form_submit_button("Meklēt", type="primary")
    if submit:
        st.session_state.results = []
        st.session_state.pop("result", None)
        if not query.strip():
            st.warning("Ievadi nosaukumu vai biržas simbolu.")
        else:
            try:
                with st.spinner("Meklē instrumentus…"):
                    st.session_state.results = search(query.strip(), offline=DEMO)
                if not st.session_state.results:
                    st.info("Nekas nav atrasts. Pamēģini precīzu biržas simbolu vai īsāku nosaukumu.")
            except Exception:
                st.error("Datu avota meklēšana šobrīd nav pieejama. Izmēģini kādu no piemēriem zemāk.")
    if st.session_state.results:
        selected = st.radio("Meklēšanas rezultāti", st.session_state.results, format_func=lambda i: i.label, key="result")
        if st.button("Atvērt analīzi", type="primary"):
            open_instrument(selected)
    st.caption("Ātrie piemēri")
    a, b = st.columns(2)
    if a.button("WEBN · Pasaules akciju ETF", width="stretch"):
        open_instrument(WEBN)
    if b.button("MSFT · Microsoft", width="stretch"):
        open_instrument(MSFT)
    st.stop()

if st.button("← Meklēt citu instrumentu"):
    st.session_state.instrument = None
    st.session_state.snapshot = None
    st.session_state.results = []
    st.rerun()

st.title(item.symbol)
st.markdown(f"**{item.name}**")
st.caption(f"{'ETF' if item.kind == 'ETF' else 'Akcija'} · {item.exchange}" + (f" · {item.currency}" if item.currency else ""))
source = "Demonstrācijas dati" if DEMO else st.radio("Datu avots", ("Yahoo Finance", "CSV fails"), horizontal=True, key="source") if item.currency else "Yahoo Finance"
upload = st.file_uploader(f"{item.symbol} dienas slēgumi {item.currency} (Date,Close)", type="csv", key="upload") if source == "CSV fails" else None
if st.button("Atjaunot", type="primary") or st.session_state.refresh:
    st.session_state.refresh = False
    updated = False
    try:
        with st.spinner("Ielādē datus…"):
            if DEMO:
                close, currency = demo_history(item.symbol), item.currency
            elif source == "CSV fails":
                if upload is None:
                    raise ValueError("Vispirms pievieno CSV failu.")
                close, currency = read_csv(upload), item.currency
            else:
                close, currency = market_history(item.symbol, item.currency)
            st.session_state.snapshot = (item.symbol, close, currency, source, datetime.now(timezone.utc))
            updated = True
    except ValueError as exc:
        st.error(f"Neizdevās atjaunot datus. {str(exc)[:155]}")
    except Exception:
        st.error("Neizdevās saņemt datus no avota. Pamēģini vēlreiz.")
    if st.session_state.snapshot is not None and not updated:
        st.caption("Zemāk paliek iepriekš ielādētais rezultāts.")

snapshot = st.session_state.snapshot
if snapshot and snapshot[0] != item.symbol:
    snapshot = None
if snapshot:
    _, close, currency, actual_source, loaded = snapshot
    frame, rsi, change, score, rules = technical(close)
    day = close.index[-1]
    stamp = loaded.astimezone(ZoneInfo("Europe/Riga")).strftime("%d.%m.%Y. %H:%M")
    st.caption(f"{actual_source} · Pēdējais slēgums: **{day:%d.%m.%Y.}** · Ielādēts: {stamp} (Rīga) · Sesijas: {len(close)}")
    if not DEMO and (datetime.now(timezone.utc).date() - day.date()).days > 7:
        st.warning("Pēdējais slēgums ir vecāks par 7 kalendārajām dienām. Pārbaudi datu aktualitāti.")

graph, signal, profile = st.tabs(["Pārskats un grafiks", "Tehniskā analīze", "Par instrumentu"])
with graph:
    if snapshot:
        a, b, c = st.columns(3)
        a.metric("Pēdējā slēgšanas cena", lv(float(close.iloc[-1]), f" {currency}"))
        b.metric("Izmaiņa 20 sesijās", lv(change, " %"))
        c.metric("RSI 14", lv(rsi))
        st.subheader("Cena un slīdošie vidējie")
        st.line_chart(
            frame, x_label="Datums", y_label=currency,
            color=["#167D78", "#C37C28", "#5679A8"], height=320,
            alt=f"{item.symbol} dienas slēgšanas cenas {currency} salīdzinājumā ar 50 un 200 sesiju vidējiem.",
        )
        if not DEMO:
            st.caption("Dienas dati, nevis reāllaika kotējums." if actual_source == "Yahoo Finance" else "CSV faila birža un valūta nav automātiski pārbaudīta.")
    else:
        st.info("Cenu datu nav. Nospied Atjaunot, lai mēģinātu vēlreiz.")
with signal:
    st.subheader("Tehniskais signāls")
    if not snapshot or score is None:
        st.info("Skalai vajadzīgas vismaz 200 dienas slēgšanas cenas.")
    else:
        label = "Vājš" if score <= 30 else "Spēcīgs" if score >= 70 else "Neitrāls"
        st.progress(score, text=f"**{score}/100 punkti · {label}**")
        st.caption("Mācību indikators, nevis cenas prognoze vai pirkšanas/pārdošanas ieteikums.")
        st.write("Katram salīdzinājumam: 20 punkti, ja rādītājs ir virs robežas, 10, ja vienāds, un 0, ja zem tās.")
        for name, points in rules:
            st.write(f"{name}: **{points}/20**")
        if rsi >= 70 or rsi <= 30:
            st.caption("RSI atrodas ārpus 30–70 diapazona. Tas pats par sevi nav darījuma signāls.")
with profile:
    st.subheader(item.name)
    if item == WEBN:
        st.markdown(
            f"ISIN: **{ISIN}**. Akumulējošs pasaules akciju ETF. Pārvaldības un citas pastāvīgās izmaksas: **0,07 % gadā**. "
            "Indekss: Solactive GBS Global Markets Large & Mid Cap USD Index. "
            "[Amundi faktu lapa (30.09.2026.)]"
            "(https://www.amundietf.de/pdfDocuments/monthly-factsheet/IE0003XJA0J9/DEU/DEU/RETAIL/ETF/20260930#page=4)")
    else:
        st.write("Šajā versijā pieejami cenu dati un tehniskie rādītāji. Detalizēta fundamentālā analīze vēl nav pievienota.")
    st.markdown(f"[Skatīt kotējuma lapu](https://finance.yahoo.com/quote/{quote(item.symbol, safe='')}/)")
