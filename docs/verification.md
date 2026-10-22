# Verifiering av workspace-piloten

## D-097 — Commitindelning

23 oktober 2026, inför 20 lokala commits av befintliga ändringar:

- Backend: `.venv/bin/python -m pytest -q tests` — 185 godkända, 1 överhoppat, 8 varningar. Det överhoppade native OCR-provet kräver svenska/engelska Tesseract-språkdata. Ingen separat PostgreSQL-testprofil sattes för körningen.
- Frontend: `npm run typecheck`, `npm test` och `npm run build` — godkända; 38 tester i åtta filer. Bygget varnar fortsatt för stora JavaScript-chunks.
- `git diff --check`, JSON-tolkning av ändrade rapporter och kontroll efter vanliga nyckelmönster — utan anmärkning. Kontrollerna är ingen fullständig säkerhetsgranskning.
- Browser/E2E, Docker, externa AI-anrop och driftimport kördes inte om för commitindelningen. Tidigare körbevis nedan behåller sin ursprungliga omfattning. Mellancommits är inte separat testade releaser.

Beslut och relationer: [D-097](decisions.md#versionshantering-av-befintliga-ändringar), [Gitflöde](development.md#git-och-importhistorik), [spårning](traceability.md#commitindelning-d-097). Antal, dagens datum och exakt filinnehåll kontrolleras efter sista commit; nya samtidiga ändringar ska lämnas kvar i arbetskatalogen.

Datum: 22 oktober 2026. Implementationen utfördes med parallella backend-, frontend- och viewportbyggare som därefter granskade felvägar och integration. Prioritet: fungerande helflöden och datakorrekthet. Detta protokoll avser ny `workspace.main:app`, inte äldre `backend/main.py`.

## D-081 — Chattens underlag och ofullständiga svar

23 oktober 2026. Backend, frontend och dokumentation fördelades på separata agenter. Implementationen visar fryst underlag/täckning och skiljer begränsningar från ofullständigt genereringsslut. Befintliga parallella modell-/översikts-/sökändringar hålls utanför D-081:s funktionsanspråk. Tre avgränsade browserprov är godkända; bredare regressionsfel redovisas nedan.

**Backend, riktade delprov:** [test_issue_chat.py](../bim-main/backend/tests/test_issue_chat.py) och [test_search_evidence.py](../bim-main/backend/tests/test_search_evidence.py) gav **30 godkända, 1 bortvalt, 17,80 s** före sista tomsvarsskyddet. Efter det skyddet gav provider-/cancel-/prompturvalet i dessa chatt- och [workspaceprov](../bim-main/backend/tests/test_workspace.py) **8 godkända, 32 bortvalda, 13,93 s**; separat `test_chat_model_metadata_reaches_openai_without_pdf_pages` gav **1 godkänt, 8,75 s**. Externa AI-klienter är fake. Fallen täcker fryst titel/revision/täckning i citations/done/historik/retry, avkortning inklusive vald problemkälla, normalt stopp, längdgräns, filter, saknat/oväntat stopp, tomt AI-svar och fortsatt cancel-skydd.

**Backend, bredare regression inte godkänd:** hela `test_workspace.py` gav **20 godkända, 3 fel, 7 varningar, 101,53 s**. `test_publication_finishes_before_waiting_cancel_without_terminal_regression` nådde timeout i `publication_locked.wait(5)`; orsaken är inte fastställd av denna körning. `test_chat_all_content_and_explicit_mixed_scopes` väntar äldre modellöversiktstext om konverterad geometri; parallell indexkod ger ny text om indexerade objekt. `test_chat_model_floor_question_foreign_scope_and_exact_revision_replay` väntar en modellöversiktskälla för våningsantal, medan parallell strukturerad frågetolkning ger tom källista. Det bortvalda `test_swedish_building_words_find_non_swedish_ifc_objects` i sökpaketet har också en konstaterad skillnad mellan äldre modellöversikt och nya strukturerade objektkällor. Dessa resultat ger inget godkännande av hela regressionssviten.

**Frontend:** `npm test` gav **32/32 godkända** i sju filer, 1,05 s. Produktionsbygget godkänt, 7,00 s; tidigare varningar om ignorerade use-client-direktiv och modellchunk över 500 kB kvarstår. Slutlig `npm run typecheck` godkänd. Ett senare produktionsbygge passerade på 9,96 s. Ett tillfälligt typfel under samtidiga ändringar i BuildingOverview försvann när den implementationen landade.

**Browser:** de tre nya fallen i [chat-context.spec.ts](../bim-main/frontend/tests/e2e/chat-context.spec.ts) gav **3/3 godkända, 1,7 min**. De provar fryst underlag före första svarstexten, flikbyte och återöppning, stopp med kvarvarande källor samt sparade fel/längdgräns/filter/okänd täckning. Alla API-anrop mockas. De nya chattfallen använder dokumenturval utan att kräva geometriladdning; äldre modellprov är kvar. Tidigare försök med modellfixturen gav 1 godkänt/2 fel vid väntan på 3D-laddning, både på Vite och preview; detta är inget godkännande av modellflödet. Sandboxförsöket kunde inte starta Chrome; browserproven kördes utanför sandboxen. Desktopbild och mobilbild (390 × 844) granskade: fast 3D-besked, underlagsvarningar och rullbar historik synliga. Bilder: `/private/tmp/bim-chat-expectations-desktop.png` och `/private/tmp/bim-chat-expectations-mobile.png`.

**Dokument:** 477 lokala länkmål kontrollerade utan saknade filer; alla nya D-081-ankare finns och `git diff --check` passerade. PostgreSQL, live-AI, komplett browser-/backendpaket, verklig kundkvalitet och produktionsdrift har inte godkänts genom denna ändring. Ingen bild-/geometrianalys av den öppna 3D-vyn införs.

## Miljö och isolering

Lokal Python 3.11, Node, installerad Google Chrome/Playwright och egen PostgreSQL 16-kluster på loopbackport 55432. Backendtests använder särskild `*_test`-databas och tillfälliga lagringsrötter. Browserproven använder separat lokal workspace-databas och skapar syntetiska byggnader/filer. Äldre `ffu.db`, PDF-original, `.env` och externa driftmiljöer har inte ändrats eller migrerats.

Ny API och worker körs på `127.0.0.1:8000`, Vite på `127.0.0.1:5173`, uttryckligt `sources`-läge. Inga privata underlag skickades till OpenAI eller S3. API och frontend har startats och använts tillsammans mot PostgreSQL.

## Körda kontroller

| Kontroll | Resultat och verkligt bevis |
| --- | --- |
| Backendintegration, SQLite och PostgreSQL | 32/32 godkända på SQLite och 32/32 på PostgreSQL efter rättningen av native shutdown. [test_workspace.py](../bim-main/backend/tests/test_workspace.py), [test_model_conversion.py](../bim-main/backend/tests/test_model_conversion.py), [test_intelligence.py](../bim-main/backend/tests/test_intelligence.py), [test_maintenance.py](../bim-main/backend/tests/test_maintenance.py), [test_legacy_import.py](../bim-main/backend/tests/test_legacy_import.py). |
| Frontend typkontroll och produktionsbygge | `npm run typecheck` och `npm run build` passerade. PDF-worker är lokal byggartefakt; modell/PDF-kod lazy-laddas. Modellchunk ger storleksvarning. |
| Vitest | API/SSE/idempotens, triangelytträff och verklig PDF.js-transform testas med `npm test`. 9/9 godkända. |
| Browser A→B→A | [workspace.spec.ts](../bim-main/frontend/tests/e2e/workspace.spec.ts): verklig UI-uppladdning A, PDF-render, rektangel, kalibrering, känt 10 m-mått, problem med PNG, chatt/källa, uppladdning B, reload och synlig källtext från A. Serverns sparade versioner och citations jämförs. PASS. |
| Browser xeokit/PDF | [viewport.spec.ts](../bim-main/frontend/tests/e2e/viewport.spec.ts): faktisk mesh-rendering, objekt-/ytträff, fokus, snitt/dölj, annotations-undo/redo, serverns 2 m/4 m²/8 m samt zoom/rotation. PASS i separata prov; slutlig kombinerad körning nedan. |
| Lokal PostgreSQL-backup/restore | Verklig lokal workspace-snapshot återställd till ny isolerad SQLite-rot: **9 tabeller och 59 checksumverifierade blobbar**, radantal jämförda för varje tabell. Syntetiska browserdata, inte produktionsmigration. |
| Fryst kamerabild | Verklig PNG hämtas från serverbilaga, bytes jämförs med bild fångad vid ytträffen och avkodas. Kameran flyttas före spara; lagrad ursprunglig kamera återger bilden inom testets pixelmarginal. PASS i separat browserprov. |
| Desktop/mobil | Granskat vid desktop och 390 px bredd; ingen horisontell sidscroll eller sidexception i valda flöden. Bibliotek fälls ihop på smal vy. Inte ett fullständigt mobilacceptansprov. |
| Paketgranskning | `npm audit` körd, sju transitiva träffar via SDK:s verktygsberoenden. Ingen okontrollerad force-uppgradering/nedgradering utförd; se [beroenden](dependencies.md#paketgranskning-vid-implementation). |

Kommandon: backend `.venv/bin/python -m pytest -q tests`; PostgreSQL via `WORKSPACE_TEST_DATABASE_URL` till separat databas. Frontend `npm run typecheck`, `npm test`, `npm run build` och `npm run test:e2e`. [Utvecklingsguiden](development.md) innehåller full startkonfiguration.

## Konkreta fel som regressionerna fångade

- En senare färdig V3 får inte ersättas av en sent avslutad V2. Misslyckad import bevarar föregående användbara original och aktuella pekare.
- Förlorad lease, cancel och sen publicering/token får inte återöppna terminal status. SQLite behöver skrivlås eftersom FOR UPDATE ignoreras.
- Samma createRequestId/requestId med samma innehåll får ingen ny problem-/bilageidentitet; annan payload ger konflikt. Gamla entityRevision ger 409.
- Roterad PDF med CropBox och UserUnit 2 tappade skala/offset i PyMuPDF:s matris. Rotation nollställs enbart i minnesdokumentet för rätt metadata; originalbyte jämförs.
- Mätverktygets kontrollrad flyttade PDF:en efter första pointerdown. Kontrollraden reserveras före drag; kända mått verifieras efter rättningen.
- SDK:s typdeklaration angav ett exportnamn som saknades i runtime. SceneModel-importen verifierades med Vitebygge och verklig browserrendering.
- SDK:s ytpunkt hade mätbar avvikelse. Objektet väljs av SDK, sedan förfinas punkten mot verkliga trianglar och snittplan.
- Ritningsförslag måste behålla källversion, sida och fryst kalibrering. Geometriredigering skapar ny preview; dubbel accept publicerar ett resultat.
- Native ONNX shutdown kunde blockera efter färdigt PDF-resultat. Den isolerade processen fsync:ar resultat och avslutas uttryckligen; oanvänd layout/telemetri stängs av. Båda databassviterna kördes om med snävare tidsgräns.
- Backup får inte lyckas på checksumskadat original eller utelämna en refererad blob. Restore validerar mot databasens egna referenser och mål måste vara tomt.

## Inte verifierat / kvarvarande kvalitetsprov

Representativa kund-IFC:er för ARK/HVAC/VS/VA och ledningar, olika CRS/MapConversion, mycket stora filer, tids-/minnesbudget och licensväg för faktisk distribution. Egna genererade IFC-fixturer är riktiga filer men bevisar inte kundmodellernas kvalitet.

Liveanrop till OpenAI och verkligt S3-lager är inte utförda; mock-/adaptertester verifierar kontrakt, källa och cachebeteende. Ritningsmodellen är schematisk, granskningsbar och kalibrerad, inte generell färdig BIM-rekonstruktion. Rapportförslag utan belagd plats förblir Ej placerade. Lexikal sökning har ingen verifierad semantisk kvalitetsparitet; OCR/IFC-objektsretrieval i chatten ingår inte.

Docker-daemon saknades. Dockerfile/Compose är förberedda men containerbygge/start, extern TLS/cookie/SSE-proxy, fjärrbackup och produktionsdrift har inte körts. Lokal restore/import med syntetiska data ersätter inte slutmigration under skrivstopp. Ingen person-RBAC, full offlinefunktion eller fullständig mobilredigering verifieras här.

## Slutkörning

- Backend: **32/32 SQLite** (29,72 s) och **32/32 PostgreSQL 16** (33,45 s), med `WORKSPACE_JOB_TIMEOUT_SECONDS=15`. Processerna avslutades normalt. Sju/åtta native-/fitz-deprecationsvarningar, inga testfel.
- Efter sista fsync-förstärkningen i BlobStore: **6/6 fokuserade lagrings-/import-/modellförslagstester** godkända (10,12 s).
- Frontend: typkontroll och produktionsbygge godkända; **9/9 Vitest** godkända. Bygget rapporterar förväntade ignorerade use-client-direktiv och stor separat modellchunk.
- Markdown: **14 filer**, inga saknade lokala fil-/rubriklänkar i sista kontrollen; besluts-ID:n bevarades och parallella dokumentationsbeslut D-038/D-039 fick ingen kollision.
- Samlad Chrome/Playwright: **7/7 godkända** (1,5 min): utkast/sidbyte, renderfel/återstart, xeokit/förstaperson/fokus, PDF-mått/undo, fryst PNG/kamera, jämförelse/inpassning och A→B→A.
- Produktionsbygget serverat direkt av FastAPI på port 8000: **1/1 utökat revisionsflöde godkänt** (20,1 s i sista körningen), inklusive lokal PDF-worker, verkligt renderad källrevision efter omladdning och felaktig C som lämnar B aktuell.

En tidigare full PG-körning avbröts vid 28 tester eftersom en färdig PDF-process fastnade i ONNX native shutdown. Detta användes för felsökning och räknas inte som godkänd körning. D-048 beskriver den verifierade rättningen; de två 32/32-resultaten ovan kommer från omkörningen.

Sista riktade UI-rättningen visar misslyckad PDF-import som fel i stället för väntetext. A→B→felaktig C bevarar B som aktuell, och A:s chattkälla går fortfarande att öppna. Det utökade browserflödet passerade 1/1 efter ändringen; typkontroll och bygge passerade igen.

## UI-uppdatering efter referensbilden, 22 oktober 2026

D-049 genomfördes med en skalbyggare och en separat visuell granskare. Modell-, PDF- och jämförelseverktyg flyttades till centrerade flytande dockor i nederkant. Kontextkort, kompakt fönsterram, infällbart bibliotek och neutralare chatt granskades i verklig Chrome vid 1512×982, 960×800 och 390×844, även med bibliotek/problemformulär. Samtliga mobilverktyg och våningsval ryms utan horisontell dockscroll. Dubblerad statuscaption togs bort.

Slutlig fryst kod: **typkontroll PASS, 9/9 Vitest, produktionsbygge PASS och 7/7 Playwright** (1,6 min). Browserproven verifierar fortfarande kalibrerade mått, markeringar, exakt ytträff, kamera/PNG, revisionsinpassning, osparat-skydd och A→B→felaktig C→återöppnad källa A. En tidigare körning under pågående UI-redigering fick en sidomladdning i revisionsprovet; separat omkörning och hela slutkörningen passerade. Backendtester kördes inte om: backend, datamodell och API ändrades inte.

Skärmbilder sparades lokalt i `bim-main/.runtime/ui-redesign-model.png` och `ui-redesign-document.png`. Fjorton Markdownfiler kontrollerades utan trasiga lokala länkar; beslutsloggen har 49 unika ID:n.

## DESIGN.md-palett och Tektur, 22 oktober 2026

D-050: varmvit/beige, marinblå text och sparsam röd accent ersätter den gröna temapaletten. Tektur Variable 5.3.0 paketeras lokalt; fontlicensen följer med bygget. Flytande dockor och arbetsflöden från D-049 är kvar.

Verifierat på färdig kod: typkontroll PASS, **9/9 Vitest**, produktionsbygge PASS och **7/7 Playwright** (1,6 min). Visuellt granskade skärmbilder vid 1512×982 och 390×844; rätt typsnitt laddat, ingen horisontell sidscroll och modellens docka ryms helt (683/683 respektive 341/341 px). Lokala dokumentlänkar finns. Oförändrade tidigare byggvarningar om modellchunk/use-client samt tidigare npm-auditfynd. Backend och data ändrades inte.

Skärmbilder: `bim-main/.runtime/design-palette-1512.png` och `design-palette-390.png`.

## D-051 — B-symboler borttagna, 22 oktober 2026

Typkontroll och produktionsbygge godkända efter att symbolerna tagits bort från sidhuvud och chattsvar. Befintliga byggvarningar om chunkstorlek och ignorerade `use client` kvarstår. Full browser-svit kördes inte om för denna begränsade presentationsändring.

## D-052 — Anteckningsöversikt, 22 oktober 2026

Ny kod visar sparade modellproblem som rullbara bubblor med numrerade pins och röda SVG-ledlinjer. Filter gäller plan från objektmetadata, modellens disciplin och problemstatus. [model-notes.spec.ts](../bim-main/frontend/tests/e2e/model-notes.spec.ts) är det fokuserade browserprovet för T04/T06/T07.

Verifierat: **typkontroll PASS, 9/9 Vitest och produktionsbygge PASS**. Det förstärkta anteckningsprovet passerade **1/1 (20,8 s)**: synliga pins/linjer, kameraföljning, syntetiskt tvåplansurval, disciplin/status/reset, tomt läge, dölj/visa objekt, tangentbordsklick till informationskort och mobilvy utan horisontell sidscroll. Desktop 1512×982 och mobil 390×844 granskades visuellt. Testets andra våning är injicerad metadata på demoobjekt; provet ersätter inte kundmodell med flera discipliner.

Samtliga fyra befintliga viewportflöden passerade i riktade körningar: modellnavigation/fokus, fryst kamera/PNG, revisionsinpassning och PDF-annotationer/mått. PDF-provet kördes sist mot produktionsbygget direkt via FastAPI på port 8001 och passerade **1/1 (23,3 s)**. Tidiga parallella körningar fick krockande Playwright-loggfiler; en senare PDF-körning avbröts av utvecklingsserverns omladdning under kodändring. Separata outputmappar och färdigt bygge gav godkända omkörningar.

All testdata skapades i separat SQLite-/blobrot under `/private/tmp/bim-model-notes-verification`, med API på 8001 och Vite på 5174. Tidigare byggvarningar om stor modellchunk och ignorerade `use client` kvarstår. Backend/API är oförändrade; backendtester och hela browser-sviten utöver dessa fem flöden kördes inte om. Skärmbilder: `/private/tmp/bim-model-notes-desktop.png` och `/private/tmp/bim-model-notes-mobile.png`.

## D-054 — Kompakta kommentarer, 22 oktober 2026

Mindre bubblor och diskretare SVG-ledlinjer bakom transparent modellcanvas, samt smalare rundat **Kommentar**-kort med status i hörnet, bildminiatyr och samlad **Underlag**-del i kort/formulär. Dokumentrevision/sida, bilagelänkar och sparvägar är oförändrade.

Verifierat på färdig kod: **typkontroll PASS, 9/9 Vitest, produktionsbygge PASS**. Det utökade [anteckningsprovet](../bim-main/frontend/tests/e2e/model-notes.spec.ts) passerade **1/1 (24,0 s)** mot produktionsbygget via FastAPI på port 8001: SVG under canvas, tunna linjer, mindre bubblor, kort 240 px/220 px på mobil, rundning/skugga, status i hörnet och en Underlag-sektion med både källa och PNG. Källklick öppnade exakt dokumentrevision/sida och sparade problem var oförändrade. Filter, tangentbord, dölj/visa och kameraföljning passerade fortsatt.

Platsbild-/kameraprovet passerade **1/1 (20,2 s)** efter att modellens initiala laddningsväntan ökats från 15 till 45 s, samma som anteckningsprovet. Första körningen nådde 15-sekundersgränsen trots att modellen syntes i felbilden. Ingen produktkod ändrades för detta testfel.

Visuell kontroll: 1512×982 och 390×844; linjer skyms av täckande modellgeometri, kompakt kort och ingen horisontell sidscroll. Bilder finns i `/private/tmp/bim-compact-overview.png`, `/private/tmp/bim-compact-inspector.png` och `/private/tmp/bim-compact-mobile.png`. Separat SQLite/blobrot: `/private/tmp/bim-compact-notes-verification`; inga vanliga projektdata användes. Sex ändrade docs har kontrollerade lokala länkar; D-001–D-054 är unika. Befintliga byggvarningar om modellchunk och `use client` kvarstår. Backendtester och hela browser-sviten kördes inte om.

## D-053 — Utvecklingsdata, 22 oktober 2026

[Dataleveransen](../bim-data/README.md) hämtade 54 originalfiler, 1 085 792 227 byte. Samtliga hämtningar kompletta; 27 av 28 IFC-filer parsas. Dental Clinic MEP har matchad källhash men reproducerat IfcOpenShell-parserfel, redovisat i [kontrollrapporten](../bim-data/reports/validation-summary.md). Validatorns exitkod är därför 1, inte ett helt grönt parserresultat.

Godkänt: åtta fokuserade scriptregressioner enligt [testlogg](../bim-data/reports/script-tests.log), offline återkörning med 54 hashverifierade skippar, sju SKR-skalprov och nio oberoende längdenhetsstickprov. [Leveranskontrollerna](../bim-data/reports/delivery-checks.json) granskar originalhashar, urval, registrerade källor, bevarade fråge-ID/fält, holdout, A/B-låsning och dokumentlänkar. Ingen extra projektmodell hämtades.

329 aktiva IFC-frågor; 25 granskade med 13 verified, 3 inconsistent, 7 assumption_required och 2 not_checked. LTU: 10/11 CSV-rader mappade; namn-/materialskillnader bevarade. Sex PDF/20 sidor renderade; 16 sidor saknar extraherbar text. Alla SKR-sidor och Ekerö fysisk sida 2/3 visuellt lästa. OCR, visuell IFC-federation, full geometri/prestanda, appimport, liveAI och A/B-jämförelse är inte körda. Dataleveransen ändrade ingen appkod och körde inte om appens backend-/frontend-/browsertester. [A/B-protokollet](../bim-data/docs/ab-test.md) är förberett; förbättrad BIM-sökning/variant B återstår.

## D-055 — Anteckningar bredvid objektlistan, 22 oktober 2026

Anteckningsbubblorna flyttas bredvid öppen objektlista på desktop och smal vy; objektlistan rullar ovanför filterkortet. Stängning återställer placeringen; SVG-ändpunkterna räknas om även utan kamera- eller storleksändring. Modellankare, filter och D-054:s lagerordning behålls.

Verifierat på färdig kod: **typkontroll PASS, 9/9 Vitest och produktionsbygge PASS**. Utökat [anteckningsprov](../bim-main/frontend/tests/e2e/model-notes.spec.ts) för T04/T06/T07 passerade **1/1 (26,4 s)** mot byggd frontend via FastAPI på port 8001. Geometriska kontroller bekräftar att objektpanelen varken överlappar bubblorna eller filterkortet på desktop 1512×982 och mobil 390×844. Musklick öppnar rätt anteckning, linjer följer öppning/stängning utan kamerarörelse och normal placering återställs. Sparade problem är oförändrade.

Båda skärmbilder visuellt granskade: `/private/tmp/bim-object-notes-desktop.png` och `/private/tmp/bim-object-notes-mobile.png`. Första provet frigjorde bubblorna men visade mobil överlappning vid filterrubriken; objektlistans höjd begränsades och den utökade kontrollen passerade därefter. Separat SQLite/blobrot: `/private/tmp/bim-object-notes-verification`. Sex docs har 207 kontrollerade lokala länkar utan fel. Tidigare byggvarningar om modellchunk/use-client kvarstår. Backendtester och hela browser-sviten kördes inte om.


## D-056 — Tråd till högerkortet, 22 oktober 2026

Typkontroll, 9/9 Vitest och produktionsbygge passerar. Utökat browserprov kontrollerar tråd från prick till högerkortets nederkant, borttagen vänsterkopia och återställning vid stängning. Browserprovet passerade **1/1 (33,5 s)** mot produktionsbygget via isolerad FastAPI/SQLite på port 8001, rot `/private/tmp/bim-right-thread-verification`. Kontroll av kortets exakta ändpunkt, borttagen vänsterkopia, återställning, övriga filter-/objekt-/källflöden samt mobil passerade. Desktopbilden `/private/tmp/bim-compact-inspector.png` granskades: sammanhängande tråd från prick till högerkort. En initial typkontroll hittade en nullable DOM-referens; den rättades och typkontroll/bygge passerade igen. Befintliga byggvarningar kvarstår. Backendtester och full browser-svit kördes inte om för denna UI-ändring.


## D-057 — Högerställd problemlista, 22 oktober 2026

Typkontroll, 9/9 Vitest och produktionsbygge passerar. Utökat browserprov passerade **1/1 (37,0 s)** mot produktionsbygget på isolerad port 8001 och SQLite/blobrot `/private/tmp/bim-right-column-verification`. Högerplacering, trådlager över canvas, gemensam trådstart, detaljkort utan dubblett, återställning, objektlista och tidigare filter-/källflöden passerade på desktop och mobil. Skärmbilder vid 1512×982 och 390×844 granskades. Befintliga byggvarningar kvarstår. Backendtester och hela browser-sviten kördes inte om.

## D-059 — Chattkontext och modellsökning, 22 oktober 2026

**Godkänt på slutkod:** `npm run typecheck`, `npm test` (14/14 i fyra filer, varav fem nya urvalsprov), `npm run build` samt `.venv/bin/python -m pytest -q tests` (37/37). Backendens nya prov täcker blandat PDF-/modellscope, tom/explicit lista, främmande och arkiverat underlag, sparad modellrevision/återspelning och modell-/PDF-prompt med mockad OpenAI. Åtta befintliga Swig/PyMuPDF-varningar och byggvarningar om `use client`/stor modellchunk kvarstår.

[chat-context.spec.ts](../bim-main/frontend/tests/e2e/chat-context.spec.ts) använder helt avgränsade API-fixturer och verklig PDF/WebGL. Slutkörning på färdig kod: `rtk playwright test tests/e2e/chat-context.spec.ts --workers=1` → **5/5 godkända, 87,3 s**. Proven omfattar aktiv äldre PDF-revision, utkastfrysning, öppna flikar, hela projektinnehållet inklusive oladdade modeller/oöppnade dokument, eget/tomt urval och mobilgränser. Historikprovet gör en verklig geometrisk träff i B, öppnar modellkälla A, väljer rätt objekt och skickar A i nästa fråga; nytt problem ärver ingen gammal plats/bild. Femte provets 503 vid A-hämtning behåller faktisk B-modell och skickar B-kontext.

Browserproven ändrar inga vanliga projektdata. Första försökets Chrome-start blockerades av OS-sandboxen; eskalerad lokal körning fungerade. En 15-sekundersväntan räckte inte för software-WebGL; modellväntan följer nu projektets befintliga 45-sekundersmönster. Desktopbilder av projektväljaren och modellväljaren granskades: `/private/tmp/bim-chat-context-project-picker.png` och `/private/tmp/bim-chat-context-model-picker.png`. Mobilprovet kontrollerar 390 px utan horisontellt overflow eller utanförliggande brickor.

**Verkliga data, endast läsning:** `service.retrieve` mot lokal PostgreSQL/DigitalHub hittade arkitekturens 3 registrerade IFC-våningsplan och 1 013 konverterade objekt. Hela projektets fråga hittade alla fyra disciplinmodeller utan att ladda deras geometri. Två läsningar tog tillsammans cirka 4,34 s i detta enskilda prov; det är ingen lastmätning. Ingen ny chatt eller testprodukt skapades i den vanliga arbetsytan. LiveAI, semantisk sökning, OCR, full IFC-semantik och A/B-kvalitet är inte verifierade här.

**Lokal drift:** uppdaterat API kör på port 8001 med samma lokala PostgreSQL/blobrot och `WORKSPACE_RUN_WORKER=0`. Befintligt API/worker på 8000 lämnas igång eftersom tre modellkonverteringar pågår. Vite på den befintliga adressen `http://127.0.0.1:5173` startades om med `BACKEND_URL=http://127.0.0.1:8001`; hämtning av DigitalHub-workspace via nya API:t verifierar fyra modeller. Normal start enligt utvecklingsguiden är fortsatt port 8000. Hela äldre browser-sviten, containerdrift och nya produktions-/lastprov kördes inte.

Slutlig Chrome-kontroll mot den vanliga lokala appen verifierade automatisk arkitekturbricka, fyra valbara färdiga modeller i **Allt projektinnehåll** och inga `pageerror`. Skärmbilden `/private/tmp/bim-chat-context-digitalhub-live.png` granskades visuellt. Ingen fråga skickades; tidigare sparad chatthistorik återlästes som den var.

Dokumentkontroll: nio ändrade guider, 309 lokala länkar utan fel och unika D-058/D-059. Ingen databas-/API-schemamigrering, omimport eller ny paketinstallation krävdes.


## D-060 — Demostädning och verkliga browserunderlag, 22 oktober 2026

50 verifierade demo-/testbyggnader med 83 dokument rensades efter full backup och kopia av lagringsroten. En verklig restore till separat tom rot jämförde alla tabellantal och 119 refererade filer; [återställningsprovet](../bim-data/reports/cleanup-restore-check.json) passerade. Senare användarskapade kommentarer i DigitalHub behölls. Normal migrering återskapar inte demo; dev-endpoints är avstängda.

**Kodkontroller:** 38/38 backendtester passerade på SQLite (31,55 s; åtta native/fitz-varningar), [logg](../bim-data/reports/workspace-tests.log). Ny seed-regression verifierar tom databas efter migrering/omstart och explicit idempotent testseed. Fem geometritester inkluderar millimeter, gemensamt origo, delad representation med 90° roterad instans och miljonmeters-offset jämförd med separat world-coords-referens. Frontend: typkontroll PASS, 14/14 Vitest PASS och produktionsbygge PASS; vanliga use-client-/chunkvarningar kvar. [Typkontroll](../bim-data/reports/workspace-typecheck.log), [Vitest](../bim-data/reports/workspace-frontend-tests.log), [bygge](../bim-data/reports/workspace-build.log). Pythonkompilering passerade med backendens Python 3.11 och cache i /tmp; första försök med systemets Python 3.9 stoppades av skrivskyddet för dess standardcache. Ingen kodändring behövdes för detta.

**Import:** 26 modeller och sex PDF-original har importerats genom vanlig multipart-API till 19 källseparerade arbetsytor. [Importstatus](../bim-data/reports/workspace-import.md) och [appaudit](../bim-data/reports/workspace-audit.md) anger faktiskt slutläge, versions-/originalhashar, artefakthashar och objektvarningar. Dental Clinic MEP:s kända parserfel och LTU:s egenskapsdefinitions-IFC är uttryckligt överhoppade. Frågor/facit har inte importerats som källtext.

**Konvertering:** två tillfälliga extra workers hjälpte den första importen. De tre återstående stora Sixty5-jobben avbröts kontrollerat via API, egna subprocess-ID:n verifierades innan de stoppades och nya jobb köades på samma oföränderliga versioner. Den nya iteratorn återanvänder lokal geometri, tillämpar varje meterbaserad placeringsmatris och roterar en gång till Y-up. Ett avgränsat geometri-only-prov för el gav 19 875 objekt/12 426 434 trianglar på 28,63 s, [provrapport](../bim-data/reports/iterator-probe.json); det inkluderar inte egenskaper, normaler, JSON eller publicering. Tidigare create_shape/world-coords-körning hade inte slutfört el efter över 18 minuter. Ordinarie profil och omkörning använder en worker med 1 800 s jobbtak.

**Faktiskt browserprov:** native Chrome på 127.0.0.1:5173 visar DigitalHubs verkliga arkitektur med 1 013 objekt och arkitektur som enda initialt synliga modell. Projektlistan innehåller de numrerade källprojekten. Källversioner och disciplinval är synliga; användarens egna problem/aktivitet stördes inte för ytterligare UI-prov. Detta intygar inte visuell samordning av samtliga discipliner, PDF-interaktion, mobilminne/FPS eller full A/B-kvalitet. D-059:s separata metadataåtkomst är inte samma sak som full semantisk BIM-sökning.

**Kvarstående gränser:** 20 PDF-sidor, varav 16 saknar sökbar text; ingen OCR tillförd. Form-/CRS-varningar ska läsas per objekt i appauditen. Stora Sixty5-artefakter kan kräva mycket browserminne; aktivera extra discipliner en i taget. Ingen full browser-svit kördes mot den rensade vanliga arbetsytan, eftersom den skulle skapa nya syntetiska testbyggnader. Ingen ny PostgreSQL-testsvit, liveAI, S3, container- eller mobil-/lastkörning gjordes i detta steg. A/B-frågorna är förberedda; jämförelsen är inte körd.

**Slututfall:** 32/32 ready, samtliga index ready, 32 originalhashar och 26 artefakthashar godkända; 19 arbetsytor och inga gamla demo-/testbyggnader återfunna. 24 geometri-/CRS-varningar: DigitalHub 4, Sixty5 arkitektur 1 och konstruktion 19. Omkörningen gav Sixty5 el 19 875, ventilation 12 034 och rör/VS 22 703 objekt utan extra varningar. Alla sju appauditkontroller passerade. Leveransens 19/19 relations-/hash-/dokumentlänkkontroller passerade. Ingen pågående import återstår; vanlig worker är kvar för nya uppladdningar.

## D-066–D-068 — B0–B1, 22 oktober 2026

**Backend:** `WORKSPACE_TEST_DATABASE_URL='' .venv/bin/python -m pytest -q tests` → **62/62 PASS, 78,88 s**. Samma fullsvit med separat lokal PostgreSQL-databas `bim_b0b1_20261022_test` → **62/62 PASS, 79,59 s**. SQLite och PostgreSQL kördes parallellt mot isolerade testmål. Därefter preciserades söktäckningen med explicit `index-unavailable/indexStatus` för felat PDF-index; samtliga sju sökprov passerade på sista backendkoden, 9,05 s. Åtta befintliga Swig/PyMuPDF/fitz-varningar kvarstår; inget liveAI/S3-anrop gjordes. Initialt fanns ingen global pytest-binär; körning via projektets venv fungerade.

Nya [sökprov](../bim-main/backend/tests/test_search_evidence.py), [historikprov](../bim-main/backend/tests/test_workspace_history.py) och [generationsprov](../bim-main/backend/tests/test_model_generations.py) verifierar objekt-/projektscope, Ej placerad, explicit tom lista, falskt PDF-objekt, frysta metadata/anteckningar före ranking, PDF-kommentar/textstatus, generationsbunden källa/plats efter omkonvertering, sena/felade/avbrutna publiceringar, old-answer replay efter radering, 409/idempotens/samtidighet, historiska bilagebyte samt explicit schema1→2 och gammal backup→uppgraderad kopia. Fake OpenAI bekräftar att tidigare assistentutdrag inte kringgår nytt tomt scope. Resultaten bevisar B0/B1-mekanik, inte full IFC-semantik, revisionsdiff, OCR eller rankingkvalitet.

Två fel hittades under integrationen och rättades: ett äldre test använde revision 1 efter en bilageändring som nu korrekt höjer parentrevisionen; samtidig create kunde feltolka en ny aktiv snapshot som retired request. Skapande serialiseras och retired issue/annotation kontrolleras mot tombstones. Dokumentreferenser med olika requestId får fortsatt inte bli identiska aktiva dubbletter. De berörda proven och slutliga fullsviterna passerade därefter.

**Frontend på slutkod:** `npm run typecheck` PASS, `npm test` **15/15 PASS**, `npm run build` PASS. Tio isolerade Playwright-regressioner **10/10 PASS, 1,7 minuter**, med verklig PDF/WebGL och fullständigt interceptade HTTP-fixturer: aktivt/öppet/projekt/tomt scope, gammal modellkälla och felad hämtning, objekt→anteckning→ändring→sparad källa→reload, fryst/borttagbart objekturval och anteckningsval, legacy-generation, G2→G1→verklig capture med generationsbunden plats/källa, arkiverad PDF/modell utan aktivt register samt sent söksvar efter konversationsbyte. Output `/private/tmp/bim-b1-mocked-playwright`. Ett tidigt browserprov hittade saknad objektcallback genom lazy-hosten och felad staging vid byte inom samma version; båda rättades före slutkörningen. Befintliga byggvarningar om `use client` och stor modellchunk kvarstår. Testpreview 4188 stoppades efter körningen.

**Verkligt browser–API-prov:** [evidence-live.spec.ts](../bim-main/frontend/tests/e2e/evidence-live.spec.ts) → **1/1 PASS, 37,0 s totalt** mot sista produktionsbygget, isolerad FastAPI/SQLite på port 8012 och `/private/tmp/bim-b0b1-live-e2e`. Alla API-anrop är verkliga; endast tydligt syntetiskt demounderlag används. Objektlistval → Sök om objektet med exakt version/generation → Sök utan AI → sparat källutdrag → ändra/radera anteckning → aktuell sökning utesluter den → reload → gammal källa visar ursprunglig låst revision. Inga pageerrors. Browseroutput separeras i `/private/tmp/bim-b1-live-playwright-final` efter en första kollision mellan parallella Playwright-körningars tracekatalog. Desktopbild `/private/tmp/bim-b1-live-api.png` och isolerade desktop-/mobilbilder `/private/tmp/bim-b1-evidence-desktop.png` respektive `...mobile.png` granskades visuellt.

**Lokal schemaövergång:** full schema-1-backup med 60 refererade filer återställdes till separat tom SQLite-rot och uppgraderades där först. Samtliga 32 versioners originalhash/lagringsreferens och alla 11 befintliga Entity-data jämfördes lika. Den vanliga PostgreSQL-installationen kontrollerades mot exakt samma tabellsnapshot före och efter stopp av gamla API/worker; inga jobb pågick och inga data hade tillkommit. Explicit uppgradering till schema 2 skapade två kända anteckningsbaslinjer. Originalversioner, entitydata och antal bevarades. Backup och JSON-kontroller finns under `bim-main/.runtime/backups/b0b1-before-upgrade-wadt26nf/` (`workspace.zip`, `restore-check.json`, `upgrade-check.json`); återställd kopia under `/private/tmp/bim-b0b1-restore-a215c0e437/workspace`.

Nya API/worker kör på vanliga port 8000 med samma dataprofil, sources-läge och dev-endpoints av. Port 5173:s API-proxy verifierades. Läsande sökprov hittade båda befintliga anteckningarna med rätt revisionskälla (2,25/2,31 s i dessa två enskilda läsningar; ingen lastmätning). Inga testbyggnader eller nya chattmeddelanden skapades i vanliga projekt. Inga gamla separata workers återfanns.

**Återstående:** B2–B5, full T15/A/B-kvalitet, full N04/N05, OCR/nya filformat, faktisk kronologisk modelljämförelse, liveAI/S3, container- och lastprov. D-059 är protokollets avsedda A; någon A/B-körning eller påstådd förbättring skapas inte av denna leverans. De kompletta äldre browserfallen utöver riktade regressionsprov kördes inte om.

**Dokumentkontroll:** 443 lokala länkar, ankare och källradreferenser i 14 ändrade guider passerade; D-066/D-067/D-068 definieras exakt en gång. Rensningsskriptets schema-1-spärr Pythonkompilerades utan fel; själva rensningen kördes inte. Den isolerade API-testservern 8012 stoppades efter godkänt liveprov; vanliga appen 8000 lämnades igång.

## D-069 — AI-läge från konfiguration, 22 oktober 2026

**Före ändringen:** läsande API-kontroll gav `/status` 200 med workspace/schema 2 och `/api/v1/capabilities` 200 med `aiMode=sources`. Startscriptet tvingade `sources` trots befintlig API-nyckel i rätt `.env`. Installerad dotenv och backendkod bekräftar att processmiljön vinner över `.env`, som läses vid processstart. Inget nyckelvärde dokumenteras.

**Ändring:** scriptets AI-export tas bort; uttryckligt lokalt `openai` väljs i konfigurationen. Generiskt standardläge är fortsatt `sources`. Befintlig API-nyckel bevaras. Inga nya paket, schema-/retrievaländringar eller modellbilder införs.

**Efter omstart:** samma lokala dataprofil svarar med `/status` 200, schema 2, och `/api/v1/capabilities` 200, `aiMode=openai`. Samma kapacitet verifierades genom frontendproxyn på port 5173. Detta verifierar aktiverad konfiguration.

**Verklig AI-chatt med syntetiskt underlag PASS:** isolerad tillfällig SQLite och två uttryckligt syntetiska rör-/kopplingsobjekt kördes genom appens verkliga SSE-väg med TestClient. HTTP 200, `completed`, `mode=openai`, tre citationer; genererat svar anger en `IfcPipeSegment` och en `IfcPipeFitting` med hänvisning [1]. Körning 3,24 s. Nyckel/autentisering och kodens modellreserv `gpt-5.5` fungerade i detta prov. Rapport `/private/tmp/bim-ai-chat-smoke-report.json`, harness `/private/tmp/bim-ai-chat-smoke.py`. Inga vanliga projektdata/databasändringar eller DigitalHub-underlag användes i det externa anropet.

**DigitalHub: första provet avvisat, senare granskat omprov PASS.** Automatisk godkännandegranskning avvisade det första försöket före körning eftersom det skulle skapa chatthistorik och skicka BIM-härledd projekttext till OpenAI utan belagd tillåtelse för innehåll/mottagare. Ingen chatt skapades eller skickades i det avvisade anropet; detta var ingen API-/nyckelfunktionstörning.

Inför omprovet verifierades att den aktuella VA-versionens SHA-256 var byteidentisk med versionslåst publik MIT-licensierad IFC-Bench-källa i [källregistret](https://huggingface.co/api/datasets/sylvainHellin/ifc-bench/tree/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/digital_hub?recursive=false): `0b1d6b0abd8d4cc3f5f798c7581bed2b39b40110ba6348d5470bbef646cfed79`. Ny automatisk granskning godkände omprovet med denna belagda publika proveniens. Endast detta publika modellunderlag användes; `includeNotes=false`, inget valt problem och ny historik. Inga privata anteckningar eller tidigare samtal skickades.

En tydligt märkt konversation ”Verifiering: publik Digital Hub · rör”, ID `75016f66-f038-40a5-a720-1b51e9de6c64`, skapades. Verklig lokal chatt gav HTTP 200, `completed`, `mode=openai`, sex citationer på 2 253 ms. Svaret anger **504 IfcPipeSegment och 411 IfcPipeFitting**, uttryckligen konverterade objekt i modellen, med källa [1]. Rapport `/private/tmp/bim-public-digitalhub-ai-report.json`. Detta verifierar avgränsad verklig modellåtkomst och generering; ingen blockerad teståtgärd återstår för detta omprov.

**Exakt ursprungsfråga PASS:** samma publika modell och märkta provkonversation fick ”ser du problemet med rören”, fortsatt utan anteckningar/valt problem och med endast föregående neutrala antalfråga som samtalskontext. `completed`, `mode=openai`, sex citationer på 4 865 ms. Svaret anger att något specifikt rörproblem inte kan beläggas av underlaget; källorna visar metadata/antal utan stöd för kollisioner, fel lutning eller avvikelser. Rapport `/private/tmp/bim-public-pipe-question-ai-report.json`. Ingen huvudprompt eller chattkod behövde ändras. Totalt verifierades två publika DigitalHub-anrop och ett isolerat syntetiskt AI-anrop; resultaten intygar inte generell geometrisk feldiagnos.

Återläsning av provkonversationen bekräftade att båda assistentsvaren var sparade med `completed`, `mode=openai`, sex citationer och utan den lokala råkällutdragsfallbacken.

Inga nya resultat för full backend-/frontend-/browser-svit anges för D-069. Skannad ritningsförståelse, visuell rörbedömning, kollisionsanalys, liveS3, container-/lastprov och A/B-kvalitet återstår.

## D-070 — Svenska rörfrågor, 22 oktober 2026

`search._query_terms` filtrerar vanliga svenska frågeord och utökar sju uttryckliga rörformer med `IfcPipeSegment`/`IfcPipeFitting`. Gemener `du` slutar ge poäng på sanitetsobjektens tekniska `DU`-egenskap; versalt `DU` är fortsatt sökbart. Scope, frysta underlag, befintliga ordpoäng och högst sex träffar består.

**Fokuserade sökprov PASS:** `rtk proxy .venv/bin/python -m pytest -q tests/test_search_evidence.py` → **9/9 PASS, 7,92 s**, sju befintliga SWIG-deprecationsvarningar. Två nya tester kontrollerar exakt användarfråga/rörformer utan WC-/handfatsbrus samt bevarad PDF-/anteckningssökning; befintligt objektscope-prov utökades med stoppordsfråga. Explicit tekniskt `DU` och fråga med enbart stoppord kontrolleras. Första körningen hade ett felaktigt testantagande om att bara WC hade `DU`; även handfatet har egenskapen. Assertionen rättades och slutkörningen passerade.

**Läsande DigitalHub-prov PASS:** vanliga lokala API:t gav HTTP 200 för exakt ”ser du problemet med rören” inom VA-revision `0d09d08c-a2be-4c77-883b-9f2f076ffc7e`. Sex träffar: modellöversikt, en `IfcPipeFitting` och fyra `IfcPipeSegment`; inga sanitetsobjekt. Rapport `/private/tmp/bim-pipe-search-report.json`. Sök-endpointen läser fryst databasunderlag; ingen chatthistorik skapades och inget externt AI-anrop gjordes.

**Full backendregression PASS:** `WORKSPACE_TEST_DATABASE_URL='' rtk proxy .venv/bin/python -m pytest -q tests` → **64/64 PASS, 37,46 s**, åtta befintliga varningar (SWIG-deprecations och fitz FutureWarning i ritningsprovet). Isolerad SQLite; PostgreSQL-, frontend- och browser-sviter kördes inte om för denna avgränsade backendrättning. Rättningen verifierar avgränsad termmatchning, inte full IFC-semantik, generell frågeförståelse, fysiska rörfel eller representativ A/B-kvalitet.

**Dokumentkontroll D-069/D-070:** 298 lokala länkar/ankare i åtta ändrade guider utan fel; besluten definieras en gång vardera och nästa mall-ID är D-071. Historiska körresultat och deras avgränsningar bevaras.

## D-074 — Omfördelad Git-import

Efter första lyckade pushen enligt D-073 bad användaren att 20 backendcommits dateras igår. Ny fördelning: **20 backendcommits den 21 oktober och 27 övriga den 22 oktober, totalt 47 på main**, Europe/Stockholm. Ursprungliga 45 commits bevaras i lokal `backup/import-20261022` och `/private/tmp/Byggblick-before-redate-20261022.bundle`. Ny kedja byggs med separat index, utan ändring av arbetsfiler. Fjärruppdateringen låses till den tidigare kontrollerade `main`-committen med explicit lease.

Fyra frontendfiler tillkom som ändringar under den första pushen: ChatPanel, API-/källtyper samt ärendechattens browserprov. De ingår i nya importen. Typkontroll och **15/15 frontendtester PASS** på nytt underlag; produktionsbygget **PASS, 5,72 s**, med samma tidigare byggvarningar. Backendens 71 godkända tester är oförändrat underlag. Det tillagda browserfallet kördes inte av Git-importarbetet; annan funktionsverifiering redovisas separat.

Slutkontroll omfattar 47 icke-tomma commits, 20 gårdagscommits med enbart `bim-main/backend/` och 27 dagens commits, lika författar-/committider, korta meddelanden, samtliga versionshanterbara filer utan hemligheter, bevarad backup och identisk lokal/fjärr-main. D-073 nedan är den första, ersatta fördelningens körhistorik.

## D-073 — Git-import, 22 oktober 2026

Användaren beställde 40–50 kortnamngivna commits idag med hela repot inklusive backend och GitHub-koppling. Lokal projektrot saknade `.git`; `git ls-remote https://github.com/Ravi0Sharma/Byggblick.git` lyckades och visade inga refs. Ny `main` och `origin` skapas utan ersatt historik. GitHub CLI saknade inloggad användare; Git använder separat `osxkeychain`, så CLI-status ensam bevisar inte pushåtkomst.

Importplanen delar alla 196 versionshanterbara filer i exakt 45 icke-tomma grupper utan överlapp eller rest. Samtliga författar-/committider väljs inom 22 oktober 2026 i Europe/Stockholm, jämnt från 09:00 till förberedelsen. Det är importmetadata för befintlig kod, inte rekonstruerade arbetstider. Varje fil hashkontrolleras före commit. Kontroll mot befintliga lokala hemliga värden och vanliga token-/privatnyckelformat gav inga träffar; inga hemliga värden skrevs ut. `git check-ignore` bekräftade undantag för `.env`, `ffu.db`, venv, node_modules, dist, rådata, stora IFC-/PDF-bearbetningar och pytestcache. `req.md`, `DESIGN.md` och båda miljöexemplen ingår.

Körda appkontroller på importerat underlag:

- Backend `.venv/bin/python -m pytest -q tests`: **71/71 PASS**, 43,92 s; åtta befintliga SWIG-/fitz-varningar.
- Frontend `npm run typecheck`: **PASS**. `npm test`: **15/15 PASS**, fyra testfiler. `npm run build`: **PASS**, 3,95 s.
- Byggets befintliga `use client`-varningar och modellchunk över 500 kB kvarstår.

Inga appkodändringar behövdes för importen. Browser/E2E, separat PostgreSQL-körning, datakitets fulla validering, externa AI-anrop och containerdrift kördes inte om. Importkontrollerna ersätter inte dessa prov eller tidigare dokumenterade kvalitetsluckor. Lokala databaser, hemligheter och stora datafiler raderas eller flyttas inte.

## D-071 — Läsande ärendeaudit, 22 oktober 2026

Lokal workspace-/meddelande-API lästes utan ändring eller externt AI-anrop. Byggnaden hade två ärenden: ett på Arkitektur (pågår), ett på Ventilation (öppet). För ”jag rapporterad ett problem ser du det” innehöll sparat scope båda revisionerna men citationerna var tomma. För ”vilka raporterad problem ser du?” innehöll Arkitektur-scope en revision men citationerna var också tomma. Användarens sparade svarstext angav ändå [1] och dialogen som källa.

Kodläsning: `rank_frozen` kräver ordpoäng även för ingående ärenden. `main.stream_message` skickar bara rankade utdrag och tidigare användarfrågor, inte hela ärendelistan; uppmaningen att använda [1] saknar uttrycklig tomkällehantering. `ChatPanel` kan göra okända nummer till vanliga ankarlänkar. Detta belägger saknade ärendekällor och syntaktiskt ostyrkta hänvisningar; det bevisar inte något fysiskt rörfel.

Auditrapport: `/private/tmp/bim-issue-chat-audit.json`. D-071:s förbättringar är planerade, ingen appkod ändrad. Inga nya backend-, frontend-, browser-, PostgreSQL- eller liveAI-prov körda. Tidigare godkända prover behåller sin ursprungliga omfattning.

## D-072 — Ärendechatt och källkontroll, 22 oktober 2026

**Backend slutkod PASS:** full `WORKSPACE_TEST_DATABASE_URL='' rtk proxy .venv/bin/python -m pytest -q tests` → **71/71, 56,47 s** på isolerad SQLite. Samma fullsvit med separat PostgreSQL `bim_d072_20261022_test` → **71/71, 62,12 s**. Åtta befintliga SWIG-/fitz-varningar. Sju nya fall i [test_issue_chat.py](../bim-main/backend/tests/test_issue_chat.py) provar båda ursprungsfrågorna, titel utan ordträff, fil-/projekt-/objektscope, tomt scope, avstängda anteckningar, totalantal/limit, explicit valt ärendes revisionskälla, historik efter ändring/radering, påhittat källnummer och falsk numerisk URL samt cancel under providerbuffring. Alla externa AI-klienter är fake i dessa tester.

En första riktad körning hade två äldre förväntningar som nu ändrats uttryckligt: tom evidens ska inte längre göra ett AI-anrop; valt problem får en egen ärenderevisionskälla utöver filtrerade dokumentkällor. Tester preciserades utan att ta bort dokument-/historikskyddet. Efter tillagt buffert-cancelprov passerade båda fullsviterna ovan.

**Frontend PASS:** `npm run typecheck`, **15/15 Vitest**, `npm run build`. Byggvarningar om ignorerat use-client och stor modellchunk kvarstår. Sista justeringen visar även totalantal/visat antal vid Sök utan AI; typkontroll/produktionsbygge passerade och byggd entry `index-BymqTyyM.js` kontrollerades innehålla fältet.

**Chrome PASS:** sju [chat-context-fall](../bim-main/frontend/tests/e2e/chat-context.spec.ts), fem [object-evidence-fall](../bim-main/frontend/tests/e2e/object-evidence.spec.ts) och ett nytt [verkligt ärendeflöde](../bim-main/frontend/tests/e2e/issue-chat-live.spec.ts): **13/13 unika fall**. Chat-context + nytt liveflöde 8/8 på 1,2 min; objektregressioner 5/5 på 1,4 min. De befintliga HTTP-fixturerna är helt mockade. Nya liveflödet använder verklig API/worker/SQLite/PDF.js med två syntetiska dokument och ärenden på separat port 8014: skapa → lista utan ordträff → byt ärendescope → klicka revisionskälla → ändra/radera → reload → öppna gammal revision → byt dokumentflik → tomt scope. Inga pageerrors eller mobiloverflow. Efter sista totalantalsjusteringen passerade samma livefall igen 1/1, 17,8 s, inklusive Sök utan AI:s antal. Output under `/private/tmp/bim-d071-playwright`, `/private/tmp/bim-d072-object-playwright` och `/private/tmp/bim-d072-final-live`. Mobilbild `/private/tmp/bim-d071-issue-chat-mobile.png` visuellt granskad; ärendeurval och knapp ryms.

**Vanliga lokala appen uppdaterad:** API/worker startades om med samma dataprofil efter kontroll att inga jobb eller DigitalHub-svar pågick. Schema 2 och frontendproxy 5173 fungerar, AI-konfigurationen kvar som openai. Läsande search-prov på exakt ”vilka raporterad problem ser du?” ger queryKind=issues: Arkitektur/linked hittar ett ärende; project hittar två, med rätt titel/status/plats/revision. Ärendeobjekt och antal konversationer var identiska före/efter. Rapport `/private/tmp/bim-d072-live-read-report.json`. Inga vanliga projektanteckningar skickades externt och ingen testchatt skapades i vanliga projekt i detta steg.

**Gränser:** nummerkontrollen intygar referensidentitet, inte semantisk korrekthet hos varje AI-påstående. AI:s första token väntar på buffertkontrollen; avbrott bevaras. Fri avsiktsigenkänning, generell visuell/geometrisk feldiagnos, rapport-/ritnings-AI, liveS3, containerdrift och full övrig browser-svit kördes inte här. D-069:s tidigare liveAI-prov är separat historik. Ingen ny schemamigrering eller hemlighetsändring.

**Slutkontroll:** 395 lokala dokumentlänkar/ankare godkända och D-072 definieras en gång. Samtidigt tillkomna Git-importbeslut bevarades. Isolerade testservern 8014 stoppad; vanliga API/worker på 8000 lämnas igång med rättningen.


## D-075 — Automatisk chattkontext

22 oktober 2026. Typkontroll, 15/15 Vitest och produktionsbygge godkända. Full backend på isolerad SQLite: **72/72**, 62,09 s; därav åtta ärendechattfall inklusive automatiskt byggnads-/fil-/objektscope, explicit tomt urval och bevarade revisionskällor. Efter sista språkregeljusteringen passerade de åtta ärendechattfallen igen (3,41 s); efter sista objektborttagningsjusteringen passerade typkontroll och produktionsbygge igen. Befintliga SWIG/fitz-varningar och frontendens use-client-/chunkvarningar kvarstår.

Isolerat liveflöde i Chrome mot separat SQLite/API/worker på 8015: **1/1**, 35,17 s. Två PDF-underlag och ärenden; lokal fråga → Sök utan AI → chatt → historisk källa → allmän byggnadsfråga utan reglage → ändring/radering → reload av sparad revision → lokal fråga på annat underlag → tomt lokalt resultat. Inga pageerrors eller mobiloverflow. Artifakter: `/private/tmp/bim-d075-live-browser`.

Lokala appen startades om med befintligt startscript efter kontroll av 19 byggnader: inga aktiva jobb eller strömmande svar. Läsande sökprov med `noteScope:auto` gav project/två ärenden för allmän fråga och linked/noll för lokal fråga i provets aktuella underlag. Ärenden och konversationer identiska före/efter; aiMode fortsatt openai. Rapport: `/private/tmp/bim-d075-live-read.json`. Inga externa AI-anrop eller vanliga testchattar skapades.

En första browserregression mot Vite gav 11/12: en pågående källändring utlöste sidomladdning under filurvalsprovet (detached element/timeout). Omkörning mot färdigbyggd app utan HMR: **12/12 godkända**, 2,6 min (sju chat-context och fem object-evidence). Automatisk objektkontext, borttagning, fryst utkast, manuellt/tomt filurval, historiska/arkiverade källor och ogiltiga källnummer verifierades. Desktop- och mobilbild granskades visuellt; inga extra antecknings-/ärendereglage och ingen mobiloverflow. Artifakter: `/private/tmp/bim-d075-static-browser`, `/private/tmp/bim-context-auto-desktop.png` och `/private/tmp/bim-context-auto-mobile.png`. Tillsammans med liveflödet: **13/13 unika browserfall**.

Första browser-/serverförsöket blockerades av sandboxens process-/socketbegränsning; samma isolerade prov kördes därefter med godkänd utökad åtkomst. Ingen applikationsassertion hann köras i den blockerade omgången. Separat PostgreSQL-fullsvit, liveAI, full övrig browsersvit och containerdrift har inte körts om för denna ändring. Generell språkförståelse och visuell analys ingår inte.

Slutkontroll: 359 lokala dokumentlänkar/ankare och `git diff --check` godkända. Isolerade testservern 8015 stoppad efter proverna; vanliga API/worker 8000 kvar med slutversionen.

## D-076 — Verkliga byggnader och omfattande omprov, 22 oktober 2026

[Detaljerat protokoll](real-buildings-verification.md) skiljer 18 manuella observationer i DigitalHub/Sixty5 från läsande original-/API-prov i tre byggnader och två OVK-protokoll. Sex reproducerade fel rättades: ärendestatus, svenska objektord, sista kontextfilen, stor mesh-JSON, PDF-blockgränser och GUID-källa utan punkt. Befintlig databas/schema, original och ärenderevisioner bevarades; nya provdialoger är märkta. Ingen ny databas behövdes.

**Slutkod, backend PASS:** fullsviten **76/76 på isolerad SQLite, 44,82 s**, och **76/76 på separat PostgreSQL `bim_d076_20261022_test`, 47,02 s**. Åtta befintliga SWIG-/fitz-varningar. Nya regressioner täcker status före antal/limit, kombination/negation, svenska IFC-ord, IFC2x3-rörtitel utan falsk typklassning samt anmärkningsfortsättning på samma fysiska PDF-sida.

**Slutkod, frontend PASS:** typkontroll, **18/18 Vitest** och produktionsbygge. Tre nya strömläsarfall täcker UTF-8-/objektgränser och nästlad/escapad JSON, felaktig/avkortad fil och avbruten reader. Befintliga use-client-/chunkvarningar kvarstår. Hela Sixty5 VS-filen, **672 852 360 byte**, gav **22 703 objekt och 13 869 729 positionsvärden** i komponentprovet (11,36 s, cirka 514 560 KiB peak RSS). Manuell browserrendering efter fix visade samma objektantal; fliken använde cirka 2,7–3,0 GB och laddning tog minuter. Parsermåttet är inte browserprestanda.

**Chrome PASS:** slutlig isolerad körning på 8017 gav **18/18, 3,7 min**: sju chat-context, sex object-evidence, ett live-ärendeflöde och fyra viewportfall. De mockade fallen och det verkliga syntetiska API-flödet hålls skilda från manuella riktiga modellprov. En tidigare körning gav 16/17 då en bred testselektor även matchade en kontextbricka; selektorn avgränsades till projektbiblioteket, passerade separat och ingår i slutkörningen. Ett ytterligare skrivblockerat browserprov på verkliga DigitalHub gav **1/1, 33,3 s**: sparad generationsbunden dörrkälla utan punkt öppnar rätt GUID, medan nytt problem saknar plats och PNG. Bild `/private/tmp/bim-d076-real-object-source.png` granskad visuellt. Totalt **19/19 slutliga browserfall** i dessa två körningar; inte hela projektets browsersvit.

**Oberoende original/API PASS:** [13 modeller, 87 668 konverterade objekt](../bim-data/reports/chat-real-models.json), alla med originalhash mot importregister/API, konverterade GUID/typer och IFC-plan-GUID mot separat öppnat original. **26 frågor och sex urvalsgränser** godkända. [Två verkliga PDF:er, 13 fysiska sidor](../bim-data/reports/chat-real-pdfs.json): OVK-textutdrag matchar original, raster utan text ger inga textkällor. Dessa prov intygar identiteter/metadata och valda frågor, inte alla trianglar eller fullständig konvertering.

**Godkänt AI-paket genomfört:** [14 märkta fall](../bim-data/reports/chat-real-ai.json), åtta OpenAI-svar, fyra strukturerade ärendesvar och två lokala källsvar. Samtliga avslutade, alla visade källnummer motsvarar sparade källor. Första OVK-svaret missade fortsättningen vid textblocksgränsen; efter rättning och uttryckligt godkänt omprov i samma dialog återges alla fyra positioner, inklusive 3.5 och 3.7 med utfall 2. Saknad Dental MEP omprovades också. Automatisk godkännandegranskning stoppade först paketet och sedan omprovet; användaren godkände respektive omfattning innan körning. Samma offentliga IFC-/OVK-underlag och befintliga OpenAI-anslutning användes. Inget godkännande återstår.

**Gränser:** valda svar är granskade scenarier, inte generell semantisk korrekthet. Sju Sixty5-modeller ryms inte alla i sexkällorsresultatet. Stora modeller är fortsatt minnestunga och sökning kan ta tiotals sekunder. Dental MEP-parserfelet, OCR, fysisk rördiagnos, kollisions-/anslutningsanalys, samtidig rendering av alla sju discipliner, verkligt mobilminne, S3, container och produktion är inte lösta/verifierade här. Äldre protokoll ovan behåller sin historiska omfattning; D-076 tillför uttryckligen verkliga modeller och godkända liveAI-anrop.

**Avslut:** 508 lokala dokumentfilslänkar finns, D-076 definieras en gång och `git diff --check` passerar. Kontrollscriptets första två försök hade fel antagande om beslutens rubrikformat respektive PDF-rapportens listformat; detta var kontrollscriptfel, inte appfel. Korrigerade kontroller passerade. Lokal socketläsning och stopp av testprocess krävde utökad sandboxåtkomst och genomfördes därefter. Isolerade servern 8017 är stoppad. Vanliga appen 8000 svarar fortsatt med openai-läge; DigitalHubs ursprungliga två ärenden har oförändrad status och revision 1. Samtidigt tillkomna D-077-filer och tidigare D-075-arbete bevaras.

## D-079 — Byggnadsöversikt

23 oktober 2026. Första etappen av D-078 är implementerad; inga backendkontrakt eller databasscheman har ändrats. Tre agenter delade komponentbygge, bibliotek/dialoger och oberoende browsergranskning; App och dokumentation integrerades separat.

- `npm run typecheck`: godkänd. `npm test`: 32/32, varav 9 register-/statusprov. `npm run build`: godkänd med befintliga varningar om modulernas use-client-direktiv och stor modellchunk.
- Route-mockade översiktsprov kontrollerar riktiga App/översikt, grupper, A/B-status, våningsfilter, exakt historik-/generationsöppning, chattutkast och inaktiv dold viewer. De bevisar inte verklig WebGL-kamera eller PDF-rendering.
- Befintligt walk-mode-harness: 4/4 med riktig WebGL och syntetisk modell. Detta ersätter inte kundmodellprov eller full T19-acceptans.
- Mobilbild 390 px granskad: långt byggnads-/filnamn radbryts, status läsbar och ingen horisontell overflow.

Miljöfel under verifieringen: första sandboxade server-/Chrome-start tilläts inte; isolerade lokala prov kunde därefter startas. Samtidiga Playwright-körningar krockade i gemensam artifacts-katalog, och ett ombyggt dist under PDF-prov gav tappad worker-asset. Omprov använder separata resultatmappar och färdigbyggda assets. Ingen vanlig dataprofil används för skrivande tester.

Kvar: verklig Sixty5 och geometri-/minnes-/prestandamätning, full T19-matris (inklusive alla A→B→A-uppladdningsrace och osparade problemutkast över översiktsbyte). Säker planritningsklassning per version/sida och gemensam IFC-våningsmappning kvarstår enligt planen. Ingen ny AI-/extern dataöverföring testades.

Slutliga isolerade PDF-prov på port 8017: `workspace.spec.ts` 1/1 och `draft-navigation.spec.ts` 1/1. Det senare utökades med riktig osparad PDF-kommentar och sida 2 över översikt→arbetsyta. Helprovet verifierar uppladdning/kalibrering/mått/markering/problem/bilaga/chatt samt exakt A-källa efter B och misslyckad C. Äldre testantaganden om förvald ritning och att första chattkällan alltid är PDF ersattes med uttryckligt typ- och dokumentkällval; anteckningskällor kan komma först. Isolerad testserver avslutad efter proven.

Dokumentationskontroll: 550 lokala länkmål utan saknade filer, `git diff --check` utan fel samt whitespacekontroll av nya komponent-/testfiler. Full backend-/PostgreSQL-/containersvit kördes inte om; implementationen ändrar endast frontend.

Oberoende slutreview godkänd. `building-overview.spec.ts`: fyra godkända fall (stabil körning 3/3 och slutligt uppladdningsfall 1/1), utan oväntade API-/filanrop eller pageerrors. Fjärde fallet verifierar generiskt tomt typval och gruppstyrd Ritning/Plan 1. Desktop och 390 px visuellt granskade. Verklig DigitalHub läsande: fyra BIM-filer, noll registrerade ritningar/övriga underlag och samtliga fyra faktiska titlar matchade Workspace. Alla mutationer och initial modellhämtning blockerade; översikt/filter gav noll extra filanrop. Detta är metadata-/UI-bevis, inte verklig geometriverifiering. Inga blockerare kvar i granskad App/översikt/bibliotek/dialoger.


## D-080 — Gångläge

23 oktober 2026. [Beteende](frontend.md#gångläge-d-080), [beslut](decisions.md#implementerat-gångläge), [ursprunglig plan/T18](walk-mode-plan.md). Ingen ny backendroute, schemamigrering eller dependency. Förstapersonsknappen har blivit startval → golvbekräftelse → egen gångcontroller, touchdocka och modellplan från samma geometri.

| Kontroll | Faktiskt resultat |
| --- | --- |
| Enhetstester | 33 tester i sju filer godkända vid sista körningen. Gångproven täcker 30/60/120 FPS, diagonal hastighet, fast Y, lång frame, stor koordinat, golvnormal/klass, karttransform och kopierade kameravektorer. |
| Typkontroll och produktionsbygge | Godkända efter gångändringarna. Samtidiga appändringar gav tillfälliga typfel i BuildingOverview-kontrakt/testfixturer; senaste fulla typkontroll är åter godkänd. Bygget har fortsatt stora xeokit-chunks och ignorerade use-client-direktiv från beroenden. |
| Isolerad WebGL | Sex gångprov godkända: intern snapshot-fault via putImageData och lyckad återhämtning, synliga väggtoppar i kartbild, blickdrag tillbaka till start utan ankare, tappad keyup/fokus, monterad inaktiv flik, snittåtergång/källkamera och tvåfingerstyrning/layout. Separat prov med 320 px hög modellvy är också godkänt: placeringskort och åtgärder ryms, nytt snitt under placering återaktiveras efter gång och kartan pausar touch i låg vy. Totalt sju isolerade gångprov godkända. |
| Befintlig viewport/källa | Åtta av tio prov godkända. Två PDF-prov nådde först inte dokumentet eftersom biblioteksnamnet ändrats samtidigt; stabil titel används nu. Sista återkörningen stoppades före PDF-flödet av modellförberedelsen: 0 modeller/0 objekt inom 45 sekunder i båda fallen. Detta är kvarstående timeout, inte ett godkänt PDF-prov; orsaken är inte isolerad. Dessa två är inte godkända genom gångleveransen. |
| DigitalHub, läsande | Faktisk arkitektur, 1 013 objekt: exakt vald yta, golvbekräftelse, 1,65 m gånghöjd, modellplan med synlig rumsindelning och positionspil samt fast höjd under gång godkända. Skärmbild granskad lokalt. |
| Sixty5 | Slutligt läsande prov nådde inte färdig staging av arkitekturens 16 760 objekt inom 240 sekunder; den gamla fungerande scenen låg kvar och ingen gångstart/karta på Sixty5 kunde godkännas. Detta inträffade före gångstart. Ingen generell prestandaförbättring av den stora importen påstås. Första harnessförsöket serialiserade ett manifest på 106 848 706 JSON-tecken genom CDP och stängde Chrome. Testet hämtar nu manifest inne i browsern, som appen; inga produktdata förenklas eller ersätts av demo. |

Skrivande äldre E2E kördes mot separat SQLite/server på port 8018 med AI av. Den vanliga arbetsytan användes bara för läsande realmodellprov. Nya [walk-mode.spec.ts](../bim-main/frontend/tests/e2e/walk-mode.spec.ts) använder [browserharness](../bim-main/frontend/tests/e2e/walkHarness.tsx) via Vite, inga produktdiagnostik-hookar eller sparade användardata. Kör dem mot en Vite-server, inte enbart statisk dist. Verkliga prov är uttryckligen gated med WORKSPACE_WALK_REAL=1 och förutsätter de importerade lokala originalen.

Tidigare omtag: första sandboxstarten av Chrome tilläts inte; senare isolerade browserkörningar kördes med särskild processåtkomst. Delade standardmappar för Playwright-traces gav ENOENT vid parallella körningar; egna /private/tmp-mappar används nu. En felaktig ASI i realtestharnessen och klick på en överlagrad snittdocka rättades i testet. Automatisk godkännandegranskning kunde tillfälligt inte slutföras på grund av en användningsgräns; återupptagen körning efter användarens fortsätt-besked godkändes.

Oberoende reviewer granskade plan och kod. Fynd om IFC-golvklass, kapade väggtoppar, pointer-ID/rörelsehistorik, tappad capture, joystickpekare, snitt skapat under placering och kort placeringsvy rättades. Slutreview: inga kvarvarande materiella kodfel. Review ersätter inte ovanstående körresultat.

Gränser: fast world-höjd, passage genom väggar, ingen trapp-/ramp-/golvfysik eller PDF→modell-inpassning. Modellplanen är höjdfiltrerad topdown med väggtoppar, inte ett exakt snitt med nybildade snittytor. Ingen generell prestandagaranti eller full T18-acceptans för alla discipliner, DPR, avbrott och modellgenerationer påstås. Backendfullsvit, live-AI, containerdrift och fysisk iPad har inte körts av denna ändring.

## D-082 — Chatt i byggnadsöversikten

23 oktober 2026. Samma ChatPanel och breddreglage används i båda vyerna. Arbetsflikar/problemformulär hålls monterade i dold `workspace-workarea`; modellinput är inaktiv i översikten. Källöppning visar arbetsytan med befintlig exakt revision/generation.

Verifiering använder `building-overview.spec.ts` och `chat-context.spec.ts` mot lokal Vite på port 5175. Alla API-anrop fångas av fixturer; inga projektdata skrivs och ingen extern AI anropas. Översiktsprovet använder stubvisare; chattprovet använder riktig PDF-/WebGL-rendering med syntetiska underlag.

- Typkontroll passerade. Vitest: 32/32 godkända även vid omkörning. Produktionsbygget passerade; befintliga varningar om `use client` och stora JS-paket kvarstår.
- Ett tidigt browserförsök stördes av samtidiga app-/teständringar: timeout, ändrad testtitel och översikt som ännu saknade `active`-hantering. Typkontrollen fångade också den tillfälligt ofärdiga komponentkopplingen. Slutkörning redovisas separat nedan.
- Slutprov mot fryst frontendkopia på port 5176: 9/9 fokuserade browserprov passerade (sju översiktsprov och två chattprov). Samma textarea-nod, samtal och utkast består över vybyte; skickad payload behåller exakt fryst PDF-revision trots översiktsfilter. Modellkällan öppnar synlig arbetsyta med historisk revision och utan återanvänt problemankare. 1512, 960, 390 och 320 px saknar sidscroll och har hela skrivfältet/skicka-knappen inom viewport. Skärmbilder på dator och mobil granskades. 320 px-provet hittade sidans äldre minbredd 360 px; den är rättad till 320 px. Kopians initiala typsnitts-403 rättades i dess lokala Vite-konfiguration före godkänd omkörning.
- Granskning: prefixad React-key skiljer översikt från chatt i det gemensamma skalet. Befintliga chattprops och modellens `active`-villkor bevaras.

Full browser-/backendsvit, externa AI-svar och manuell mobiltest med skärmtangentbord ingår inte i denna ändring.

## D-083 — Strukturerad IFC-sökning

23 oktober 2026. Fyra agenter arbetade med plan/granskning, IFC-extraktion, frågemotor och integration. Inga AI-anrop, driftomindexeringar eller ändringar av IFC-original gjordes.

- Full backendkörning: 183 godkända, 1 överhoppat, 2 fel. Felen gällde gammal översiktstext och en våningsfråga som nu avvisas som osäkert byggnadstal. Geometriantalet behölls i översikten; revisionsprovet använder nu en begäran om modellens våningsmetadata. Därefter **62 godkända** riktade prov, inklusive båda felen och samtliga nya index-/fråge-/API-/omindexeringsprov. Full svit kördes inte ännu en gång. Loggar: `/private/tmp/bim-structured-full-backend.log`, `/private/tmp/bim-structured-final.log`.
- Frontend: 32 tester godkända, typkontroll och produktionsbygge godkända. Under samtidiga ändringar sågs ett tillfälligt `BuildingOverview.active`-typfel; efter att komponentens prop landat blev omprovet godkänt. Bygget visar befintliga bibliotek-/chunkstorleksvarningar.
- Verkliga original, enbart läsning: LTU 4 produkter, Duplex arkitektur 295 produkter/14 dörrar, DigitalHub värme 5 560 produkter/914 IfcPipeSegment. Varje resultat jämfördes mot separat IFC-produktinventering med `limit=1`: totalerna förblev exakta. DigitalHub har 3 765 produkter utan representation. Inga indexvarningar för dessa tre filer. Rapport: [verkliga IFC-antal](../bim-data/reports/structured-search-real.json); extraktionsrapport: `/private/tmp/bim-model-index-real.json`. Första kontrollscriptet använde en klass som inte finns i IFC2X3; det rättades till exakt typjämförelse över produkter och kördes om.
- Granskningen rättade null-generation i objekturval, överflödande summor, okända/felaktiga enheter, tvetydiga egenskaper, ofullständig inventering, schema-/artefaktkontroll vid omindexering, citatvalidering för objekt utan geometri och dispatch mellan explicit modellfråga och ärendefråga.

Begränsningar: PostgreSQL, Docker och extern AI kördes inte för denna ändring. Befintliga driftmodeller använder fortsatt äldre manifest tills det dokumenterade omindexeringskommandot körs. Inga generella prestandagarantier eller fullt IFC-schema/hybridrankning påstås. Samtidiga andra kodändringar i arbetsmappen har bevarats.

Browserstatus: de första två proven kunde inte starta Chrome i sandboxen. Efter tillåten körning utanför sandboxen startade Chrome, men den äldre WebGL-fixturen stannade på `0 modeller · 0 objekt`; samtidiga Playwright-körningar gav även artefaktkonflikter. Det nya semantiska källprovet frikopplades därför från geometriladdning och fick separat resultatmapp. Slutresultat nedan. Dessa försök är inte ett godkänt generellt WebGL-regressionsprov.

Dokumentationskontroll: gångleveransens lokala fil-/ankarlänkar finns och git diff --check gav inga whitespacefel. Pågående D-082/D-083-dokumentation hade separata ännu saknade ankare vid den gemensamma länkkontrollen; de ändrades inte av gångleveransen.

## D-084 — Säker sidkoppling för planritningar

23 oktober 2026. Isolerad SQLite och syntetiska PDF:er; verkliga byggnader, original och .env ändrades inte. Backend/frontend/review delades mellan tre agenter; huvudagenten slutförde efter agenternas användningsgräns.

- `tests/test_plan_pages.py`: **5/5 passerade** (48,21 s). Ägarskap, strikt bekräftelse/revision, fysisk sida, flera våningar, samtidiga create/edit, ny PDF-revision utan arv, omindexering, tombstone, atomär rollback och backup/restore.
- Frontend: **33/33 Vitest**, typkontroll och produktionsbygge passerade. Befintliga varningar om use-client och stor modellchunk kvar.
- Full SQLite-backend: **185 passerade, 1 överhoppat**, 8 varningar (204,54 s). Logg: `/private/tmp/bim-plan-pages-backend.log`. Produktionsbrowserprov **1/1 passerade** (39,4 s), se nedan. Första browseromgången fick Playwright-spårfilskollision samt 320 px chattknapp delvis utanför viewport. Separat planprov i Vite fick dubbla React-kopior vid PDF-rendering; körs om med produktionsbygge och egen resultatmapp. Dessa körningar räknas inte som godkända.

PostgreSQL, externa tjänster, verkliga kundplaner och full browser-svit ingår inte i denna verifiering. Användarbekräftelse är ingen automatisk geometrisk kontroll eller IFC-inpassning.

Slutstatus: full typkontroll och produktionsbygge godkända; sju isolerade gångprov och DigitalHub godkända. Sixty5-staging och två äldre PDF-prov har kvarstående timeout. Testserver 8018 används endast för denna leverans och stängs efter körningarna.

Slutligt browserprov: **1 godkänt** (`object-evidence.spec.ts`, IFC-objekt utan visningsgeometri, 28,1 s). Dialogen innehöll redan korrekt utdrag/originallänk i felögonblickets snapshot; testet använde en generisk `getByLabel`-locator som inte hittade innehållet. Korrigerat till `getByRole('dialog')` och körverifierat med tom aktiv modelllista och separat artefaktmapp. Logg: `/private/tmp/bim-semantic-dialog-final.log`. Befintligt GUID/WebGL-prov är fortfarande inte godkänt av denna körning. Lokala dokumentlänkar och `git diff --check` godkända.

Slutligt riktat browserprov `plan-pages.spec.ts` kördes mot isolerad FastAPI på 8016 med produktionsbygget: verklig PDF sida 2, bevarat utkast vid PDF-öppning, avbrutet byggnadsbyte, explicit bekräftelse, samtidig ändring med 409 och bevarade val, ny bekräftelse, ny filrevision utan arv, exakt historisk PDF-öppning samt borttagning passerade. 390 px gav ingen sidscroll; skärmbilden `/private/tmp/bim-plan-pages-mobile.png` granskades. Resultat `/private/tmp/bim-plan-pages-production-results`. Första produktionsprovet hade felaktig testselektor för dialogens namn; korrigerad selektor verifierar den befintliga synliga dialogen.

Bredare översiktssvit behövde omprov: gruppering och exakt revisions-/modellöppning passerade, men Vite-körningar fick spårfilskollision, delvis skymd chattknapp vid 320 px samt timeout vid browserstängning. Den isolerade omkörningen avslutades med **6/7 passerade**: även 960/390/320 px och uppladdningskontext passerade. Endast 1512 px fick timeout vid browserstängning; separat omprov **1/1 passerade** (12,7 s). Alla sju fall har därmed passerat, men ingen gemensam 7/7-körning påstås. Detta ersätter inte full acceptans med verkliga kundunderlag. Diffkontroll och lokala dokumentlänkar passerade.

Efter sista fokusförbättringen i sidkopplingseditorn passerade typkontroll och produktionsbygge igen (12,80 s). Tidigare byggvarningar kvar.

## D-093 — DigitalHub-index

23 oktober 2026: inventering visade fyra `eligible` modeller. Semantisk omindexering lyckades för samtliga fyra i den befintliga lokala PostgreSQL-arbetsytan: värme 5 560 produkter, ventilation 3 971, vatten/avlopp 3 120, arkitektur 1 026; totalt 13 677 versionsbundna produkter. Tidigare renderingslistor omfattade 5 152 objekt totalt. Antalet är inte deduplicerad fysisk byggnad.

Varje modellantal jämfördes med `IfcProduct` i det hashverifierade originalet. Inga extraktionsvarningar. Tidigare/ny ready-generation har identiska renderingsobjekt, meshvägar och meshhashar. Samlat sökprov med `limit=1` ger 13 677, både direkt från aktuell kod och via levande `/api/v1/buildings/{id}/search` på port 8000. [Publicerade generationer](../bim-data/reports/digitalhub-index-update.json), [verifieringsrapport](../bim-data/reports/digitalhub-index-verification.json).

Inga original/geometrier, andra byggnader eller gamla chattkällor ändrades. Inga AI-anrop eller nya chattmeddelanden skapades. Apptestsuiten kördes inte om för denna dataåtgärd; D-083:s tidigare tester kompletteras här med verkliga data- och API-kontroller.

## D-090–D-092 — OCR, Dental och modellanalys

Kört 23 oktober 2026. Tre agenter byggde OCR, parser/källdata och geometri parallellt; integratören kopplade kö/API/UI, omindexering/import och slutprov. Andra samtidiga arbetsändringar har bevarats.

### Kodprov

- Backend: `TESSDATA_PREFIX=…/bim-main/.runtime/tessdata .venv/bin/python -m pytest -q tests` — **186 passerade**, inga överhoppade, 109,06 s. Native SWIG/PyMuPDF-deprecationsvarningar kvar. Detta inkluderar OCR med faktisk motor, strikt parser, modellanalys, scope/cancel/publicering, befintliga koordinater/historik/backup samt övriga aktuella tester. [Körlogg](../bim-data/reports/gaps-backend-tests.log).
- Riktad modellanalys: **11 motortester** med verkliga syntetiska IFC-kroppar. Positiv skärning, negativ AABB-överlappning utan faktisk kollision, mm/m, stor placering, flera filer med samma STEP-ID/GUID, geometri-/resultatgränser och portar/lutning.
- Kö/API: **12 tester** för exakta generationer efter reindex, granskning/godkännande, ogiltigt scope/parametrar, avbruten publicering och felaktiga källor.
- Datakit: **8 scriptregressioner** godkända; befintlig ResourceWarning för en ostängd manifestläsning kvar. **657 lokala dokumentationslänkar** kontrollerade utan saknade mål; `git diff --check` godkänd.
- Frontend: **32 Vitest-tester i 7 filer**, typkontroll och produktionsbygge godkända. Befintliga `use client`-/chunkstorleksvarningar kvar.
- Browser: modellanalysens formulär, tömt urval vid typbyte, mm→m, täckning/avkortning, rörmätning, 390 px och källöppning i exakt generation passerade i isolerat API-fixturprov. Desktopbild visuellt granskad. Inledande Chrome-start i sandbox avvisades och senare skärmbildsanrop nådde timeout under samtidig browserlast; slutprovet utan blockerande bildtagning passerade; sista körningen tog 8,9 s. Ingen visuell federation av nya Dental-discipliner påstås.

Två första fullsvitsfel i modellchatt sammanföll med parallella B2-ändringar; slutlig fullsvit ovan passerade. Testsiffrorna avser filerna vid körningen, inte en separat Git-commit.

### Verkliga PDF-original och appindex

[Extraktionsrapport](../bim-data/reports/pdf-ocr.json): 16/16 textsaknade sidor i Malung och fyra SKR-filer gav OCR-text, 27 textblock. Samtliga fem originalhashar oförändrade. Malung tog 92,75 s; SKR 6,69–34,89 s per fil. Läsfel/radordning finns; ingen transkriberad kvalitetsmätning eller verifiering av OCR-mått har gjorts.

[Appbevis](../bim-data/reports/data-gaps-workspace.json): fem befintliga versioner omindexerade via API/kö. Alla jobb succeeded; sidlistor och sökning visar OCR-provenance, 16 OCR-sidor och noll textsaknade sidor. VITSIPPAN ger träff i varje SKR-fil; VENTILATION ger träff i Malung. Källorna binder faktiska versioner, generationer och fysiska sidor. Malungs missvisande titel OCR saknas har korrigerats efter färdig extraktion.

### Dental: bytekorruption och separata källexporter

[Rapport](../bim-data/reports/dental-mep-recovery.json): 655 360 NUL-byte i det ursprungliga hashverifierade MEP-originalet, mellan byteoffset 7 340 032 och 7 995 391. Originalet är oförändrat och fortsatt underkänt. El/HVAC/Plumbing hämtades som oförändrade exporter från buildingSMART-commit `7ddf57a201f88a0c213d5322b02ed15e94a60a40`, med verifierad storlek/SHA och CC BY 4.0-attribution.

Full konvertering gav **2 384 elobjekt, 3 967 ventilationsobjekt och 6 587 VS-objekt**, utan konverteringsvarningar. IFC2X3-enheter är meter respektive millimeter och appliceras i world-geometri. Stickprovsbounds jämfördes med befintlig A/K; visuell/geodetisk samordning och as-built-kvalitet är inte verifierade. Utgivaren beskriver installationsmodellerna som simulerade konsultmodeller för exempelprojektet.

Tre egna modellversioner är färdigimporterade till befintlig Dental-byggnad; originalens versionshashar matchar källorna. [Modell-/versions-/jobb-ID, bounds och parserproveniens](../bim-data/reports/data-gaps-workspace.json). Det innebär 35 importerade original i samma 19 arbetsytor; den äldre D-060-rapporten med 32 original är historik.

### Verklig DigitalHub-analys genom appens jobbflöde

[Jobbrapport](../bim-data/reports/model-analysis-digitalhub.json): arkitektur + VS, 2 mm tolerans. **1 715 analyserade objekt, 1 728 592 trianglar, 504 mätbara rörsegment av 915 rör-/fittingobjekt**. Motorn gav 840 geometriska skärningar, 31 osäkra ytträffar och en avvikelse mellan deklarerat kopplade portursprung. Detta är observationer, inte 872 verifierade byggfel. Avsiktliga anslutningar/överlapp måste granskas.

Täckningen är uttryckligen ofullständig: åtta fysiska arkitekturobjekt saknas i visningsgenerationen. Fyndlista och rörmätlista är avkortade till 100; totala räknare och flaggor bevaras. 1 025 portrelationer kontrollerades. Flödesriktning, föreskrivet fall, hydraulik och CRS-inpassning är inte verifierade.

Appjobbet succeeded och publicerade **100 pending-förslag**, inga godkända problem eller automatiska problemankare. Källorna binder båda objekten och rätt generation. En ny databasbackup i lokal runtime togs före ändringarna; PostgreSQL-arkivets innehållsförteckning validerades. Denna backup har inte provåterställts till en separat PostgreSQL-databas; de ordinarie återställningstesterna ingår i fullsviten. Original och tidigare generationer bevarades. [Slutlig integritetskontroll](../bim-data/reports/data-gaps-integrity.json) godkände åtta originalhashar, tre mesh-hashar, samtliga fem ursprungliga PDF-generationer och att alla 100 förslag är pending/utan automatisk plats.

### Ej körda prov

Docker/Compose-bygge, full PostgreSQL-testsuite mot separat testdatabas, live-S3, OCR-kvalitetsfacit, visuell federation av Dental, alla 872 DigitalHub-fynd mot projekteringsfacit, full hydraulisk analys och A/B-utvärdering är inte körda. Inga externa AI-anrop behövdes för denna leverans.

## D-095 — Toppfältets vyval

23 oktober 2026: `npm run typecheck`, `npm test` (38/38) och `npm run build` godkända. Bygget rapporterar ignorerade paketdirektiv (`use client`) och chunk över 500 kB. Befintliga `tests/e2e/building-overview.spec.ts`: 7/7 godkända med mockat API och stubbad visare, inklusive 1512/960/390/320 px. Första försöket stoppades före appstart av Chrome-launch/SIGABRT i sandboxen; omkörning med tillåten browserstart godkänd.

Skärmbilder på 1512 och 320 px granskade: vänstra Arbetsyta-texten borta, avdelare mellan vyknapparna och orange kant på vald Byggnadsöversikt. Samma `aria-pressed`-regel gäller Arbetsyta. Proven verifierar layout och befintliga vybyten, inte verklig WebGL/PDF-rendering. Backendtester och full skrivande E2E-svit kördes inte för denna markup-/CSS-ändring. Beslut och krav: [D-095](decisions.md#toppfältets-vyval), [spårning](traceability.md#toppfältets-vyval-d-095).

## D-094 — Trappor och golvföljning

23 oktober 2026. [Beteende](frontend.md#trappor-och-golvföljning-d-094), [beslut](decisions.md#gå-i-trappor-och-följa-golv), [kravspårning](traceability.md#trappor-och-golvföljning-d-094). Ersätter endast D-080:s fasta gånghöjd.

| Kontroll | Faktiskt resultat |
| --- | --- |
| Enhetstester | 38 tester i åtta filer godkända. Fem nya ground.test.ts-prov täcker tio steg upp/ned vid 30/60/120 FPS, ramper, uppåtnormal, höga risers med golv under, dolt/saknat stöd, stora fall samt bounds-index vid stor koordinat. |
| Typkontroll och build | npm run typecheck och npm run build godkända. Befintliga Vite-varningar om use client och stora paket kvarstår. |
| Gånglägets browserregression | walk-mode.spec.ts: åtta godkända, två uttryckligt gated realmodellprov överhoppade. Riktig WebGL med syntetiska modeller; upp/ned för tio triangulerade trappsteg, ögonhöjd 1,65 m, kartans annan-höjd-status och inga problemankare. Även befintlig snapshot/felåterställning, fokus/key-up, dold flik, källkamera, snitt, två fingrar och låg layout godkända. |
| Review | Oberoende reviewer godkände slutkoden. Downward-only-fel med hög trappkant och golv under åtgärdat med horisontellt triangelprov och regression för 0,5/2,5 m hinder. |
| Diff | git diff --check godkänd. |

Browserproven använder Vite-harness utan skrivning till arbetsytans backend. Skärmbilden av den syntetiska övre avsatsen granskad; kartan visar startvåningen med tydlig annan-höjd-text. Detta är funktionella syntetiska prov, inte godkännande av verkliga kundtrappor eller stora modellers gångprestanda. Stora kandidatmesh kan ge många triangelprov. Ingen generell kroppskollision eller gravitation. Backendprov/full PDF-svit och gated DigitalHub/Sixty5 kördes inte om för denna frontendändring.
