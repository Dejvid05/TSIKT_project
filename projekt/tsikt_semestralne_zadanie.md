# **Tvorba softvéru v IKT - semestrálne zadanie** 

Fridrich a Claude Opus 5.5 

- **E-mail:** jan.fridrich@stuba.sk 

- **Vedúci cvičení:** Ing. Ján Fridrich 

## **Dátová webová aplikácia** 

#### **Maximálne 20 bodov** 

- individuálne alebo v dvojici 

- termín odovzdania: do 2.12.2026 

- termín prezentácie: 2.12. a 9.12. 

Nahlásenie dvojíc a témy - cvičenie 28.10. 

### **Cieľ** 

Navrhnete a naprogramujete webovú aplikáciu, ktorá ukladá dáta, sprístupňuje ich cez REST API a zobrazuje ich používateľom v prehľadnom rozhraní s grafmi. Aplikácia má viacerých používateľov s prihlasovaním a rolami. 

### **Témy** 

Vyberte si jednu: 

1. **Meteostanica:** stanice, merania, import nameraných dát, prehľady počasia. 2. **Osobné financie:** účty, transakcie, kategórie, import bankového výpisu (CSV), mesačné prehľady. 

3. **Športový denník:** aktivity, tréningové skupiny, import z CSV/GPX, vývoj výkonu. 

1 

4. **Študijná skupina:** skupiny, úlohy so stavom (OPEN / IN PROGRESS / DONE), štatistiky splnených úloh. 

5. **Vlastná téma:** (napr. RIPE atlas, …) len po schválení cvičiacim, najneskôr do 28.10. 

### **Architektúra** 



<!-- Start of picture text -->
Streamlit <—HTTP/JSON FastAPI + Pydantic DuckDBoe<br>+ token databaza<br><!-- End of picture text -->

|Vrstva|Technológia|Úloha|
|---|---|---|
|Prezentačná|**Streamlit**|prihlásenie, formuláre, tabuľky, grafy; s dátami<br>pracuje **iba cez API**|
|Biznis|**FastAPI** + **Pydantic**|endpointy, validácia vstupov, kontrola prihlásenia a<br>oprávnení|
|Dátová|**DuckDB**|tabuľky a SQL dotazy; súbor `.duckdb` otvára **iba**<br>**server**|
|Analytika|SQL (DuckDB)<br>a/alebo **pandas**|agregácie a prehľady pre grafy|



### **Povinné požiadavky** 

#### **1. Dáta a databáza** 

- Aspoň **3 tabuľky** , medzi nimi tabuľka používateľov. 

- Aspoň **jedna väzba M:N** (mnoho k mnohým) cez spojovaciu tabuľku, napr. používateľ <-> skupina, používateľ <-> stanica. 

- **Import dát** zo súboru CSV alebo JSON cez API. Každý záznam sa validuje a chybné záznamy sa vrátia so zdôvodnením, neuložia sa. 

- Všetky SQL dotazy sú **parametrizované** ( `?` ), nikdy sa neskladajú z reťazcov (ochrana pred SQL injection). 

#### **2. Používatelia a oprávnenia** 

- **Registrácia a prihlásenie.** Heslo sa ukladá iba ako **hash** ( `bcrypt` ), nikdy v čitateľnej podobe. 

2 

- Po prihlásení server vráti **token** , ktorý klient posiela s každou požiadavkou. 

- Aspoň dve **roly** , napr. _admin_ (môže pridávať, upravovať a mazať) a _člen_ (môže len čítať). 

- Používateľ vidí iba dáta, ku ktorým má prístup. Kontrolu robí **server** , nie klient. 

#### **3. REST API (FastAPI)** 

- Úplný **CRUD** pre hlavnú entitu vašej témy: `GET` (zoznam aj jeden záznam), `POST` , `PUT` , `DELETE` . 

- Vstupy validované **Pydantic** modelmi. 

