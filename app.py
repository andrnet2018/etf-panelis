"""Public instrument catalogue and listing profiles."""

from base64 import b64encode

import streamlit as st

from instruments import CATALOG, CATALOG_DATE, MIN_QUERY_LENGTH, Instrument, search

SEARCH_PAGE_SIZE = 5
WEBN_XETRA_URL = "https://live.deutsche-boerse.com/etf/amundi-prime-all-country-world-ucits-etf-acc?mic=XETR"
PRICE_NOTICE = "Panelis neielādē cenu sērijas un neaprēķina 0–100 punktus."
WEBN_TRADINGVIEW_HTML = """<!doctype html>
<html lang="lv" style="height:100%">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"></head>
<body style="height:100%;margin:0">
<div class="tradingview-widget-container" style="height:100%;width:100%">
  <div class="tradingview-widget-container__widget" style="height:calc(100% - 32px);width:100%"></div>
  <div class="tradingview-widget-copyright">
    <a href="https://www.tradingview.com/symbols/XETR-WEBN/" rel="noopener nofollow" target="_blank">WEBN chart</a>
    <span class="trademark"> by TradingView</span>
  </div>
  <script type="text/javascript" src="https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js" async>
  {
    "autosize": true,
    "symbol": "XETR:WEBN",
    "interval": "D",
    "timezone": "exchange",
    "theme": "light",
    "style": "1",
    "locale": "en",
    "hide_side_toolbar": true,
    "allow_symbol_change": false,
    "calendar": false,
    "support_host": "https://www.tradingview.com"
  }
  </script>
</div>
</body>
</html>"""

st.set_page_config(page_title="Akciju un ETF panelis", layout="centered")
for key, default in {
    "instrument": None, "recent_instruments": [], "search_limit": SEARCH_PAGE_SIZE, "show_webn_chart": False,
}.items():
    st.session_state.setdefault(key, default)


def open_profile(item: Instrument):
    other_recent = [recent for recent in st.session_state.recent_instruments if recent.listing_id != item.listing_id]
    st.session_state.recent_instruments = [item, *other_recent[:3]]
    st.session_state.instrument = item
    st.session_state.show_webn_chart = False
    st.rerun()


def reset_search():
    st.session_state.search_limit = SEARCH_PAGE_SIZE
    st.session_state.pop("profile_listing", None)


def show_more_results():
    st.session_state.search_limit += SEARCH_PAGE_SIZE


def show_webn_chart():
    st.session_state.show_webn_chart = True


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
    if len(query) >= MIN_QUERY_LENGTH:
        matches = search(query)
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
if (item.symbol, item.exchange, item.currency, item.isin) == ("WEBN", "Xetra", "EUR", "IE0003XJA0J9"):
    st.link_button("Skatīt WEBN kotējumu Xetra", WEBN_XETRA_URL)
    st.caption("Grafiku nodrošina TradingView. Dati var būt aizkavēti.")
    if st.session_state.show_webn_chart:
        # A separate document keeps the widget away from the app's URL parameters, including tvwidgetsymbol.
        chart_url = "data:text/html;base64," + b64encode(WEBN_TRADINGVIEW_HTML.encode("utf-8")).decode("ascii")
        st.iframe(chart_url, height=480, alt="WEBN Xetra/EUR dienas cenu vēsture")
    else:
        st.button("Rādīt TradingView grafiku", key="load_webn_chart", on_click=show_webn_chart)
