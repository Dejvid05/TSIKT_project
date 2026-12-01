# Moje financie

Semestrálny projekt pre predmet **Tvorba softvéru v IKT**. Aplikácia slúži na evidenciu osobných a zdieľaných finančných účtov, príjmov, bežných výdavkov a investičných vkladov. Používateľ môže transakcie zadávať ručne, importovať ich z CSV a sledovať tabuľky a grafy.

Tím: **David (Dejvid05)** – klient a používateľské rozhranie; **Boris (BorisSevcik)** – server, databáza a API. Rozdelenie práce je viditeľné v histórii commitov. Integráciu a kontrolu aplikácie sme riešili postupne v spoločnom repozitári.

Všetky dodané finančné údaje sú syntetické. Investície predstavujú vložené peniaze; aplikácia nepočíta trhovú hodnotu ani výnosnosť a nevykonáva bankové platby.

## Spustenie na Windows

Potrebujete **64-bit Python 3.13**, Git alebo GitHub Desktop a prístup k tomuto repozitáru. Repozitár môžete naklonovať cez GitHub Desktop. Alternatíva v PowerShelli:

```powershell
git clone https://github.com/Dejvid05/TSIKT_project.git
Set-Location .\TSIKT_project\projekt
```

Ak už máte repozitár stiahnutý, prejdite do jeho podpriečinka **projekt**. Všetky nasledujúce príkazy spúšťajte odtiaľ.

Vytvorte virtuálne prostredie a nainštalujte závislosti:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**Terminál 1 – server:**

```powershell
.\.venv\Scripts\python.exe -m uvicorn server.api:app --reload
```

**Terminál 2 – klient:** Otvorte ďalší terminál a tiež v ňom prejdite do podpriečinka `projekt`.

```powershell
.\.venv\Scripts\python.exe -m streamlit run klient/app.py
```

