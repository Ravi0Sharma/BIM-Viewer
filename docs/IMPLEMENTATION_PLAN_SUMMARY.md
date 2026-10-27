# Sammanfattning av implementationsplanen

Sammanställd 26 oktober 2026 från hela [IMPLEMENTATION_PLAN.md](../IMPLEMENTATION_PLAN.md), med planeringsdatum 22 oktober 2026. Filen sammanfattar planens mål, kontrakt och byggordning. Den är ingen ny implementationsplan eller verifiering av appen. Originalplanen bevaras; sammanfattningen ligger tills vidare i repo-roten.

**Status måste läsas med datum.** Planens inledning uppger att en workspace-pilot byggts med PDF/IFC, beständiga versioner, jobb, chatt, problem, ritverktyg, mätning, jämförelse och granskningsbara förslag. Den redovisar egen DB-kö i stället för Procrastinate, IfcOpenShell → mesh-JSON i stället för xeoIFC, lexikal första sökning och ett begränsat schematiskt ritningsprov. Detta är återgivna statuspåståenden, inte nya körbevis. Planens uppgifter om återstående arbete kan vara äldre än [dokumentationsöversikten](README.md), [kravstatus](traceability.md) och [verifieringsprotokollet](verification.md). Äldre appkod har enligt [D-119](repo-audit.md) tagits bort; planens migrationsbeskrivning är historisk.

## Mål och omfattning

