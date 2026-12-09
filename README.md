# Akciju un ETF panelis

Python 3.12 + Streamlit. Bez datubāzes, API atslēgām un brokeru integrācijas.
Meklē pēc akcijas vai ETF nosaukuma un biržas simbola. Ieteikumi parādās pēc trim rakstzīmēm. Izvēloties kotējumu, atveras analīze un instrumenta profils. Ja kotējumam ir pieejama cenu vēsture, panelis rāda grafiku un tehniskos rādītājus. **Nesen skatītie** glabā līdz četriem kotējumiem pašreizējā sesijā.

## Lokāli Windows PowerShell

Atver termināli repozitorija saknē (`app.py`).

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Ja `py` neatrod Python, pārbaudi `python --version` un, ja tā ir versija 3.12, izveido vidi ar `python -m venv .venv`.

Atver http://127.0.0.1:8501. Serveri aptur ar Ctrl+C. Lai atsevišķi ieslēgtu lokālo Yahoo/CSV režīmu, pirms palaišanas iestati `$env:ETF_DATA_MODE = 'live'`. Lai atgrieztos demonstrācijas režīmā, izpildi `Remove-Item Env:ETF_DATA_MODE -ErrorAction SilentlyContinue` un palaid serveri vēlreiz.

## Instrumentu katalogs

[`catalog-2026-12-09.json`](catalog-2026-12-09.json) ir 2026. gada 9. decembrī pārbaudīta izlase ar **21 kotējumu piecās biržās**. Tajā ir 9 akciju un 12 ETF kotējumi. Tirgu sadalījums ir 11 Nasdaq, 2 NYSE, 5 NYSE Arca, 2 Xetra un 1 Euronext Milan. Biržas simbols, birža un tirdzniecības valūta identificē kotējumu. Lauks `currency` ir aizpildīts tikai tad, ja valūta pārbaudīta konkrētajam kotējumam.

- Akciju simboli un biržas atlasītas no SEC `company_tickers_exchange.json`. Akciju klases pārbaudītas EDGAR iesniegumos. SEC atļauj atkārtoti izmantot tā izveidoto saturu un publiskos EDGAR iesniegumus. [SEC kataloga fails](https://www.sec.gov/files/company_tickers_exchange.json) · [SEC piekļuves vadlīnijas](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) · [SEC atkārtotas izmantošanas nosacījumi](https://www.sec.gov/about/webmaster-frequently-asked-questions).
- Akciju veida pārbaude aptver AAPL, NVDA, MSFT, AMZN, GOOGL, META, KLAC, KO un V. [AAPL](https://www.sec.gov/Archives/edgar/data/70858/000191870426033544/form424b2.htm) · [NVDA](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000038/a2026-annualxreportxwebxfi.pdf#page=121) · [MSFT](https://www.sec.gov/Archives/edgar/data/789019/000119312526323660/msft-20260630.htm) · [AMZN, GOOGL un META](https://www.sec.gov/Archives/edgar/data/1665650/000121390026118328/ea0311941-01_424b2.htm) · [KLAC, KO un V](https://www.sec.gov/Archives/edgar/data/19617/000121390026126815/ea0314567-01_424b2.htm).
- ASV ETF veids un kotējumi pārbaudīti emitentu dokumentos un EDGAR publiskajos iesniegumos. [QQQ](https://www.sec.gov/Archives/edgar/data/1067839/000119312526488043/8df522241e0b31c.htm) · [SPY](https://www.sec.gov/Archives/edgar/data/884394/000119312526480231/d149828dn30d.htm) · [IVV](https://www.sec.gov/Archives/edgar/data/1100663/000119312526318131/R878.htm) · [VTI](https://www.sec.gov/Archives/edgar/data/36405/000003640526000197/f44849d1.htm) · [VOO](https://www.sec.gov/Archives/edgar/data/36405/000110465926102240/tm2620528d8_ncsrs.htm) · [EMB, IEF, LQD un TLT](https://www.sec.gov/Archives/edgar/data/19617/000121390026045234/ea0285802-21_424b2.htm).
- Trīs Amundi kotējumiem izmantoti atsevišķi biržas identifikācijas fakti personīgai vietējai lietošanai. WEBN Xetra/EUR, WEBQ Xetra/USD un WEBN Euronext Milan/EUR ir viena fonda atsevišķi kotējumi. [Amundi faktu lapa, 30.09.2026.](https://www.amundietf.de/pdfDocuments/monthly-factsheet/IE0003XJA0J9/DEU/DEU/RETAIL/ETF/20260930#page=4) · [Milānas biržas kotējums](https://www.borsaitaliana.it/borsa/etf/scheda/IE0003XJA0J9-ETFP.html?lang=en) · [Amundi lietošanas nosacījumi](https://www.amundi.de/institutional/legal-notices-0).

Pārējais SEC saraksts, fondu saraksts un plašāks Eiropas segums vēl nav klasificēti un pārbaudīti. Katalogu atjauno manuāli. Meklēšana izmanto tikai lokālo failu abos datu režīmos.

## Datu režīmi

- Noklusējumā sintētiskas cenas pieejamas WEBN Xetra/EUR un MSFT Nasdaq/USD. Citiem kotējumiem panelis parāda “Cenu dati nav pieejami”.
- Lokālais `ETF_DATA_MODE=live` izmanto Yahoo Finance ar yfinance kotējumiem, kuriem katalogā ir Yahoo simbols. Pirms cenu attēlošanas pārbauda simbolu, biržu un, ja katalogā norādīta, valūtu. Pieejami pēdējā gada dienas slēgumi no iepriekšējām sesijām. CSV ar `Date,Close` var izmantot kotējumiem ar zināmu valūtu.
- SMA 50/200, RSI 14 un 20 sesiju izmaiņa. 0–100 punkti raksturo piecus tehniskos salīdzinājumus, nevis prognozi vai ieguldījumu ieteikumu. Akciju fundamentālie rādītāji vēl nav ieviesti.

## Community Cloud (pēc lokālās pārbaudes)
Izmanto privātu GitHub repozitoriju, pārbaudīto `main`, ieejas failu `app.py` un Python 3.12. Community Cloud veikto izvietošanu pārbaudi ar WEBN un MSFT. Nekonfigurē `ETF_DATA_MODE=live` vai slepenos mainīgos. GitHub repozitorija un Streamlit lietotnes privātumu pārbaudi atsevišķi. `.streamlit/config.toml` nesaista Cloud serveri ar localhost; vietējā palaišanā adresi norāda komandā.