Otvorte [aplikáciu](http://127.0.0.1:8501) a [dokumentáciu API](http://127.0.0.1:8000/docs). Oba terminály musia zostať spustené. Na ukončenie použite `Ctrl+C`.

Server pri prvom spustení vytvorí databázu `runtime/bank.duckdb` a kategórie. Pri novom spustení použije existujúcu databázu, takže účty a transakcie zostanú uložené. Server používame s jedným workerom. Virtuálne prostredie a databáza nepatria do Gitu.

Voliteľné premenné prostredia:

| Premenná | Účel | Predvolená hodnota |
|---|---|---|
| `API_BASE_URL` | Adresa API používaná klientom | `http://127.0.0.1:8000` |
| `DB_PATH` | Cesta k serverovej databáze | `projekt/runtime/bank.duckdb` vzhľadom na koreň repozitára |

## Používanie aplikácie a ukážkových dát

1. V aplikácii otvorte **Registrácia** a vytvorte používateľa. Heslo musí mať aspoň 8 znakov a najviac 72 bajtov v UTF-8. Potom sa prihláste.
2. V **Účty a zdieľanie** vytvorte účet s názvom a počiatočným zostatkom. Zakladateľ je jeho správcom.
3. V bočnom paneli vyberte účet. V **Import CSV** nahrajte príslušný súbor a stlačte **Importovať transakcie**.
4. V **Prehľade** nastavte obdobie. Zobrazia sa súhrny, mesačné príjmy a výdavky, výdavky podľa kategórií, vývoj zostatku a súčet investičných vkladov.
5. V **Transakciách** môžete filtrovať obdobie, typ, kategóriu a text v popise. Správca môže záznamy pridávať, upravovať a po potvrdení mazať. Sumu vo formulári zadáva kladne; aplikácia použije znamienko podľa typu.
6. V **Účty a zdieľanie** môže správca pridať už registrovaného používateľa podľa e-mailu ako člena na čítanie alebo mu prístup odobrať.
7. Používateľ sa odhlási tlačidlom v bočnom paneli.

Nový používateľ nemá automatický prístup k cudzím účtom. Rola platí na konkrétnom účte: používateľ môže byť správcom vlastného účtu a členom iného. Člen pri zdieľanom účte nemôže meniť transakcie, importovať CSV ani spravovať zdieľanie.

Pri skúšaní zdieľania musia obaja používatelia komunikovať s **tým istým API a databázou**. Možno použiť dve relácie prehliadača, napríklad bežné a súkromné okno. Samostatne spustené aplikácie na dvoch počítačoch s predvolenou adresou `localhost` majú samostatné databázy.

### Hotové CSV súbory

Dáta sú už vopred pripravené v priečinku [data](data). Aplikácia ich pri spustení negeneruje ani automaticky neimportuje. Každý hlavný CSV súbor importujte do samostatného účtu:

| Súbor | Počet transakcií | Odporúčaný účet | Počiatočný zostatok |
|---|---:|---|---:|
| [osobny_ucet.csv](data/osobny_ucet.csv) | 360 | Osobný účet | 1 000,00 € |
| [domacnost.csv](data/domacnost.csv) | 240 | Domácnosť | 500,00 € |
| [sukromny_ucet.csv](data/sukromny_ucet.csv) | 180 | Súkromný účet | 300,00 € |

Tieto súbory obsahujú spolu **780 transakcií** za obdobie **01.01.2026 – 17.11.2026**, vrátane pravidelných investičných vkladov. Na presné porovnanie súhrnov vyberte v Prehľade celé toto obdobie.

Na novom osobnom účte s počiatočným zostatkom 1 000,00 € a iba súborom `osobny_ucet.csv` majú byť príjmy **21 859,54 €**, bežné výdavky **18 791,13 €**, investované **1 338,91 €**, zostáva **1 729,50 €** a konečný zostatok **2 729,50 €**.

Ďalšie súbory: [sablona.csv](data/sablona.csv) – 3 vzorové transakcie; [kontrolny_priklad.csv](data/kontrolny_priklad.csv) – 8 transakcií s jednoducho overiteľnými výsledkami; [chybne_transakcie.csv](data/chybne_transakcie.csv) – na čistom účte 3 prijaté a 7 odmietnutých riadkov.

Počiatočný zostatok je stav pred všetkými evidovanými transakciami. **Zostáva za obdobie = príjmy − bežné výdavky − investované.** Konečný zostatok zahŕňa počiatočný stav aj všetky pohyby do konca vybraného obdobia vrátane skoršej histórie.

## Architektúra

```mermaid
flowchart LR
    U[Používateľ] --> K[Streamlit klient]
    K -->|HTTP a JSON, Bearer token| A[FastAPI a Pydantic]
    A --> O[Kontrola prihlásenia a oprávnení]
    O --> L[Operácie a SQL analytika]
    L --> D[(DuckDB)]
```

Klient získava a mení dáta výhradne cez API. Súbor databázy otvára iba server. Pydantic validuje vstupy a server kontroluje členstvo aj rolu pri každom prístupe k účtu. Hodnoty vo všetkých SQL dotazoch sa odovzdávajú cez parametre `?`.

Heslá sú uložené ako bcrypt hash. Server po prihlásení vydá náhodný token s platnosťou 24 hodín; v databáze je uložený iba jeho SHA-256 hash. Klient token posiela v hlavičke `Authorization: Bearer ...`. Odhlásenie pri dostupnom API zneplatní token a vymaže miestnu reláciu; miestne odhlásenie funguje aj pri výpadku API.

Peniaze sa počítajú pomocou `Decimal` a databázového typu `DECIMAL(14,2)`. V API odpovediach sú sumy reťazce s desatinnou bodkou. Na číselné hodnoty pre grafy sa prevádzajú až pri vykreslení.

### Štruktúra projektu

```text
projekt/
├── server/
│   ├── api.py          # Endpointy a vytvorenie FastAPI aplikácie
│   ├── db.py           # Spojenia a databázové transakcie
│   ├── schema.sql      # Šesť databázových tabuliek
│   ├── modely.py       # Pydantic modely
│   ├── auth.py         # Heslá a prihlasovacie tokeny
│   ├── opravnenia.py   # Prístup ku konkrétnemu účtu
│   ├── ucty.py         # Účty, kategórie a členstvo
│   ├── transakcie.py   # CRUD a filtrovanie transakcií
│   ├── import_csv.py   # Validovaný CSV import
│   └── analytika.py    # SQL súhrny a údaje pre grafy
├── klient/
│   ├── app.py          # Navigácia a relácia používateľa
│   ├── api_client.py   # HTTP komunikácia a chyby API
│   ├── common.py      # Spoločné pomocné funkcie
│   └── views/         # Prihlásenie, prehľad, transakcie, import, účty
├── data/              # Hotové syntetické CSV
├── tests/             # Serverové testy
├── .streamlit/        # Tmavá téma
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## Databáza a ER diagram

```mermaid
erDiagram
    USERS ||--o{ ACCOUNT_MEMBERS : ma
    ACCOUNTS ||--|{ ACCOUNT_MEMBERS : zdiela
    ACCOUNTS ||--o{ TRANSACTIONS : obsahuje
    CATEGORIES ||--o{ TRANSACTIONS : zaraduje
    USERS ||--o{ TRANSACTIONS : vytvoril
    USERS ||--o{ AUTH_TOKENS : prihlasenie
    USERS {
        UUID id PK
        VARCHAR email UK
        VARCHAR name
        VARCHAR password_hash
    }
    ACCOUNTS {
        UUID id PK
        VARCHAR name
        DECIMAL opening_balance
    }
    ACCOUNT_MEMBERS {
        UUID account_id PK,FK
        UUID user_id PK,FK
        VARCHAR role
    }
    CATEGORIES {
        UUID id PK
        VARCHAR code UK
        VARCHAR kind
    }
    TRANSACTIONS {
        UUID id PK
        UUID account_id FK
        UUID category_id FK
        DATE date
        DECIMAL amount
        VARCHAR description
        VARCHAR external_id
        UUID created_by FK
    }
    AUTH_TOKENS {
        VARCHAR token_hash PK
        UUID user_id FK
        TIMESTAMPTZ expires_at
    }
```

M:N väzbu používateľov a účtov tvorí spojovacia tabuľka `account_members` so zloženým primárnym kľúčom `(account_id, user_id)` a rolou `admin` alebo `member`. Jeden používateľ môže mať viac účtov a jeden účet viac používateľov. Úplná schéma je v [server/schema.sql](server/schema.sql).

## Import CSV

Formát: UTF-8, prípadne s BOM; oddeľovač `;`; dátum `YYYY-MM-DD`; desatinná bodka a najviac dve desatinné miesta.

```csv
date;amount;category;description;external_id
2026-11-01;1500.00;mzda;Ukážková mzda;DEMO-001
2026-11-03;-45.20;potraviny;Ukážkový nákup;DEMO-002
2026-11-10;-100.00;investicie;Mesačný investičný vklad;DEMO-003
```

Kódy príjmov: `mzda`, `iny_prijem`. Bežné výdavky: `byvanie`, `potraviny`, `doprava`, `volny_cas`, `ine_vydavky`. Investičné vklady: `investicie`. Príjem má kladnú sumu; výdavok a investícia zápornú. Nulová suma nie je platná.

Server prijme najviac **2 MiB a 5 000 dátových riadkov**. Každý riadok validuje; chybný neuloží a vráti číslo riadka, pole a dôvod odmietnutia. Platné riadky uloží v jednej databázovej transakcii. Pri neočakávanej chybe zápisu sa celá táto transakcia vráti späť. Chybná štruktúra súboru alebo prekročený limit odmietne celý import.

`external_id` musí byť pri importe vyplnené a jedinečné v rámci účtu. Opakované nahratie súboru nevytvorí duplicitné transakcie; už existujúce riadky sa vrátia ako odmietnuté. Vytvorenie účtu ani nahratie CSV do výberového poľa samo osebe import nevykoná; používateľ musí stlačiť tlačidlo importu.

## Analytické otázky a odpovede

Výpočty sú v [server/analytika.py](server/analytika.py). Používajú SQL agregácie a priebežný súčet. Údaje zobrazuje obrazovka Prehľad. Filtre tabuľky transakcií sú samostatné; analytika používa obdobie vybrané v Prehľade.

Nasledujúce odpovede sa dajú zopakovať na **novom účte s počiatočným zostatkom 100 €**, po importe iba `kontrolny_priklad.csv`, pre obdobie **01.10.2026 – 30.11.2026**:

| Otázka | Výpočet a odpoveď |
|---|---|
| Aké sú mesačné príjmy, výdavky a investície? | SQL zoskupí pohyby podľa mesiaca a typu kategórie. Október: príjmy 1 000 €, výdavky 250 €, investície 100 €, zostáva 650 €. November: príjmy 500 €, výdavky 125 €, investície 50 €, zostáva 325 €. |
| Na ktoré bežné kategórie míňame najviac? | Súčet výdavkov podľa kategórie: bývanie 300 €, potraviny 75 €. Investície sú oddelené od bežných výdavkov. |
| Ako sa vyvíja zostatok účtu? | Počiatočný stav plus priebežný súčet pohybov: ku koncu októbra 750 €, ku koncu novembra 1 075 €. Pri výbere iba novembra sa zahrnú aj staršie pohyby. |
| Ako rastie celková vložená suma do investícií? | Októbrový vklad 100 € a novembrový 50 € dávajú kumulatívne 150 €. Graf zachová aj vklady pred začiatkom vybraného obdobia. |

Kontrolný súhrn za obe mesiace: príjmy **1 500 €**, bežné výdavky **375 €**, investované **150 €**, zostáva **975 €**, konečný zostatok **1 075 €**. Analytika umožňuje obdobie najviac 3 660 dní.

## REST API

Úplný kontrakt a interaktívne skúšanie sú v [Swagger UI na /docs](http://127.0.0.1:8000/docs). Po `POST /auth/login` skopírujte hodnotu `access_token` do poľa **Authorize**. Chránené endpointy vyžadujú Bearer token.

| Metóda | Cesta | Účel |
|---|---|---|
| POST | `/auth/register` | Registrácia |
| POST | `/auth/login` | Prihlásenie a token |
| POST | `/auth/logout` | Zneplatnenie tokenu |
| GET | `/auth/me` | Prihlásený používateľ |
| GET / POST | `/accounts` | Dostupné účty / vytvorenie účtu |
| GET / PUT | `/accounts/{id}` | Detail / úprava účtu |
| GET / POST | `/accounts/{id}/members` | Členovia / pridanie člena |
| DELETE | `/accounts/{id}/members/{member_id}` | Odobratie prístupu |
| GET | `/categories` | Kategórie |
| GET / POST | `/accounts/{id}/transactions` | Filtrovaný zoznam / vytvorenie transakcie |
| GET / PUT / DELETE | `/accounts/{id}/transactions/{transaction_id}` | Detail / úprava / zmazanie transakcie |
| POST | `/accounts/{id}/import/csv` | Nahratie súboru v poli `file` |
| GET | `/accounts/{id}/analytics` | Súhrny a údaje pre grafy |

Zoznam transakcií podporuje `date_from`, `date_to`, `category_id`, `kind`, `q`, `limit` a `offset`. Typy sú `income`, `expense`, `investment`. Predvolené stránkovanie je 50 záznamov, maximum je 200. Odpoveď obsahuje `items`, `total`, `limit`, `offset`.

Chybové odpovede: **401** – chýbajúci, neplatný alebo expirovaný token; **403** – člen nemá právo zapisovať; **404** – záznam neexistuje alebo k nemu používateľ nemá prístup; **422** – neplatné údaje; **409** – duplicita; **413** – prekročený limit importu. Úspešné vytvorenie vracia 201, odhlásenie a zmazanie 204. Výsledok importu obsahuje `total_rows`, `imported`, `rejected` a `errors`.

## Testy a ručná kontrola

Z priečinka `projekt` nainštalujte aj vývojové závislosti a spustite testy:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

V repozitári sú serverové testy registrácie, hashovania hesiel a tokenov, rolí a izolácie účtov, CRUD, filtrov, peňažných hodnôt, CSV validácie, duplicít, rollbacku a analytických výsledkov. Testy používajú dočasné databázy. Znížená náročnosť bcrypt sa používa iba v testoch, nie pri bežnom spustení aplikácie.

Ručná kontrola rozhrania: registrácia a prihlásenie; vytvorenie účtu; import CSV a grafy; pridanie, úprava a zmazanie transakcie; filtrovanie; zdieľanie iba na čítanie; odobratie prístupu; odhlásenie; zachovanie dát po reštarte. Na kontrolu neplatných riadkov slúži `chybne_transakcie.csv` na samostatnom čistom účte.

## Snímky obrazovky

Snímky zachytávajú túto verziu aplikácie v tmavej téme nad syntetickými CSV v samostatnej ukážkovej databáze. Vytvorené boli s pomocou AI pri kontrole používateľského rozhrania.

### Finančný prehľad

Osobný účet s počiatočným zostatkom 1 000 € a údajmi za celé obdobie 01.01.2026 – 17.11.2026:

![Finančný prehľad a súhrny](docs/screenshots/01-prehlad.jpg)

Mesačné príjmy, bežné výdavky a investície spolu s rozdelením výdavkov podľa kategórií:

![Mesačný prehľad a výdavky podľa kategórií](docs/screenshots/04-grafy.jpg)

### Transakcie a filtrovanie

Výber kategórie Doprava v tabuľke transakcií:

![Filtrovanie transakcií podľa kategórie Doprava](docs/screenshots/02-transakcie.jpg)

### Validovaný import CSV

Import súboru `chybne_transakcie.csv` do samostatného čistého účtu: 10 riadkov, 3 uložené a 7 odmietnutých s dôvodom chyby.

![Výsledok importu a chyby jednotlivých riadkov](docs/screenshots/03-import.jpg)

## Práca s AI a rozdelenie práce

Pri práci sme použili **OpenAI Codex** na návrh štruktúry, prípravu kódu klienta aj servera, testov, syntetických CSV a dokumentácie. AI nám pomáhala aj s chybami pri spúšťaní, virtuálnym prostredím a postupom práce s Gitom. Použitie AI sa týkalo podstatnej časti implementácie.

David postupne preberal a commitoval klienta: HTTP komunikáciu, prihlasovanie, prehľad s grafmi, transakcie, import, účty a navigáciu. Boris preberal a commitoval databázu, modely, autentifikáciu, serverové endpointy a testy. Hotové časti sme spojili cez pull requesty. Dodatočne sme s pomocou AI nastavili tmavý vzhľad, zvolili používanie vopred pripravených CSV a odstránili Python cache zo sledovania Gitom.

### Čo sme sa naučili

Najväčším prínosom pre nás oboch bola práca s Gitom a GitHubom. Naučili sme sa, čo predstavuje commit, ako pracovať s vetvami, odosielať a sťahovať zmeny a spájať prácu cez pull request a merge. Lepšie rozumieme aj tomu, prečo vznikajú konflikty medzi vetvami a ako sa riešia.

Získali sme skúsenosti s prácou vo VS Code, orientáciou v štruktúre projektu, používaním terminálu, virtuálnym prostredím a spúšťaním klienta aj servera. Porozumeli sme významu prihlasovacieho tokenu a tomu, ako klient posiela API požiadavky a spracúva odpovede servera. Projekt nám pomohol pochopiť spoluprácu viacerých častí aplikácie aj tímovú prácu nad spoločným kódom.

