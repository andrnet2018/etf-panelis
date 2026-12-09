"""Public instrument catalogue and listing profiles."""

from base64 import b64encode
import json

import streamlit as st

from instruments import CATALOG, CATALOG_DATE, MIN_QUERY_LENGTH, Instrument, search, search_exact_symbol, tradingview_symbol

SEARCH_PAGE_SIZE = 5
WEBN_XETRA_URL = "https://live.deutsche-boerse.com/etf/amundi-prime-all-country-world-ucits-etf-acc?mic=XETR"
WEBN_MILAN_URL = "https://www.borsaitaliana.it/borsa/etf/scheda/IE0003XJA0J9-ETFP.html?lang=en"
PRICE_NOTICE = "Panelis neielādē cenu sērijas un neaprēķina 0–100 punktus."
CHART_SETTINGS = {
    "autosize": True, "interval": "D", "timezone": "exchange", "theme": "light", "style": "1",
    "locale": "en", "hide_side_toolbar": True, "allow_symbol_change": False, "calendar": False,
    "support_host": "https://www.tradingview.com",
}
TECHNICAL_SETTINGS = {
    "interval": "1D", "width": "100%", "height": "100%", "displayMode": "single",
    "showIntervalTabs": False, "isTransparent": False, "colorTheme": "light", "locale": "en",
}


def tradingview_frame(widget, symbol_url, settings, *, alt, height):
    html = f"""<!doctype html>
<html lang="lv" style="height:100%">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"></head>
<body style="height:100%;margin:0">
<div class="tradingview-widget-container" style="height:100%;width:100%">
  <div class="tradingview-widget-container__widget" style="height:calc(100% - 32px);width:100%"></div>
  <div class="tradingview-widget-copyright">
    <a href="{symbol_url}" rel="noopener nofollow" target="_blank">Skatīt instrumentu TradingView</a>
    <span class="trademark"> by TradingView</span>
  </div>
  <script type="text/javascript" src="https://s3.tradingview.com/external-embedding/embed-widget-{widget}.js" async>
  {json.dumps(settings)}
  </script>
</div>
</body>
</html>"""
    # Keep TradingView's URL parameters separate from the app's URL.
    src = "data:text/html;base64," + b64encode(html.encode("utf-8")).decode("ascii")
    st.iframe(src, height=height, alt=alt)

st.set_page_config(page_title="Akciju un ETF panelis", layout="centered")
for key, default in {
    "instrument": None, "recent_instruments": [], "search_limit": SEARCH_PAGE_SIZE,
    "show_chart": False, "show_technicals": False, "short_symbol_query": None,
}.items():
    st.session_state.setdefault(key, default)


def open_profile(item: Instrument):
    other_recent = [recent for recent in st.session_state.recent_instruments if recent.listing_id != item.listing_id]
    st.session_state.recent_instruments = [item, *other_recent[:3]]
    st.session_state.instrument = item
    st.session_state.show_chart = False
    st.session_state.show_technicals = False
    st.rerun()


def reset_search():
    st.session_state.search_limit = SEARCH_PAGE_SIZE
    st.session_state.short_symbol_query = None
    st.session_state.pop("profile_listing", None)


def show_more_results():
    st.session_state.search_limit += SEARCH_PAGE_SIZE


def toggle_widget(state_key):
    st.session_state[state_key] = not st.session_state[state_key]


