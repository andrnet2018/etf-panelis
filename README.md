# Akciju un ETF panelis

Python 3.12 + Streamlit. Bez datubāzes, API atslēgām un brokeru integrācijas.
Sākumā meklē pēc akcijas vai ETF nosaukuma/simbola. Pēc izvēles parādās grafiks, tehniskā analīze un instrumenta profils. Poga **Atjaunot** atkārtoti ielādē datus.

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

## Datu režīmi
- Noklusējumā ir **sintētiski** WEBN/MSFT piemēri un to vietēja meklēšana; netiek prasīti Yahoo dati.
- Lokālais `ETF_DATA_MODE=live` izmanto Yahoo Finance ar yfinance: personīgai mācību lietošanai, ne reāllaikā. Pēdējā gada dienas slēgumi, beidzot ar iepriekšējām sesijām. CSV ar `Date,Close` ir pieejams WEBN.DE EUR un MSFT USD.
- SMA 50/200, RSI 14 un 20 sesiju izmaiņa. 0–100 punkti raksturo piecus tehniskos salīdzinājumus, nevis prognozi vai ieguldījumu ieteikumu. Akciju fundamentālie rādītāji vēl nav ieviesti.

## Community Cloud (pēc lokālās pārbaudes)
Izmanto privātu GitHub repozitoriju, pārbaudīto `main`, ieejas failu `app.py` un Python 3.12. Community Cloud veikto izvietošanu pārbaudi ar WEBN un MSFT. Nekonfigurē `ETF_DATA_MODE=live` vai slepenos mainīgos. GitHub repozitorija un Streamlit lietotnes privātumu pārbaudi atsevišķi. `.streamlit/config.toml` nesaista Cloud serveri ar localhost; vietējā palaišanā adresi norāda komandā.
