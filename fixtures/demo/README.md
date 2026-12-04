# Demo-eksporter (CMS100)

Bygget af `scripts/make_demo_import.py` ud fra de 102 ordrer i `seed/golden`. Ingen kundefiler indgår.

| Fil | Indhold |
| --- | --- |
| `cms100_demo.xlsx` | 102 ordrer, alle 30 kolonner, startdatoer 7.–11. dec. 2026 kl. 07:00. Importeres uden fejl. 18 ordrer har en varegruppe uden sorteringsregel (som i regnearket). |
| `cms100_demo_med_fejl.xlsx` | Samme ordrer med indbyggede fejl: en række uden ordrenummer og en dublet (afvises), schedule-kolonner der ikke er ens (advarsel), startdatoer som DDMMÅÅ med og uden foranstillet nul, en ordre uden teknologigruppe, en uden mål i varenavnet og en med en ukendt varegruppe. |