item = st.session_state.instrument
if item is None:
    st.title("Akciju un ETF panelis")
    st.write("Meklē pēc nosaukuma vai biržas simbola.")
    count = f"{len(CATALOG):,}".replace(",", " ")
    st.caption(f"Kataloga datums {CATALOG_DATE} · {count} kotējumi")
    st.caption(PRICE_NOTICE)
    query = st.text_input(
        "Nosaukums vai biržas simbols", placeholder="Piemēram, WEBN, Amundi vai Microsoft",
        max_chars=90, type="search", live="350ms", key="instrument_query", on_change=reset_search,
    ).strip()
    short_query = 0 < len(query) < MIN_QUERY_LENGTH
    if short_query and st.button("Meklēt precīzu simbolu", key="search_exact_symbol"):
        st.session_state.short_symbol_query = query
    submitted_short_query = short_query and st.session_state.short_symbol_query == query
    if len(query) >= MIN_QUERY_LENGTH or submitted_short_query:
        matches = search_exact_symbol(query) if submitted_short_query else search(query)
        if matches:
            selected = st.radio(
                "Meklēšanas rezultāti", matches[:st.session_state.search_limit], index=None,
                format_func=lambda listing: listing.label, key="profile_listing",
            )
            if st.button("Atvērt profilu", key="open_profile", type="primary", disabled=selected is None) and selected is not None:
                open_profile(selected)
            if len(matches) > st.session_state.search_limit:
                st.button("Rādīt nākamos rezultātus", key="more_results", on_click=show_more_results)
        else:
            st.info("Nekas nav atrasts. Pamēģini precīzu biržas simbolu vai īsāku nosaukumu.")
    st.subheader("Nesen skatītie")
    if not st.session_state.recent_instruments:
        st.caption("Vēl nav skatītu instrumentu")
    for recent in st.session_state.recent_instruments:
        if st.button(recent.label, key=f"recent:{recent.listing_id}", type="tertiary", wrap=True):
            open_profile(recent)
    st.stop()

if st.button("← Meklēt citu instrumentu", key="back_to_search"):
    st.session_state.instrument = None
    st.rerun()

st.title(item.display_name)
kind = {"ETF": "ETF", "EQUITY": "Akcija"}.get(item.kind, "Tips neapstiprināts")
st.caption(" · ".join((item.symbol, item.exchange, item.currency or "Valūta neapstiprināta", kind)))
if item.isin:
    st.text(f"ISIN {item.isin}")
st.caption(PRICE_NOTICE)
tv_symbol = tradingview_symbol(item)
if tv_symbol == "XETR:WEBN":
    st.link_button("Skatīt WEBN kotējumu Xetra", WEBN_XETRA_URL)
if (item.symbol, item.exchange, item.currency, item.isin) == ("WEBN", "Euronext Milan", "EUR", "IE0003XJA0J9"):
    st.caption("TradingView logrīks šim Milānas kotējumam nav pieejams.")
    st.link_button("Skatīt WEBN kotējumu Milānā", WEBN_MILAN_URL)
if tv_symbol:
    symbol_url = f"https://www.tradingview.com/symbols/{tv_symbol.replace(':', '-')}/"
    st.link_button("Skatīt instrumentu TradingView", symbol_url)
    st.caption("Ja logrīks neparāda datus, pārbaudi kotējumu TradingView saitē.")
    with st.container():
        chart_action = "Paslēpt" if st.session_state.show_chart else "Rādīt"
        st.button(f"{chart_action} TradingView grafiku", key="load_chart", on_click=toggle_widget, args=("show_chart",))
        technicals_action = "Paslēpt" if st.session_state.show_technicals else "Rādīt"
        st.button(f"{technicals_action} tehnisko analīzi", key="load_technicals", on_click=toggle_widget, args=("show_technicals",))
    with st.container():
        if st.session_state.show_chart:
            st.caption("Grafiku nodrošina TradingView. Dati var būt aizkavēti.")
            if item.exchange in ("Nasdaq", "NYSE"):
                st.caption("ASV akciju grafika dati ir no Cboe One.")
            tradingview_frame("advanced-chart", symbol_url, {**CHART_SETTINGS, "symbol": tv_symbol},
                              height=480, alt=f"{tv_symbol} dienas cenu vēsture")
    with st.container():
        if st.session_state.show_technicals:
            st.caption("TradingView tehniskais vērtējums, nevis ieguldījumu ieteikums")
            tradingview_frame("technical-analysis", symbol_url, {**TECHNICAL_SETTINGS, "symbol": tv_symbol},
                              height=440, alt=f"{tv_symbol} dienas tehniskās analīzes kopsavilkums")
