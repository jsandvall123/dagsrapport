# Dagsrapport

Var 15:e minut bygger GitHub Actions en sida med annonskostnad, omsättning och vinst för alla butiker, med siffror från Juicy.

## Vad körningen gör
1. **Kampanjkontroll.** Varje kampanj i det delade Meta-kontot ska bara räknas i rätt butik i Juicy. Regeln utgår från kampanjnamnet (`DK//ISELLA.DK//`, `HOMELYST`, `TOVALD` osv., se `owner()` i `build.py`). Fel rättas automatiskt och listas överst på sidan.
2. **Hämtar data från Juicy.** P&L per dag för de senaste 7 dagarna t.o.m. igår, plus topp 5 annonser efter spend för igår, 4 dagar och 7 dagar.
3. **Räknar om till SEK.** DKK, NOK och EUR räknas om med Riksbankens dagskurs (på helger används fredagens kurs).
4. **Publicerar sidan.** Sidan läggs på GitHub Pages bakom ett lösenord (staticrypt).

Om något går fel syns felet direkt i en röd ruta överst på sidan. GitHub-mejlet kommer bara när samma källa (Meta, Juicy-butik, surf-scaling) har fallerat i minst 2 timmar i rad, och sedan högst var 12:e timme (`state/fel.json`). Tillfälliga fel hos Meta rättar sig vid nästa körning. Svarar Meta inte visas senaste lyckade budgetar (`state/meta_budgets.json`) med en notis om tiden.

## Schemat
GitHubs eget schema startade aldrig (11–12 nov 2026), så rapporten väcks av **cron-job.org** (Johns konto, jobb "Dagsrapport") var 15:e minut. Jobbet gör POST till
`https://api.github.com/repos/jsandvall123/dagsrapport/actions/workflows/daily.yml/dispatches` med body `{"ref":"main"}` och en fine-grained GitHub-nyckel (`dagsrapport-trigger`, bara Actions read/write på detta repo). **Nyckeln går ut 12 nov 2027** och måste då förnyas och bytas i cron-job.org. GitHubs cron i workflowen ligger kvar som reserv.

## Språk och design (26 nov 2026)
Sidan heter "Profit sheet" (repot och adressen heter fortfarande dagsrapport). Sidan är på engelska (perioder, rubriker, bedömningar). Automatikens loggtext skrivs fortfarande på svenska i `surf.py` och översätts när den visas (`TX` i `template.html`). Designen "ren premium" ligger sist i `<style>` i `template.html`, och sammanfattningskortet överst (`#hero`) ritas av det sista skriptet på sidan och följer skalvyns valda fönster. Tidigare designförslag finns i `mockup/design/` (publiceras inte).

## Priolistan överst (sedan 1 dec 2026)
Rutan Today / Waiting on / Next up överst på sidan visar Johns priolista. Källan är `../gemensamt/prio/prio-lista.md` (sektionerna I dag, Väntar på svar, Kommande). `../gemensamt/prio/prio_push.py` gör JSON av dem, lägger den i secret `PRIO_JSON` och startar ett bygge. Repot är publikt, så listan får aldrig checkas in här: den finns bara i secreten och i den lösenordskrypterade sidan. Saknas secreten visas ingen ruta. Sidan är bara läsning, listan ändras i filen.

## Budgetknappar (sedan 26 nov 2026)
I skalvyn går budgeten att ändra direkt: klicka på budgeten i en lista (eller öppna ett land under By brand), välj 10–100 %, Raise eller Lower, och bekräfta. Sidan startar då workflowen `budget.yml`, som kör `budget.py` och ändrar budgeten i Meta, och bygger sedan om sidan.

Spärrar i `budget.py`: bara aktiva kampanjer i vårt annonskonto, bara hela tiotal (+10…+100, −10…−90), aldrig över 40 000 kr per dag (`TAK` i `budget.py`, `MAXB` i `template.html`; höjt från 20 000 den 13 dec 2026), och inget händer om budgeten har ändrats sedan sidan byggdes. Surf-scalingen ser ändringen som en manuell ändring och utgår från den.

Knapparna kräver secret `PAGE_DISPATCH_TOKEN`: en fine-grained GitHub-nyckel med bara Actions read/write på detta repo. Den bakas in i den lösenordskrypterade sidan. Saknas den visas inga knappar. Byt nyckeln om lösenordet till sidan kommit på avvägar.

## Skalvyn (sedan 26 nov 2026)
Topplista, Ligg kvar och Läcklista per produkt och land, bedömt på 2 hela dagar (går att byta till igår, 3 eller 7). Johns regler: under 15 % vinst läcker, 15–20 % ligg kvar, 20 % på 2 dagar = höj 20–100 % upp till 10 000 kr/dag, över 25 % = skala hårt upp till 20 000 kr/dag. Gränserna står överst i skalvyns skript i `template.html` (`HOLD`, `UP`, `HARD`, `CAP1`, `CAP2`). Skalning (Scale / Scale hard) rekommenderas bara efter minst 20 % (25 %) vinst två hela dagar i rad och minst 5 ordrar. Antalet Scale up / Scale down visas i Summary. Listorna går att sortera på alla kolumner. Kampanjkontrollens rutor (rättade och nya kampanjer) ligger längst ner på sidan.

