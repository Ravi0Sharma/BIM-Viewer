behöver updatera svenska ord list så detta fungerar bra

# Granskningsanteckningar: gemensamt objekturval

Datum: 26 oktober 2026. Avser arbetet i denna konversation: inspo-genomgång, produktinriktning och implementation av gemensamt urval från chatt till tabell och 3D. Anteckningarna beskriver levererad kod och faktiskt körda kontroller. Granskningslistan längst ned är för din egen genomgång, inte redan godkända manuella prov.

## 1. Vad du beslutade

1. Granskning vid datorn prioriteras. Ursprungligt inriktningsbeslut: [D-143](docs/decisions.md#produktfokus-granskning-vid-datorn).
2. Registrering ute på bygget ingår fortsatt. Den har inte tagits bort.
3. Offlinekö ska bort senare. Endast en ogjord checklistpunkt lades till: [U21](docs/TODO_GRANSKNING.md#u21--ta-bort-offlinekö-senare). Ingen offlinekö implementerades eller togs bort i detta arbete. Förekomsten av en befintlig klientkö har inte fastställts genom checklistan. Backendens bearbetningskö berörs inte. [D-144](docs/decisions.md#registrering-på-bygget-och-senare-borttagning-av-offlinekö).
4. Gemensamt urval, synliga filter och sparad granskning skulle implementeras. Det är genomfört enligt [D-145](docs/decisions.md#gemensamt-objekturval-för-granskning).

## 2. Vad användaren nu kan göra

| Del | Faktiskt beteende |
| --- | --- |
| Från chattens skrivfält | Skriv en fråga och tryck **Granska urval**. Det startar en separat deterministisk objektgranskning; vanlig **Skicka** har kvar sitt chattflöde. Granskningsknappen skickar inte ett nytt AI-anrop och skapar inte i sig ett nytt chattmeddelande. |
| Från befintligt svar | **Granska svarets objekturval** använder originalfrågan, modellrevisionerna och de sparade generationerna. Originalfråga/generationer måste finnas. Saknad information ger felmeddelande; inga generationer gissas. |
| Filter | Sammanfattningen syns direkt. Fäll ut för att ändra IFC-typer, exakta modellvåningar och egenskapsvillkor. Befintliga relationsfilter visas och kan tas bort; någon fullständig relationsbyggare har inte tillkommit. |
| Ändring | Filterändringar märks **ändringar ej tillämpade**. Tryck **Tillämpa filter**. Fram till dess visar tabell och 3D föregående tillämpade resultat. Sparning och sidbyte är spärrade medan filter är ändrade. |
| Tabell | Visar hela resultatet, uppdelat i högst 100 rader per sida. Kolumner: objekt, IFC-typ, våning, modell/revision och bedömning. Chattens begränsade källista styr inte antalet. |
| Objektklick | Hämtar objektets indexegenskaper från rätt generation. Finns geometri fokuseras objektet i 3D. Ett semantiskt objekt utan geometri finns ändå i tabellen och kan granskas där. |
| 3D | Markerar hela medlemsmängden, även objekt på andra tabellsidor. Övrig geometri behålls som sammanhang. Sidfoten skiljer antal i granskningen, markerbara objekt och synliga objekt; laddning/snitt märks. |
| Spara | Namnge resultatet med **Spara granskning**. Öppna det igen via **Sparade granskningar** i arbetsytans toppfält, även efter omladdning. |
| Stäng | Stängning tar bort granskningsmarkeringen. Byte till käll-/ärendevy eller ändring av bibliotekets modellurval stänger också granskningen. |

Ny granskning rensar gammalt valt objekt och lokala dölj-/vånings-/snittfilter samt lämnar gångläge. Radfokus är inte en verifierad problemplats; vanlig registrering kräver fortfarande sitt platsflöde. Bildkontextens metadata får granskningens ID och byte av granskning påverkar bildkontextens identitet.

![Syntetiskt skrivbordsprov: gemensamt urval och sparad granskning](bim-data/reports/object-review-desktop.png)

Bilden kommer från browserprovet med 107 syntetiska träffar, varav ett granskningsobjekt har geometri. Den visar inte verklig modell- eller granskningskvalitet.

## 3. Exakt frågetolkning och filtergränser

Exempel som implementationen stöder:

> Visa dörrar på plan 2 som saknar brandklass

Det blir dörrtyper + en entydigt identifierad modellvåning + `Pset_DoorCommon.FireRating` med villkoret `missing`. Om flera modeller har ett motsvarande Plan 2 krävs ett uttryckligt våningsval; modellerna slås inte ihop automatiskt.

Tolkningen använder befintlig typordlista och en begränsad grammatik: **visa/hitta/granska**, objekttyp, valfritt **på plan/våning …**, valfritt **som saknar …**. Befintliga stödda antal-/summefrågor kan också ge objekturval; granskningen visar objekten bakom frågan, inte en ny summakolumn. Okänd formulering ger en förklaring och filterredigering. Det finns ingen generell AI-planerare för fri svenska.

Din ursprungliga notering högst upp om svenska ordlistan är därför fortsatt relevant och inte genomförd som en separat ordlisteutökning.

- Flera val inom IFC-typ eller modellvåning kombineras med ELLER. Egenskapsvillkoren kombineras med OCH.
- Våning binds till **filversion + indexgeneration + vånings-ID**. Namn eller höjd är inte en gemensam projektidentitet.
- `missing` betyder: egenskapen saknas, eller exakt ett värde är null/tom text/blanksteg. Dubbla egenskaper behandlas inte som en entydigt saknad egenskap. Talet 0 och booleskt false betyder inte saknat.
- Stödda egenskapsoperatorer: `eq`, `ne`, `gt`, `gte`, `lt`, `lte`, `exists`, `missing`. Enheter följer den befintliga strukturerade sökningen; numeriska gränser utan angiven enhet avser SI.
- Värdefältet tolkar tal med punkt som decimaltal och `true`/`false` som booleska värden; annan text förblir text. Svenskt decimalkomma normaliseras inte av denna ändring.
- Ofullständigt index eller extraktionsvarningar kan ge **Ej avgörbart: begränsat index**. **Saknas eller är tomt i indexet** är inte ett intyg om ett verkligt projekteringsfel.
- Granskningen omfattar modellobjekt. PDF-innehåll och geometriska kollisionsregler har inte lagts in i detta urval.

## 4. Vad som faktiskt sparas

Backend använder befintlig `Entity` med `kind='object-review'`. Ingen ny databasstruktur eller migration behövs.

Snapshoten innehåller fråga, tillämpade filter, exakta filversioner/generationer, filteralternativ, täckning, antal och kompakta resultatrader. Objektidentiteten är **version + generation + objekt-ID**.

**Förberedelsen skriver redan en namnlös snapshot till databasen.** Spara-knappen namnger denna snapshot så att den visas i listan. Osparad i gränssnittet betyder därför inte att ingen data skrivits. Namnlösa snapshots städas inte automatiskt och visas inte i listan över sparade granskningar.

Filterändring skapar en ny snapshot med nytt ID. Den ersätter inte en tidigare sparad granskning. Namnändring använder `entityRevision` och returnerar 409 vid inaktuell revision. Den sparade medlemsmängden räknas inte om när den öppnas. Fullständiga egenskaper läses däremot från den bevarade originalgenerationen; de kopieras inte allihop till varje resultatrad.

Ingen kamera eller färdig 3D-bild sparas som del av själva granskningen. Återöppning återger underlag/urval, inte en identisk tidigare kameravy. Automatisk jämförelse eller återkontroll mot en ny modellrevision är inte implementerad.

## 5. Kodfiler att granska

Sökvägarna nedan avser detta arbete. Arbetsmappen hade redan många andra ändringar. Hela `git diff` är därför **inte** en isolerad diff för denna leverans; särskilt App, ChatPanel och api.ts innehöll tidigare arbete. Ingen separat commit skapades.

### Nya filer

| Fil | Ansvar |
| --- | --- |
| [api/reviews.py](bim-main/backend/workspace/api/reviews.py) | Sex byggnadsbundna HTTP-routes, validering och namnändring med revisionskontroll. |
| [retrieval/reviews.py](bim-main/backend/workspace/retrieval/reviews.py) | Filteralternativ, frågetolkning, fryst urval, hela medlemskapet, lagring och objektuppgifter. |
| [test_object_reviews.py](bim-main/backend/tests/test_object_reviews.py) | Fem nya backendfall. |
| [reviewTypes.ts](bim-main/frontend/src/workspace/reviewTypes.ts) | Request, query, snapshot, tabellrad och 3D-urval. |
| [ObjectReviewPanel.tsx](bim-main/frontend/src/workspace/components/ObjectReviewPanel.tsx) | Filter, tabell, detaljer, sparning och återöppning. |
| [ObjectReview.css](bim-main/frontend/src/workspace/styles/ObjectReview.css) | Granskningspanelens layout. |
| [reviewSelection.ts](bim-main/frontend/src/workspace/utils/reviewSelection.ts) | Gemensam identitetsnyckel för medlemskontroll i 3D. |
| [object-review.spec.ts](bim-main/frontend/tests/e2e/object-review.spec.ts) | Tre nya browserfall med API-fixturer och riktig WebGL. |

### Ändrade befintliga kodfiler

| Fil | Ändring i detta arbete |
| --- | --- |
| [api/router.py](bim-main/backend/workspace/api/router.py) | Registrerar granskningsroutern. |
| [core/schemas.py](bim-main/backend/workspace/core/schemas.py) | Tillåter `missing` utan jämförelsevärde och avvisar enhet för existens-/saknasvillkor. |
| [retrieval/structured.py](bim-main/backend/workspace/retrieval/structured.py) | `missing`, generationsbundna modellvåningar, insamling av fulla matchningar före källimit och täckningsbedömning. |
| [App.tsx](bim-main/frontend/src/workspace/App.tsx) | Panelens tillstånd, öppning/stängning, granskningens modellurval och koppling till bildkontext. |
| [api.ts](bim-main/frontend/src/workspace/api.ts) | Anrop för förberedelse, läsning, lista, medlemskap, detaljer och sparning. |
| [types.ts](bim-main/frontend/src/workspace/types.ts) | `structuredQuery` i sparat sökscope. |
| [ChatPanel.tsx](bim-main/frontend/src/workspace/components/ChatPanel.tsx) | Granskningsknappar från skrivfält och sparat svar. |
| [WorkspaceTabHost.tsx](bim-main/frontend/src/workspace/viewports/WorkspaceTabHost.tsx) | Öppnar granskningens exakta versioner och generationer. |
| [ModelViewport.tsx](bim-main/frontend/src/workspace/viewports/ModelViewport.tsx) | Fullständig 3D-markering, fokus, statusräknare och rensning av äldre val. |
| [viewports/types.ts](bim-main/frontend/src/workspace/viewports/types.ts) | Prop-kontrakt för granskning och fokus. |

API-bas: `/api/v1/buildings/{building_id}/object-reviews`. Routes: `POST` basen, `GET` basen, `GET /{id}?offset=…`, `GET /{id}/members`, `GET /{id}/objects/{index}`, `PATCH /{id}`. [Fullständigt datakontrakt](docs/data-and-api.md#objektgranskningar-d-145).

Dokumentation ändrades i `inspo.md` samt `docs/README.md`, `frontend.md`, `backend.md`, `data-and-api.md`, `dependencies.md`, `gotchas.md`, `traceability.md`, `decisions.md`, `development.md`, `verification.md` och `TODO_GRANSKNING.md`. Denna efterföljande anteckningsleverans kompletterar dem; den ändrar inte produktkoden.

## 6. Kontroller som faktiskt kördes

| Kontroll | Resultat och omfattning |
| --- | --- |
| Första sökregression | 44 tester godkända i `test_structured_search.py` och `test_structured_api.py`. Ingår senare i de 73; ska inte adderas som nya unika fall. |
| Nya backendfall | 5/5 godkända. Ingår också i de 73. |
| Samlad backend | 73 godkända i sex testfiler, isolerad SQLite och syntetiska data. |
| Frontendens enhetstester | 79/79 godkända, 15 testfiler. Dessa är befintliga enhetstester; de tre nya browserfallen är separat. |
| Typkontroll | `npm run typecheck` godkänd, även efter sista kodrättningen. |
| Produktionsbygge | `npm run build` godkänt efter sista rättningen. Paketvarningar om `use client` och chunks över 500 kB kvarstår. |
| Samlad browserkörning | 29/29 godkända: 21 chattfall, 6 modellnavigation-/viewerfall och de första 2 granskningsfallen. |
| Sista browserprov | De första 2 granskningsfallen omkörda och godkända efter rensning av äldre objektval. Ett tredje granskningsfall lades till, hittade ett fel och passerade efter rättning. **30 unika browserfall totalt**, inte en enda samlad slutkörning med 30 fall. |
| Dokument och diff | `git diff --check` godkänd. 28 nya dokumentlänkar/ankare och unika D-144/D-145 kontrollerade; därefter även inspirations-/checklistlänkar. |
| Visuell kontroll | Skrivbordsbild granskad. Filterredigeraren fälldes ihop som standard så att tabell och modell syns samtidigt. |

Backendproven visar bland annat 207 matchande objekt över tre tabellsidor, identiskt medlemskap, objekt utan geometri, historik efter generationsbyte/arkivering, 409, tvetydiga våningar, byggnadsgränser, tomt scope och oförändrad gammal granskning efter ny filtrering.

Browserproven använder 107 syntetiska träffar över två sidor. Nätanropen är mockade; modellen renderas med riktig xeokit/WebGL. Ett separat prov läser faktisk `highlighted`-status och verifierar att samma objekt-ID med fel generation inte markeras.

[Samlat verifieringsprotokoll](docs/verification.md#d-145--gemensamt-objekturval). Det finns ingen komplett, separat bevarad rålogg/snapshot av all slutkod för just D-145. Konsolresultaten finns i konversationen och sammanfattas i protokollet. Upprepade Playwrightkörningar kan skriva över `test-results`; använd inte den katalogen som ett fullständigt historiskt revisionsarkiv.

## 7. Fel och justeringar under arbetet

1. Första 3D-testet förväntade `review-v1:door-0`. Faktiskt korrekt ID var `object:review-v1:review-g1:door-0`. Testförväntningen rättades; detta var inte ett markeringsfel.
2. Det nya testet för färdiga chattsvar hittade ett riktigt fel: knappen använde `chatRetryInput`, som avsiktligt bara hanterar avbrutna/pågående/felande svar. Knappen läser nu originalfrågan direkt från sparad input eller matchande användarmeddelande. Riktat browseromprov passerade.
3. Gammalt valt objekt rensas när granskningsurvalet byts. Annars kunde en tidigare objektpanel ligga kvar när det nya resultatet var tomt.
4. Filterredigeraren tog för stor del av panelen. Den gjordes infällbar med en alltid synlig sammanfattning.
5. Vite fick först `EPERM` vid portbindning i sandlådan. Den separata testservern startades därefter med tillåten lokal processåtkomst. Den stängdes efter testerna. Ingen ordinarie API-process startades om.

## 8. Inte gjort eller verifierat

- Ordinarie API är inte omstartat i detta arbete. Starta om enligt [utvecklingsguiden](docs/development.md#objektgranskningar-d-145) och ladda om frontend för att använda nya routes. Bygget finns; aktuell driftstatus har inte återkontrollerats i denna anteckningsleverans.
- Inget sammanhängande browserprov mot ett verkligt IFC-original och den riktiga backendkedjan. API respektive browser är verifierade separat.
- Inga stora verkliga modeller, PostgreSQL-prov eller live-AI-anrop för denna funktion. Ingen full backend-/E2E-svit kördes.
- Ingen automatisk återkontroll mellan modellrevisioner, inget besked om ett tidigare fel är löst och ingen fysisk deduplicering mellan modeller.
- Ingen generell svensk språkförståelse eller bred utökning av ordlistan.
- Ingen ny fullständig offlinefunktion eller borttagning av offlinekö.
- Ingen automatisk städning av namnlösa snapshots, raderingsknapp eller granskningsversionshistorik för namn.
- Servern läser hela snapshotens JSON även vid sidbyte. Hela medlemsmängden hämtas till klienten för markering. Minnes-/tidskostnaden för stora granskningar är inte mätt.
- Befintliga kända paket-/SWIG-varningar kvarstår. Ingen ny dependency eller databasrevision tillkom.
- Ingen commit, merge eller driftsättning gjordes. Andras tidigare ändringar och privata nycklar bevarades.

## 9. Din granskningschecklista

Kör gärna mot en avskild testbyggnad: **Granska urval** skapar en snapshot i databasen redan före namn/sparning.

- [ ] Läs D-144/D-145 och kontrollera att avgränsningen motsvarar din avsikt.
- [ ] Starta aktuell API-kod och öppna en färdig modell.
- [ ] Skriv exempelfrågan om dörrar/plan 2/brandklass och välj **Granska urval**.
- [ ] Kontrollera tillämpad IFC-typ, modellvåning och egenskapssökväg. Vid tvetydighet: välj rätt modellvåning uttryckligen.
- [ ] Kontrollera att antal, tabell och markerade objekt avser samma urval; skilj saknad geometri från saknad träff.
- [ ] Prova fler än 100 träffar. Sidbyte ska inte ändra 3D-medlemskapet.
- [ ] Klicka ett objekt och kontrollera egenskaperna mot originalet. Verifiera att bara rätt version/generation öppnas.
- [ ] Ändra ett filter. Kontrollera att resultatet inte ändras före **Tillämpa filter**.
- [ ] Namnge, ladda om sidan och återöppna granskningen.
- [ ] Skapa ett nytt filterresultat och kontrollera att den gamla namngivna granskningen består.
- [ ] Öppna granskning från ett färdigt chattsvar och kontrollera dess ursprungliga underlag.
- [ ] Prova ofullständigt index, tomt urval och fråga som inte stöds. Noll träffar får inte tolkas som fullständig felkontroll.
- [ ] Kontrollera att vanlig problemregistrering med plats och bilagor fortfarande passar arbetsflödet ute på bygget.
- [ ] Bedöm nästa arbete: svenska uttryck/ordlista, större verkligt modellprov och återkontroll över revisioner. Offlinekö hanteras separat i U21.

Återkörningskommandon och arbetskataloger finns i [utvecklingsguiden](docs/development.md#objektgranskningar-d-145). För denna anteckningsleverans lästes kod och tidigare körresultat; apptesterna kördes inte på nytt.