En React-arbetsyta med dokument/modell till vänster och beständig chatt till höger. Backend äger versioner, konvertering, sökning, problem och AI-jobb. Huvudmålet: öppna ett sparat problem, återse dess plats och läsa exakt det underlag som bedömningen bygger på. [Mål och krav](../IMPLEMENTATION_PLAN.md#implementationsplan-för-bim-arbetsyta-och-backend).

Leveranserna byggs stegvis:

- **Första helflödet:** byggnad, PDF-versioner, indexstatus, sparad dokumentchatt, klickbara källor och problem på ritning.
- **Kärnpilot:** flera BIM-modeller, våningar, discipliner, förstapersonsvy, pins, bilagor och återställd modellvy.
- **Utökad pilot:** kommentarer, ritverktyg, kalibrering, längd/area/omkrets, objekträkning, revisionsöverlagring och granskning av AI-förslag.
- **Separat prov:** modell från ritningar; resultatet avgör kvalitet, format och fortsatt kalkyl.

Planen antar privat installation för ett team med gemensam projektåtkomst, främst desktop och tillgängliga representativa filer. Full mobil redigering/gångnavigation, flera kundorganisationer, avancerade roller, samtidig samredigering och komplett offlinearbete kräver egna etapper. [Leveranser och avgränsning](../IMPLEMENTATION_PLAN.md#leveranser-och-avgränsning).

## Föreslagen teknik och återanvändning

Behåll React, TypeScript, Vite, react-pdf/PDF.js och FastAPI. Använd gemensamt workspace-state med reducer, separat redigerbart annotationslager och en modulindelad backend. Delad pilot föreslås använda PostgreSQL med migrationer, beständig worker och BlobStore: lokal disk i utveckling, S3-kompatibel lagring i drift. API och worker delar databas och filer; tung konvertering körs separat från chatten. Procrastinate är planens preliminära köval, inte pilotens redovisade slutval. [Teknikval](../IMPLEMENTATION_PLAN.md#teknikval-för-hela-kedjan).

Prova xeokit SDK bakom ett litet `ModelAdapter`; xeoIFC CLI → XKT/metadata är konverteringskandidat. That Open Components/Fragments är alternativ. Välj sedan **en** motor efter prov av licens, runtime/container, verkliga IFC-filer, samordnade discipliner, våningar, metadata och återöppnade problem. Viewer- och konverterarlicenser utreds separat. Mät konverteringstid, toppminne, artefaktstorlek, laddning och objektval på målmaskinen innan storleksgränser bestäms. [Motorval](../IMPLEMENTATION_PLAN.md#val-av-modellmotor-och-konvertering).

Återanvänd små regler och testhjälpare från Dalux-, Deta- och Viewer-rekonstruktionerna: fryst plats/vy, bilagetyper, sparrevisioner, skydd för osparat arbete, laddningsgenerationer, ytträffar, gester och styrbara sena svar. Deras renderare, värdappar, filtokenregister och lokala outbox följer inte med. Referensprojekten ger beteendeexempel; deras syntetiska modeller och godkända tester bevisar inget i BIM-appen. [Återanvändning](../IMPLEMENTATION_PLAN.md#återanvändning-från-byggprojekten).

## Ansvar, identiteter och sparsäkerhet

Frontend sköter flikar, paneler, visning, kamera, urval, förhandsvisning och granskning. Backend validerar och sparar register, original, versioner, annotationer, mått, problem, bilagor, källor, chatt och jobb. Lokal lagring används för panelinställningar och återställbara utkast. [Ansvarsfördelning](../IMPLEMENTATION_PLAN.md#ansvar-mellan-frontend-och-backend).

Viktiga kontrakt:

- **Sparning:** visa Sparar/Sparad/Kunde inte spara. Spara/Kassera/Avbryt skyddar arbete som annars försvinner. Sen kvittens gäller bara inskickad `draftRevision`; senare edit och undo/redo bevaras. Gammal `entityRevision` ger 409.
- **Versioner:** filnamn är etiketter. Dokument/modeller har stabila ID:n och oföränderliga filversioner. Omindexering/omkonvertering skapar generationer; historiska källor behåller sina underlag.
- **Fyra skilda identiteter:** `versionId/indexGenerationId` för underlag, `entityRevision` för serverändringar, `draftRevision` för utkast och `viewEpoch/requestId` för laddning/interaktion. Även A → B → A får ny laddningsidentitet.
- **Citationer:** bind dokument, version, indexgeneration, sida, chunk och utdrag. Backend fryser tillåtet scope när svaret startar. Ett svar om A ska fortfarande öppna A efter uppladdning av B.
- **Problem och bilagor:** frys plats, modellrevisioner, kamera, filter och eventuell bild före asynkront arbete. Bilagor är exakta dokumentrevisionsreferenser eller uppladdade blobbar. Samma referens dubbleras inte; två olika revisioner får bifogas.
- **Idempotens:** stabilt `createRequestId` för fryst innehåll ger samma problem efter tappad kvittens. Samma nyckel med ändrat innehåll avvisas.

Datamodellen knyter projekt/byggnad/våning till dokument/version/sida/index/chunk och modell/version. Problem har plats, bilagor och källor; annotationer/mått har kalibrering; revisionsjämförelse har inpassning; chatt har meddelanden/citationer; jobb har förslag och granskningsstatus. [Datamodell och identiteter](../IMPLEMENTATION_PLAN.md#datamodell-och-identiteter).

PDF-geometri sparas i avtalad sidrymd i PDF-punkter, med 1-baserade API-sidor och gemensam hantering av CropBox, UserUnit, rotation och pekartransform. Kalibrering gäller exakt sida/version; backend räknar slutmått och markerar äldre mått för omräkning vid ny kalibrering. Modellankare binder exakt modellversion, eventuell IFC GlobalId och lokal punkt; `modelToBuilding`, enhet, axlar, origo och kamerans koordinatram måste vara entydiga. PDF–modell-koppling kräver egen inpassning. Gamla problem flyttas inte automatiskt vid ny revision. Ogiltiga dimensioner, NaN och Infinity avvisas före sparning. [Koordinatkontrakt](../IMPLEMENTATION_PLAN.md#datamodell-och-identiteter).

Modellbyte publiceras först när ny källa fungerar; sena svar får inte återaktivera lämnad vy. Urval, snitt och filter måste passa revisionen. Objekt och punkt ska komma från samma synliga ytträff; drag, panorering och avbrutna gester skapar inga pins. Chattinmatning flyttar inte kameran. Panelresize och grafikförlust ska hanteras utan att dokument/chatt slutar fungera. [Visningskontrakt](../IMPLEMENTATION_PLAN.md#ansvar-mellan-frontend-och-backend).

## Import, jobb och API

PDF: original → version/jobb → sidkontroll/textutvinning → chunks/index → validerad sökgeneration. IFC: original → konvertering → viewerartefakter/metadata → koordinatkontroll → publicerat manifest. Filstatus och indexstatus visas separat. Misslyckad ny revision behåller föregående färdiga version. Atomisk, versionsordnad publicering hindrar sen V2 från att ersätta färdig V3. [Import och jobb](../IMPLEMENTATION_PLAN.md#import-och-beständiga-jobb).

Jobb har `queued/running/succeeded/failed/cancelled`, steg, försök och felkod. Planen kräver resursgränser, kontrollerade retry, omstartsåterhämtning, idempotent publicering och samordnad versionspost/köläggning. Avbrutet jobb får inte publicera halvfärdigt resultat. Uppladdning ger 202 med `versionId/jobId`; jobbstatus pollas och chatt använder SSE.

Planens föreslagna `/api`-kontrakt täcker workspace/register, dokument/versioner/filer/sidor, annotationer/kalibrering/mått, revisionsinpassning, modeller/manifest, problem/bilagor, konversationer/meddelanden/stopp, jobb/retry och analysförslag/redigering/godkännande/avvisning. Servern ska kontrollera projekt- och byggnadstillhörighet även vid direkt ID-åtkomst. Pydantic/OpenAPI ska ge klientens TypeScript-typer. Detta är ett historiskt förslag; aktuella vägar/kontrakt finns i [Data och API](data-and-api.md). [Planens API-tabell](../IMPLEMENTATION_PLAN.md#föreslagna-api-kontrakt).

SSE-händelserna `citations/token/error/done` binds till konversation, meddelande och request. Historik sparas på servern. Dokumentbyte stoppar inte chatten; stopp kräver serverbegäran, eftersom HTTP-abort inte bevisar stoppat arbete. Terminal status får inte återöppnas av sena token. PDF.js-worker och stödresurser paketeras med frontendens egna låsta beroenden.

## Sökning och AI

Planens tillägg B0–B5 prioriterar objekt, anteckningar, belagda förändringar och PDF/viktiga filer före den äldre etappkalkylen:

| Batch | Innehåll och status enligt planen |
| --- | --- |
| B0 | Implementerat: schema 2, anteckningsjournal, modellgenerationer och backup/restore. |
| B1 | Implementerat: objektbunden lexikal metadata-/anteckningssökning, typade källor och gemensam sökning för chatt/träfflista. |
| B2 | Planerat: IFC-semantik skild från mesh, egenskaper/enheter/relationer och beräkning över hela scope, även utan geometri. |
| B3 | Planerat: tidslinje och deterministisk diff av explicit revisionspar; okänd historik/orsak förblir okänd. |
| B4 | Planerat: PDF-bilagor, OCR-prov och format-/extraktionsstatus. |
| B5 | Planerat: hybridrankning, mätt mot fryst D-059. |

B2/B4:s extraktionsprov kan börja efter B0:s kontrakt; B4:s sök/UI-integration kräver B1. Delade kontrakt behöver en integratör och review mot T17/N01–N08 samt T15. **Tabellen återger planens status:** senare dokumentation beskriver bland annat IFC-semantik D-083 och OCR D-090. Läs [aktuell dokumentationsöversikt](README.md) före beslut om återstående arbete. Den äldre persondagskalkylen är inget estimat för B0–B5. [Sökbatchen](../IMPLEMENTATION_PLAN.md#nästa-byggbatch-bim-anteckningar-och-utveckling).

Den tidigare sökinriktningen kombinerar text/kodmatchning och vektorer inom servervaliderat byggnads-/versionsscope. PostgreSQL-textsökning ska jämföras med tidigare FTS5/BM25 på svenska frågor och tekniska koder; pgvector införs först vid uppmätt behov. Källsidans koppling kontrolleras mot originalet. Dokumenttext är underlag, aldrig appinstruktioner; otillräckligt stöd ska framgå.

Rapportanalys ger källbundna förslag som användaren korrigerar, avvisar eller godkänner atomiskt utan dubletter. Plats föreslås bara vid verifierbar koppling; annars Ej placerad. Modell från ritningar prövas separat under **3–5 persondagar** på ett avgränsat plan med känd skala, objektscope och korrigerbar förhandsvisning. Dolda installationer får inte presenteras som fakta. [Tidigare sökning och AI-prov](../IMPLEMENTATION_PLAN.md#tidigare-sökinriktning).

## Byggordning, tid och kostnad

Historisk grovkalkyl för en erfaren utvecklare, inklusive relevant verifiering:

| Etapp | Resultat | Beroende | Persondagar |
| --- | --- | --- | --- |
| 0 | Teknikprov och ett motorval | Riktiga filer/testmiljö | 3–5 |
| 1 | Databas, versioner, lagring, jobb och PDF-index | Kontrakt parallellt med 0 | 5–8 |
| 2 | Dokumentarbetsyta, chatt, källor och första PDF-problem | 1 | 4–7 |
| 3 | IFC-kedja, flera discipliner, urval och navigation | 0, 1 | 5–9 |
| 4 | Modellproblem, pins, bilagor och återställd plats/vy | 2, 3 | 4–7 |
| 5 | Annotationer, undo/redo, kalibrering och mått | 2 | 6–10 |
| 6 | Sparad revisionsinpassning och överlagring | 5 | 4–7 |
| 7 | Beständig rapportanalys och granskade förslag | 4, relevanta delar av 5 | 4–7 |
| 8 | Helflöden, felvägar, backup/restore och drift | 1–7; även löpande | 4–7 |

Etapp 0–4: **21–36 persondagar**, före slutlig pilothärdning. Etapp 0–8: **39–67 persondagar**, cirka 8–14 heltidsveckor före reserv; med cirka 20 procent reserv **47–81 persondagar**. Ritningsmodellprovet och eventuell fortsatt implementation tillkommer. Ingen fast offert eller ny uppskattning av återstående arbete. Parallellt UI/PDF/modellarbete kräver låsta kontrakt och minskar inte integrationsbehovet. [Etapper och kalkyl](../IMPLEMENTATION_PLAN.md#genomförande-och-grov-arbetskalkyl).

Budgeten omfattar utveckling, separata viewer-/konverterarlicenser, API/worker, databas, alla original/revisioner/artefakter/bilagor/backuper, textutvinning, AI, överföring och uppgraderingsregressioner. Budgettak för jobb, filstorlek och samtidighet sätts efter mätning. Återanvändning kräver matchande hash, konfiguration och åtkomstscope. Kronkostnad saknas tills dagspris, licensbesked och driftmätningar finns. [Kostnader](../IMPLEMENTATION_PLAN.md#kostnader-som-ska-in-i-beslutet).

## Migration, acceptans och första batch

Migrationen adresserade äldre filnamnsbaserad överskrivning och utbytbara index: backup och regressionsfall → modul-/schema-/migrationsgrund → uttrycklig import till projekt/byggnad med hash → verifierad extraktion eller omindexering → gammalt ID till ny version → slutimport och API-byte under skrivstopp, med läsbar återställningsväg. Saknade revisioner/datum återskapas inte genom antaganden. Frontendens flikar, filkällor, `ViewerTarget` och cachar måste följa version/sida/generation. [Historisk migration](../IMPLEMENTATION_PLAN.md#migration-från-befintlig-kod).

Acceptansfallen prövar främst:

- Exakta äldre källor efter ny revision; byggnadsscope, sidkoppling och misslyckad import utan förlust av fungerande version.
- Bevarad chatt/flikvy/utkast; sena svar, 409, tappad kvittens, undo/redo under sparning och avvisning av ogiltiga koordinater.
- Rätt samordnade discipliner och metadata; verklig ytträff genom döljning/snitt, korrekta gester/fokus, DPR 1/1,5/2, panelresize och grafikåterhämtning.
- Återöppnade problem med exakt plats/revision/kamera/filter/källor/bilagor och platsbild från samma frysta vy.
- PDF-geometri efter zoom/rotation/återöppning, rätt kalibrerade mått samt sparat revisionspar/inpassning utan automatisk flytt av markeringar.
- Beständigt chattstopp, workeromstart/retry utan dubbel publicering, V2/V3-ordning, granskningsbara AI-förslag och fullständig backup/restore.

Planen kräver automatiska kontrakts-/raceprov, några verkliga browserhelflöden och representativa filer för modellkvalitet/resursmätning. Mockar, observationsgränssnitt och referensprojekt ersätter inte synligt UI, lagrade objekt, avkodad platsbild eller återöppning. [Acceptans och teststrategi](../IMPLEMENTATION_PLAN.md#acceptansfall-för-leverans).

Första batchen är: regressionsfall/testhjälpare → motorprov → PostgreSQL/versioner/oföränderliga filer → beständiga PDF-jobb med atomisk publicering → sparad chatt/citationer → arbetsyta med revisionsnycklar, utkastsskydd och idempotent PDF-problem. Slutkriteriet är uppladdning A → fråga/problem på A → uppladdning B → återöppna A:s svar och problem på rätt plats efter omladdning. Därefter ansluts modellmotorn till samma problem-/källmodell. [Första arbetsbatchen](../IMPLEMENTATION_PLAN.md#första-arbetsbatchen).

**Verifieringsgräns:** denna sammanfattning bygger på dokumentläsning. Inga nya app-, AI-, import-, container- eller driftprov har körts. Planens inledning pekar ut kundmodellskvalitet, liveAI/S3, containerdrift och full produktionshärdning som då ej verifierade; dagens status måste hämtas ur [verifieringsprotokollet](verification.md), inte antas från denna text.