Datan ligger i `scale` i sidans JSON: de senaste 8 dagarna per kampanj och annons från Juicy (spend, omsättning, vinst, ordrar) och `meta_budgets()` i `build.py`, som läser budget nu, spend per dag och budgetändringar de senaste 14 dagarna direkt från Meta (bara läsning, samma nyckel som surf). Klick på ett land visar budget dag för dag, testade nivåer och annonserna. Längst ner jämförs Juicys spend med Metas. Varumärke och produkt läses ur kampanjnamnet (`LAND//BUTIK//PRODUKT/datum`).

## Per produkt och COGS
Butiker i `PRODUCT_STORES` (nu Homelyst) visas även per produkt och land. Produkten läses ur kampanjnamnet (`LAND//BUTIK//PRODUKT/datum`), vinsten är Juicys vinst efter annonskostnad per annons. Tabellen "Per butik" har en COGS-kolumn som blir röd om en butik har sålt utan COGS.

## PNL-sheets
`pnl_sync.py` fyller i PNL-sheetet för varje butik (id:n i `SHEETS`) en gång per natt efter kl 04: de senaste 7 stängda dagarna, så sena returer och Metas efterjusteringar kommer med. Skriver bara B REV (före returer), C COGS, D FEES, E ADSPEND och J REFUNDS (returer); månadens vinst blir då Juicys vinst. Allt annat i sheetsen rörs inte. Kräver secret `GOOGLE_SA_JSON` (Google-tjänstkonto som är redigerare på sheetsen). Ny månad 2027: fliken "January 2027" måste finnas.

## Surf-scaling (Homelyst + Isella)
`surf.py` sköter budgetarna för Homelyst (sedan 13 nov 2026) och Isella SE/DK/NO/FI/DE (sedan 15 nov 2026) enligt Johns regler (står överst i filen). Vilka kampanjer som hör till vilken butik avgörs av `owner()` i `build.py`, och listan över butiker ligger i `SURF_STORES`. Regeln: mätning från 07, höjning kl 09/12/15/18/21 om ROAS sedan 07 ≥ 1,3 × butikens egen break-even (senaste 7 dagarna), +50 % (+25 % från 25 000 kr), tak 4 × originalbudget, återställning 23:30. Sedan 15 nov krävs också att ROAS sedan förra kontrollen är över gränsen, och är den under break-even sänks budgeten −25 % (aldrig under originalet). Enskilda kampanjer kan få lägre tak i `MAX_MULT_FOR` i `surf.py` (sedan 15 nov: DK Egg Poacher 3x tills hl-dk_C03 är live). Ändras en budget för hand fortsätter skriptet därifrån.

**Black Friday-läge (fre 27 och lör 28 nov 2026, `BF_DATES` i `surf.py`):** de dagarna gäller alla aktiva kampanjer i alla butiker. Mätning från 06, kontroller 09/12/15/18/21. Höj +50 % om vinsten är minst 25 % både för dagen och de senaste 3 timmarna och kampanjen har minst 5 ordrar. Har en kampanj höjts och vinsten de senaste 3 timmarna går under 20 % går den tillbaka till förra nivån. Tak 4 × morgonbudgeten, återställning 23:30. Dagen efter gäller de vanliga reglerna igen. Lägg till datum i `BF_DATES` för att köra läget fler dagar.

**Av/på:** repo-variabeln `SURF_LIVE` (Settings → Secrets and variables → Actions → Variables). `true` = skarpt, allt annat = testläge som bara räknar. Stänger man av mitt på dagen ligger höjda budgetar kvar tills man återställer dem själv.

State (dagens originalbudgetar och logg) ligger i GitHub Actions-cache, aldrig publikt.

## Nycklar
Alla nycklar ligger som GitHub-secrets i repot, aldrig i koden:
`JUICY_<BUTIK>_TOKEN` (SE, DK, NO, FI, DE, HOMELYST, HUSTOVALD, JUNO, EARLO), `META_BUDGET_TOKEN` (system user dagsrapport-budget, ads_management + ads_read), `DAGSRAPPORT_PASSWORD`, `DAGSRAPPORT_SALT`.
Lokalt finns samma värden i `../.secrets/shopify-stores.env`.

## Ny butik
1. Skapa en Juicy-token i butiken (Juicy → Settings → Connections → AI & API access → Create token).
2. Lägg till butiken i `STORES` (och vid behov i `owner()`) i `build.py`.
3. Lägg in nyckeln som secret: `gh secret set JUICY_<KOD>_TOKEN`.

## Köra för hand
- På GitHub: Actions → Dagsrapport → Run workflow.
- Lokalt utan att ändra något i Juicy: `python3 build.py --env ../.secrets/shopify-stores.env --dry`, öppna sedan `site/index.html`.