- Správne chybové odpovede: `401` (neprihlásený), `403` (nemá oprávnenie), `404` (neexistuje), `422` (neplatné dáta). 

- Automatická dokumentácia na `/docs` musí fungovať. 

#### **4. Používateľské rozhranie (Streamlit)** 

- Prihlásenie a odhlásenie. 

- Zobrazenie dát (tabuľka) s aspoň jedným **filtrom** . 

- Formuláre na pridanie, úpravu a zmazanie záznamu (podľa roly). 

- Aspoň **2 grafy** . 

#### **5. Analytika** 

- Aspoň **3 analytické otázky** k vašim dátam, zodpovedané SQL dotazom alebo pomocou pandas, s výsledkom zobrazeným v aplikácii. Príklady: „priemerná teplota podľa stanice a hodiny dňa“, „mesačné výdavky podľa kategórie“, „kto v skupine splnil najviac úloh“. 

- Každú otázku a odpoveď stručne popíšte v README. 

### **Nepovinné rozšírenia** 

Ak prídete so zaujímavým rozšírením, bude ocenené pri obhajobe, ale maximum bodov nezvyšuje. 

3 

### **Odporúčaná štruktúra repozitára** 

```
projekt/
```

```
+--server/
```

```
|+--api.py#FastAPIendpointy
|+--db.py#pripojenieadotazydoDuckDB
|+--modely.py#Pydanticmodely
|+--auth.py#prihlasovanie
+--klient/
|+--app.py#Streamlit
+--data/#vstupnésúborynaimport
```

```
+--data/
+--requirements.txt
+--README.md
```

Spustenie (dva terminály): 

```
uvicornserver.api:app--reload
streamlitrunklient/app.py
```

### **README.md** 

- Čo aplikácia robí a pre koho je. 

- Ako ju spustiť (krok za krokom, vrátane `pip install -r requirements.txt` ). 

- Diagram architektúry a **ER diagram** databázy. 

- Zoznam endpointov (stačí odkaz na `/docs` a krátka tabuľka). 

- Snímky obrazovky a popis práce s aplikáciou. 

- Analytické otázky a odpovede. 

- **Práca s AI:** ktoré časti vznikli s pomocou AI, čo ste museli upraviť, čo ste sa naučili. 

### **Tímy a Git** 

- Jeden GitHub repozitár na tím. Do repozitára ma nakonci prizvete aby som vedel skontrolovať rozdelenie a postup práce. 

- Návody na Github: 

   - https://www.youtube.com/watch?v=mAFoROnOfHs&t=241s 

   - https://www.youtube.com/watch?v=HkdAHXoRtos&t=545s 

- V dvojici musí byť práca **rozdelená a viditeľná v histórii commitov** . 

- AI nástroje môžete používať, ale ich použitie musíte uviesť v README. 

4 

### **Hodnotenie** 

|Časť|Body|
|---|---|
|Dáta a DuckDB (tabuľky, väzby, import)|3|
|FastAPI + Pydantic (CRUD, validácia, oprávnenia)|3|
|Streamlit (UI, grafy)|3|
|Analytika|3|
|README, Git história, deklarácia AI|3|
|Prezentácia a obhajoba|5|
|**Spolu**|**20**|



**Body za časti 1–5 sa udeľujú takto: 1 bod, ak časť funguje, a 2 body, ak ju viete pri obhajobe vysvetliť.** Za kód, ktorému nerozumiete, dostanete tretinu bodov. 

### **Obhajoba** 

1. **Kontrola pred obhajobou:** aplikácia sa musí dať spustiť podľa README. Ak sa nedá, k obhajobe nepostupujete. 

2. **Prezentácia** : ukážka aplikácie a architektúry. 

3. **Malá zmena naživo** : napr. „pridajte endpoint, ktorý vráti maximum“ alebo „pridajte do Streamlitu filter podľa dátumu“. 

4. **Otázky:** v dvojici sa pýtam každého zvlášť, aj na časť, ktorú robil partner. 

5 

