# Akciju un ETF panelis

Python 3.12 + Streamlit. Bez datubāzes, API atslēgām un brokeru integrācijas.
Meklē pēc akcijas vai ETF nosaukuma un biržas simbola. Ieteikumi parādās pēc trim rakstzīmēm. **Nesen skatītie** glabā līdz četriem kotējumiem pašreizējā sesijā.

## Lokāli Windows PowerShell

Atver termināli repozitorija saknē (`app.py`).

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest -v
```

Ja `py` neatrod Python, pārbaudi `python --version` un, ja tā ir versija 3.12, izveido vidi ar `python -m venv .venv`.

### Publiskā kataloga kandidāts

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Atver [publisko katalogu lokāli](http://127.0.0.1:8501). Ieteikumi parādās no trim rakstzīmēm. Vienas vai divu rakstzīmju simboliem, piemēram, `V` un `KO`, nospied **Meklēt precīzu simbolu**. Izvēlies kotējumu un nospied **Atvērt profilu**.

Nasdaq un NYSE standarta simbolus kartē automātiski pēc biržas. Pārbaudītajiem izņēmumiem izmanto atsevišķus kartējumus. Atbalstītajos profilos pogas **Rādīt TradingView grafiku** un **Rādīt tehnisko analīzi** pārlūkā atsevišķi ielādē dienas grafiku un tehnisko kopsavilkumu. Paneļa serveris neielādē cenu sērijas un neaprēķina 0–100 punktus. ASV akciju grafikos TradingView izmanto aizkavētos Cboe One datus. Automātiska kartēšana vienam simbolam negarantē datu pieejamību abos logrīkos. [TradingView Advanced Chart](https://www.tradingview.com/widget-docs/widgets/charts/advanced-chart/) · [TradingView Technical Analysis](https://www.tradingview.com/widget-docs/widgets/symbol-details/technical-analysis/) · [TradingView logrīku tirgu pārklājums](https://www.tradingview.com/widget-docs/markets/north-america/).

WEBN Milānas profilā pieejama biržas saite. TradingView `EURONEXT:WEBN` identificē kā Parīzes kotējumu. [Milānas kotējums Borsa Italiana](https://www.borsaitaliana.it/borsa/etf/scheda/IE0003XJA0J9-ETFP.html?lang=en) · [TradingView EURONEXT:WEBN](https://www.tradingview.com/symbols/EURONEXT-WEBN/).

### Privātā analīze vietējai lietošanai

```powershell
.\.venv\Scripts\python.exe -m streamlit run app_local.py --server.address 127.0.0.1 --server.port 8502
```

Atver [vietējo analīzi](http://127.0.0.1:8502). Pēc kotējuma izvēles analīze rāda grafiku un tehniskos rādītājus, ja ir pieejama cenu vēsture. Serveri aptur ar Ctrl+C. Lai ieslēgtu Yahoo/CSV režīmu šajā lokālajā ieejas failā, pirms palaišanas iestati `$env:ETF_DATA_MODE = 'live'`. Lai atgrieztos demonstrācijas režīmā, izpildi `Remove-Item Env:ETF_DATA_MODE -ErrorAction SilentlyContinue` un palaid `app_local.py` vēlreiz.

## Instrumentu katalogs

[`catalog-2026-12-09.json`](catalog-2026-12-09.json) ir 2026. gada 9. decembrī pārbaudītā 21 kotējuma pamata izlase ar 9 akciju un 12 ETF kotējumiem. Importā saglabā tās ierakstus, tostarp katra kotējuma valūtu un cenu avota kartējumu.

- Akciju simboli un biržas atlasītas no SEC `company_tickers_exchange.json`. Akciju klases pārbaudītas EDGAR iesniegumos. SEC atļauj atkārtoti izmantot tā izveidoto saturu un publiskos EDGAR iesniegumus. [SEC kataloga fails](https://www.sec.gov/files/company_tickers_exchange.json) · [SEC piekļuves vadlīnijas](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) · [SEC atkārtotas izmantošanas nosacījumi](https://www.sec.gov/about/webmaster-frequently-asked-questions).
- Akciju veida pārbaude aptver AAPL, NVDA, MSFT, AMZN, GOOGL, META, KLAC, KO un V. [AAPL](https://www.sec.gov/Archives/edgar/data/70858/000191870426033544/form424b2.htm) · [NVDA](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000038/a2026-annualxreportxwebxfi.pdf#page=121) · [MSFT](https://www.sec.gov/Archives/edgar/data/789019/000119312526323660/msft-20260630.htm) · [AMZN, GOOGL un META](https://www.sec.gov/Archives/edgar/data/1665650/000121390026118328/ea0311941-01_424b2.htm) · [KLAC, KO un V](https://www.sec.gov/Archives/edgar/data/19617/000121390026126815/ea0314567-01_424b2.htm).
- ASV ETF veids un kotējumi pārbaudīti emitentu dokumentos un EDGAR publiskajos iesniegumos. [QQQ](https://www.sec.gov/Archives/edgar/data/1067839/000119312526488043/8df522241e0b31c.htm) · [SPY](https://www.sec.gov/Archives/edgar/data/884394/000119312526480231/d149828dn30d.htm) · [IVV](https://www.sec.gov/Archives/edgar/data/1100663/000119312526318131/R878.htm) · [VTI](https://www.sec.gov/Archives/edgar/data/36405/000003640526000197/f44849d1.htm) · [VOO](https://www.sec.gov/Archives/edgar/data/36405/000110465926102240/tm2620528d8_ncsrs.htm) · [EMB, IEF, LQD un TLT](https://www.sec.gov/Archives/edgar/data/19617/000121390026045234/ea0285802-21_424b2.htm).
- Trīs Amundi kotējumiem izmantoti atsevišķi biržas identifikācijas fakti personīgai vietējai lietošanai. WEBN Xetra/EUR, WEBQ Xetra/USD un WEBN Euronext Milan/EUR ir viena fonda atsevišķi kotējumi. [Amundi faktu lapa, 30.09.2026.](https://www.amundietf.de/pdfDocuments/monthly-factsheet/IE0003XJA0J9/DEU/DEU/RETAIL/ETF/20260930#page=4) · [Milānas biržas kotējums](https://www.borsaitaliana.it/borsa/etf/scheda/IE0003XJA0J9-ETFP.html?lang=en) · [Amundi lietošanas nosacījumi](https://www.amundi.de/institutional/legal-notices-0).

### SEC kataloga imports

No projekta saknes palaid:

```powershell
New-Item -ItemType Directory -Force -Path .\.venv\sec-refresh | Out-Null
.\.venv\Scripts\python.exe -X utf8 .\import_sec_catalog.py --output-dir .\.venv\sec-refresh
```

Komanda nosūta vienu pieprasījumu [SEC `company_tickers_exchange.json`](https://www.sec.gov/files/company_tickers_exchange.json) ar deklarētu `User-Agent`. Ar `$env:SEC_USER_AGENT` vari norādīt projekta nosaukumu un sasniedzamu kontaktadresi atbilstoši [SEC piekļuves vadlīnijām](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data). HTTP atteikuma gadījumā komanda ziņo statusu un neveic atkārtotu pieprasījumu. Lai pārbaudītu iepriekš iegūtu SEC failu bez tīkla, izmanto `--input <fails>` un, ja rezultātu vēlies glabāt atsevišķi, `--output-dir <esoša-mape>`.

Imports sāk ar pamata izlasi, pievieno aktuālā SEC faila Nasdaq un NYSE ierakstus un apvieno tos pēc simbola un biržas. Pārbaudītajam pamata ierakstam ir prioritāte. Rezultāts ir datēts `catalog-YYYY-MM-DD-sec.json`. Pirms atjaunošanas salīdzini kandidātu ar pašreizējo failu, pārbaudi kotējumu skaitu katrā biržā un pamata ierakstu saglabāšanu. Identiska, bojāta vai negaidīti sarukuša kandidāta gadījumā atstāj pašreizējo failu. Pēc servera pārstartēšanas lietotne lasa jaunāko datēto importa failu projekta saknē vai pamata izlasi, ja importa faila nav. Lietotnes startam un meklēšanai SEC tīkla piekļuve nav vajadzīga.

2026. gada 9. decembrī [importētajā katalogā](catalog-2026-12-09-sec.json) pievienoti **7 572 kotējumi**, un katalogā kopā ir **7 593**.

| Birža | Pievienoti | Kopā |
| --- | ---: | ---: |
| Nasdaq | 4 329 | 4 340 |
| NYSE | 3 243 | 3 245 |
| NYSE Arca | 0 | 5 |
| Xetra | 0 | 2 |
| Euronext Milan | 0 | 1 |

SEC dati apstiprina emitenta nosaukuma, simbola un biržas saistību. Jaunajiem ierakstiem instrumenta tips un tirdzniecības valūta paliek neapstiprināti, un panelis tiem nerāda cenu vēsturi. Pārējās SEC biržas un SEC fondu saraksts šajā importā nav iekļauti.

## Privātās analīzes datu režīmi

- Noklusējumā sintētiskas cenas pieejamas WEBN Xetra/EUR un MSFT Nasdaq/USD. Citiem kotējumiem panelis parāda “Cenu dati nav pieejami”.
- Lokālais `ETF_DATA_MODE=live` izmanto Yahoo Finance ar yfinance kotējumiem, kuriem katalogā ir Yahoo simbols. Pirms cenu attēlošanas pārbauda simbolu, biržu un, ja katalogā norādīta, valūtu. Pieejami pēdējā gada dienas slēgumi no iepriekšējām sesijām. CSV ar `Date,Close` var izmantot kotējumiem ar zināmu valūtu.
- SMA 50/200, RSI 14 un 20 sesiju izmaiņa. 0–100 punkti raksturo piecus tehniskos salīdzinājumus, nevis prognozi vai ieguldījumu ieteikumu. Akciju fundamentālie rādītāji vēl nav ieviesti.

## Community Cloud (pēc lokālās pārbaudes)
Publiskā kataloga ieejas fails ir `app.py`, un paredzētā Python versija ir 3.12. `app_local.py` ir paredzēts palaišanai uz `127.0.0.1`. GitHub repozitorija un Streamlit lietotnes privātumu pārbaudi atsevišķi. `.streamlit/config.toml` nesaista Cloud serveri ar localhost. Vietējā palaišanā adresi norāda komandā.
