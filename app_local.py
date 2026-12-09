from datetime import datetime, timezone
from os import getenv
from urllib.parse import quote
from zoneinfo import ZoneInfo
import streamlit as st
from instruments import MIN_QUERY_LENGTH, YAHOO_EXCHANGES, search
from demo import demo_history
from webn import ISIN, market_history, read_csv, technical

DEMO = getenv("ETF_DATA_MODE") != "live"
SEARCH_PAGE_SIZE = 5

st.set_page_config(page_title="Akciju un ETF panelis", layout="centered")
for key, default in {
    "instrument": None, "snapshot": None, "refresh": False,
    "recent_instruments": [], "search_limit": SEARCH_PAGE_SIZE,
}.items():
    st.session_state.setdefault(key, default)

def open_instrument(item):
    other_recent = [recent for recent in st.session_state.recent_instruments if recent.listing_id != item.listing_id]
    st.session_state.recent_instruments = [item, *other_recent[:3]]
    st.session_state.instrument = item
    st.session_state.snapshot = None
    st.session_state.refresh = True
    st.session_state.pop("source", None)
    st.session_state.pop("upload", None)
    st.rerun()

def reset_search_limit():
    st.session_state.search_limit = SEARCH_PAGE_SIZE

def show_more_results():
    st.session_state.search_limit += SEARCH_PAGE_SIZE

def lv(num, suffix=""):
    return "—" if num is None else f"{num:.2f}".replace(".", ",") + suffix

item = st.session_state.instrument
if item is None:
    st.title("Akciju un ETF panelis")
    st.write("Meklē pēc nosaukuma vai biržas simbola.")
    query = st.text_input(
        "Nosaukums vai biržas simbols", placeholder="Piemēram, WEBN, Amundi vai Microsoft",
        max_chars=90, type="search", live="350ms", key="instrument_query", on_change=reset_search_limit,
    ).strip()
    if len(query) >= MIN_QUERY_LENGTH:
        matches = search(query)
        if matches:
            st.subheader("Meklēšanas rezultāti")
            for match in matches[:st.session_state.search_limit]:
                if st.button(match.label, key=f"match:{match.listing_id}", type="tertiary"):
                    open_instrument(match)
            if len(matches) > st.session_state.search_limit:
                st.button("Rādīt nākamos rezultātus", key="more_results", on_click=show_more_results)
        else:
            st.info("Nekas nav atrasts. Pamēģini precīzu biržas simbolu vai īsāku nosaukumu.")
    st.subheader("Nesen skatītie")
    if not st.session_state.recent_instruments:
        st.caption("Vēl nav skatītu instrumentu")
    for recent in st.session_state.recent_instruments:
        if st.button(recent.label, key=f"recent:{recent.listing_id}", type="tertiary"):
            open_instrument(recent)
    st.stop()

st.caption("MĀCĪBU PROTOTIPS  ·  AKCIJAS UN ETF")
if st.button("← Meklēt citu instrumentu"):
    st.session_state.instrument = None
    st.session_state.snapshot = None
    st.rerun()

st.title(item.symbol)
st.markdown(f"**{item.display_name}**")
kind = {"ETF": "ETF", "EQUITY": "Akcija"}.get(item.kind, "Tips neapstiprināts")
st.caption(" · ".join((kind, item.exchange, item.currency or "Valūta neapstiprināta")))
if DEMO:
    source = "Sintētiski dati — nav tirgus cenas" if item.demo else None
elif item.yahoo_symbol and item.currency:
    source = st.radio("Datu avots", ("Yahoo Finance", "CSV fails"), horizontal=True, key="source")
elif item.yahoo_symbol:
    source = "Yahoo Finance"
else:
    source = "CSV fails" if item.currency else None
upload = st.file_uploader(f"{item.symbol} dienas slēgumi {item.currency} (Date,Close)", type="csv", key="upload") if source == "CSV fails" else None
if source and (st.button("Atjaunot", type="primary") or st.session_state.refresh):
    st.session_state.refresh = False
    updated = False
    try:
        with st.spinner("Ielādē datus…"):
            if DEMO:
                close, currency = demo_history(item.yahoo_symbol), item.currency
            elif source == "CSV fails":
                if upload is None:
                    raise ValueError("Vispirms pievieno CSV failu.")
                close, currency = read_csv(upload), item.currency
            else:
                close, currency = market_history(
                    item.yahoo_symbol, item.currency, expected_exchanges=YAHOO_EXCHANGES[item.exchange],
                )
            st.session_state.snapshot = (item.listing_id, close, currency, source, datetime.now(timezone.utc))
            updated = True
    except ValueError as exc:
        st.error(f"Neizdevās atjaunot datus. {str(exc)[:155]}")
    except Exception:
        st.error("Neizdevās saņemt datus no avota. Pamēģini vēlreiz.")
    if st.session_state.snapshot is not None and not updated:
        st.caption("Zemāk paliek iepriekš ielādētais rezultāts.")

snapshot = st.session_state.snapshot
if snapshot and snapshot[0] != item.listing_id:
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
        st.info("Cenu dati nav pieejami")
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
    st.subheader(item.display_name)
    if item.isin == ISIN:
        st.markdown(
            f"ISIN: **{ISIN}**. Akumulējošs pasaules akciju ETF. Pārvaldības un citas pastāvīgās izmaksas: **0,07 % gadā**. "
            "Indekss: Solactive GBS Global Markets Large & Mid Cap USD Index. "
            "[Amundi faktu lapa (30.09.2026.)]"
            "(https://www.amundietf.de/pdfDocuments/monthly-factsheet/IE0003XJA0J9/DEU/DEU/RETAIL/ETF/20260930#page=4)")
    elif item.kind is None:
        st.write("Katalogā pieejams instrumenta nosaukums, simbols un birža.")
    else:
        st.write("Šajā versijā pieejami cenu dati un tehniskie rādītāji. Detalizēta fundamentālā analīze vēl nav pievienota.")
    if item.yahoo_symbol:
        st.markdown(f"[Skatīt kotējuma lapu](https://finance.yahoo.com/quote/{quote(item.yahoo_symbol, safe='')}/)")
