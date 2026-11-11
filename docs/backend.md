# Backend: versionsbunden arbetsyta

## LlamaIndex för chatt, D-162

Implementerat i AI-chattens RAG-del: `retrieval/context.py` använder riktiga LlamaIndex `BaseRetriever`, `TextNode` och `NodeWithScore` för text, IFC-objekt och explicita grafgrannar. Poäng normaliseras per fråga/kanal och summeras (`normalized-score`), inte RRF. Lexikal matchning ligger fortsatt under rankningen; inga embeddings, LlamaParse eller separat grafdatabas införs.

`retrieval/planner.py` gör högst ett strukturerat AI-anrop med ursprungsfrågan, de senaste fyra användarfrågorna och en budgeterad katalog från fryst underlag. Resultatet blir ursprungsfrågan plus högst tre expansioner och högst fyra servervaliderade strukturerade frågor. Klasser, egenskaper, våningar, relationer och grafstarter måste stämma med katalogen och frysta generationer. Okända villkor lämnas obesvarade. Provider-/schemafel ger redovisad reservsökning med ursprungsfrågan. Tidigare assistenttext blir inte faktaunderlag.

`chat/workflow.py` fryser underlaget i den första transaktionen. Planering och `chat/context.py` kör efter commit mot samma snapshot. Deterministiska kompletta svar och explicit `structuredQuery` går före utan planerare. `focusRef` för nya klientfrågor anger ett ankare inom hela valt fil-/anteckningsscope; äldre `objectRef` behåller strikt filtrering. `/search` utan AI och objektgranskningar använder sina tidigare vägar.

`WORKSPACE_CHAT_CONTEXT_TOKENS` är 16 000 som standard, tillåtet 1 024–64 000, mätt med paketerad `cl100k_base`. Budgeten omfattar skickade källbelägg, kompakt täckning, verktygssvar och valt problem; inte hela systemprompten, historiken eller utdata. Normalt högst 80 källor. Redan numrerade verktygsbelägg är låsta och kan överskrida antalsgränsen, men aldrig tokenbudgeten; för stor låst kontext ger ett tydligt fel. Ingen fast slutgräns på sex källor kvarstår i denna väg.

Sökningen har arbetsgränser: 500 000 poster, 16 miljoner skannade tecken, 100 000 grafkanter, grafdjup två, åtta grafstarter och 240 kandidater per kanal. Utdrag begränsas till 2 400 token. Täckning redovisar stopp, bortfall och extraktionsluckor; rankad kontext är aldrig en fullständig inventering. PDF/OCR behåller sid- och extraktionsproveniens. Avbrott kontrolleras runt stegen och före publicering; replay använder sparade källor/plan utan nya anrop. `planning_usage` sparas separat och ingår inte i slutgenereringens kostnadsfält.

[Kanoniskt kontrakt och gränser](../graphdatabase.md#llamaindex-för-chatt-d-162), [verifiering](verification.md#d-162--llamaindex-för-chatt). Äldre D-152/D-161-avsnitt nedan beskriver de tidigare stegen; D-162 utökar efterföljande AI-kontext och nya klientfrågors fokus.

## IFC-relationsgraf, D-161

Blandad väggrelationsfråga och annan antalfråga behåller objektankaret. Grafantalet räknas; den andra beräkningen avstår och kräver en separat fråga med modellurval. Ingen automatisk scopebreddning eller falsk nolla.

Implementerat: `models.graph.build_ifc_graph` läser explicita IFC-relationer och kopplas från `models.index.build_ifc_index`. Grafen ligger i `semanticIndex.graph` och följer samma oföränderliga manifest/generation som produktindexet. Viewerprojektionen skickar fortsatt inte semanticIndex till 3D-laddningen.

`retrieval.structured.execute` skickar grafplaner till `retrieval.graph.execute`. Fryst startversion/generation kontrolleras; startnod och slutnoder hålls isär. Slutklass filtreras efter vägen och distinkta noder räknas före källgränsen. En bevisväg per returnerad nod sparas. Omvända steg följer samma IFC-kant bakåt; de påstår ingen fysisk flödesriktning.

`search` binder explicit startgeneration före frysning. `chat.tools`/språkigenkänningen stöder vald väggs fönster/dörrar och blandade frågor. Noll är verifierat endast relativt en komplett extraherad relationsfamilj. Saknad kapabilitet, felaktiga ändpunkter och arbetsgränser ger `value:null`. `coverage.unansweredCalculations` når AI-prompten även i blandade frågor. [Fullt kontrakt](data-and-api.md#ifc-relationsgraf-d-161), [begränsningar och plan](../graphdatabase.md#ifc-relationsgraf-d-161).

## RAG vid obesvarad modellfråga, D-152

Chatten anropar retrieval med calculation_fallback=True. En implicit beräkning utan värde går vidare till rank_passages: lexikal sökning i samma frysta PDF-text, IFC-egenskaper/relationer och tillåtna anteckningar. Ingen ny fryspunkt eller bredare urval tillkommer. En uttrycklig structuredQuery behåller sitt beräkningskontrakt.

chat/tools.py samlar obesvarade delfrågor med återstående fråga före sökningen. Misslyckade verktyg sparas som diagnostik, men deras förtydligandetext fogas inte till svaret. Lyckade beräkningar visas en gång. chat/workflow.py skickar frågan, utdrag, söktäckning och eventuell fryst bild till AI även utan träffar. Prompten skiljer synligt antal, källbelagt antal och exakt beräkning samt begär konkret saknad uppgift i stället för exempel på enklare frågor.

Källnummerkontroll är fortsatt identitetskontroll, inte automatisk faktagranskning. Ingen AI-genererad SQL, ny grafmotor, embedding eller generell relationsfrågeplan införs. Sökningen är fortfarande begränsad och kan missa relevant originalinnehåll. [API](data-and-api.md#rag-i-chatten-d-152), [prov](verification.md#d-152--rag-vid-obesvarad-modellfråga).

## Återkontroll, D-146

`models/finding_identity.py` äger revisionsoberoende fyndnycklar och jämförbara mått. `models/analysis.py` ger explicita kontrollbelägg för frysta objekt-/portpar. `issues/rechecks.py` äger ursprungsfynd, kontraktsjämförelse, fyra statusar och aktuell/historisk presentation. `jobs/queue.py` fryser mål för alla modelljobb; `analysis/model_jobs.py` validerar källor och publicerar jämförelser atomiskt. `chat/workflow.py` fryser återkontrollkontext och svarar deterministiskt på den avgränsade frågan om valt problem är löst. [Lagring och relationer](data-and-api.md#ärendets-återkontroller-d-146).

## Objektgranskningar, D-145

`api/reviews.py` validerar byggnad, fråga, filter och frysta generationer. `retrieval/reviews.py` väljer modellrevisioner från det uttryckliga urvalet, fryser dem genom `freeze_scope` och samlar hela matchningen från `structured.execute`. Kompakta rader sparas som `Entity(kind='object-review')`; inga klientskickade medlemslistor accepteras. Modellspecifika våningar binder version/generation/vånings-ID. Det nya egenskapsvillkoret `missing` omfattar saknad egenskap samt ett entydigt null-/blankvärde, aldrig dubbla motstridiga egenskaper.

Förberedelse skapar en namnlös snapshot; namngivning använder `entities.mutate` och revisionskontroll. Sparat medlemskap/underlag förändras inte vid ny modellgeneration. Egenskapsdetaljer läses från originalgenerationen. Utvärderingen är deterministisk och gör inga AI-anrop; ordinarie chattflöde består. [API/lagring](data-and-api.md#objektgranskningar-d-145), [körbevis](verification.md#d-145--gemensamt-objekturval).

## Utvärdering, D-140

`workspace.cli.evaluate_chat` behåller sex nätfria syntetiska routing-/antalprov. `workspace.cli.evaluate_baseline` kompletterar med låsta verkliga IFC/PDF-källor i en ny isolerad installation, riktig import och valbar livechatt/bild. Resultat och granskningar binds med hash; korrekthet/källstöd/fullständighet sammanställs separat från tid/kostnad. CLI:t ändrar inget produktbeteende och använder befintliga API-/workerflöden. [Testkontrakt](cross-document-test-plan.md#u06--körbar-gemensam-baslinje-d-140), [kommandon](development.md#gemensam-utvärderingsbaslinje-d-140), [körbevis](verification.md#d-140--gemensam-utvärderingsbaslinje).

## Mappar för rotmoduler, D-132

Även återstående rotfiler är nu sorterade. `workspace/` innehåller bara `__init__.py` och paketen nedan. D-132 kompletterar D-131:s funktionsuppdelning med tre mappar:

| Paket | Innehåll |
| --- | --- |
| `core/` | `db`, `blobstore`, `entities`, `references`, `history`, `schemas`, `observability`: gemensam infrastruktur och datakontrakt. |
| `app/` | [main.py](../bim-main/backend/workspace/app/main.py): appfabrik, lifespan, auth/status och frontendmount. API-grupper finns fortsatt i `api/`. |
| `cli/` | `worker`, `processing`, `maintenance`, `index_models`, `legacy_import`, `evaluate_chat`: körkommandon och processgräns. |

Start: `workspace.app.main:app`. Drift: `python -m workspace.cli.<kommando>`; telemetrikontroll: `python -m workspace.core.observability`. De gamla rotmodulvägarna är borttagna; alla kända repoanrop, inklusive Docker, Compose och shellstartare, följer nya namn. Filbaserna för `.env`, standarddata och frontend `dist` är oförändrade. Processing behåller timeout/processgrupp, fsync och explicit native-processavslut. Ingen databas eller originalfil flyttas. [Beslut](decisions.md#mappar-även-för-backendens-rotmoduler), [körbevis](verification.md#d-132--mappar-för-rotmoduler).

[D-131](#ansvarsfördelning-d-131) delade funktionsansvaret efter [API-flytten D-130](#api-mappar-d-130). D-132 ovan sorterar även rotmodulerna. D-129 nedan bevarar förslagets ursprungliga inventering.

## Ansvarsfördelning, D-131

Hela `bim-main/backend/workspace` har nu tydliga funktionspaket. `service.py` och `intelligence.py` är ersatta av ansvarsspecifika moduler; `worker.py` är tunn CLI-ingång. Efter D-132 ligger även gemensam kod, appstart och driftverktyg i egna mappar. Tabellen visar aktuella kodhem.

| Hem | Aktuellt ansvar och viktiga filer |
| --- | --- |
| `api/` | HTTP-adaptrar och routeordning. Chattens stream-endpoint delegerar nu till `chat/workflow.py`. |
| `documents/` | [versions.py](../bim-main/backend/workspace/documents/versions.py): uppladdning, versionssekvens och dokumentdata. [geometry.py](../bim-main/backend/workspace/documents/geometry.py): sidkontroll, geometri och mått. PDF/OCR och planPage finns i samma paket. |
| `models/` | IFC-parser, konvertering, semantiskt index, generationsåtkomst, bounds och geometrisk analys: `parser`, `conversion`, `index`, `generations`, `bounds`, `analysis`. |
| `issues/` | [service.py](../bim-main/backend/workspace/issues/service.py): problemskapande och problemdata. HTTP/bilagehanteringen ligger i `api/issues.py`; revisionsjournalen delas med övriga entiteter. |
| `retrieval/` | [scope.py](../bim-main/backend/workspace/retrieval/scope.py): exakta versioner/generationer/anteckningar. `search` rankar, `structured` beräknar, `lexical` poängsätter. `notes` äger anteckningsurval/källor och `answers` formar beräknings-/ärendesvar. Sökningen importerar inte längre chattens formatteringsmodul. |
| `chat/` | [workflow.py](../bim-main/backend/workspace/chat/workflow.py): beständigt request-/provider-/SSE-flöde med bevarad generator. `tools`, `evidence`, `recovery` och `visual_context` har separata roller. |
| `analysis/` | `schemas` och `provider` delar analyskontrakt/klientinställningar. `report` och `drawing` tolkar underlag; `publication` publicerar ritningsmodell. `jobs`/`model_jobs` driver frysta jobb, `coverage` räknar täckning och `placement`/`proposals` hanterar förslagsdata. |
| `jobs/` | [queue.py](../bim-main/backend/workspace/jobs/queue.py): köläggning, claim, lease, heartbeat och enda `LostLease`-klassen. [runner.py](../bim-main/backend/workspace/jobs/runner.py): hälsa, körloop och dispatch. `indexing` publicerar PDF-/IFC-generationer; `status` formar jobbdata. |
| `core/` | [entities.py](../bim-main/backend/workspace/core/entities.py): entitetsåtkomst och atomisk revisionsuppdatering. [references.py](../bim-main/backend/workspace/core/references.py): byggnads-/versions-/käll-/platsvalidering. `db`, `blobstore`, `history`, `schemas` och `observability` återanvänds; processgränsen ligger i `cli/processing`. |
| `app/`, `cli/` | Appstart i `app/main.py`; worker, processing, maintenance, index_models, legacy_import och evaluate_chat i `cli/`. Telemetrikontroll i `core/observability.py`. |

```text
workspace/
  api/          HTTP, indata och routing
  documents/    PDF/OCR, versioner, sidmetadata och mått
  models/       IFC, mesh, semantik, generationer och geometri
  issues/       problemskapande och problemdata
  retrieval/    fryst urval, sökning, beräkningar och underlagssvar
  chat/         meddelandeflöde, verktyg, bild och återhämtning
  analysis/     rapporter, ritningsmodell, analysjobb och förslag
  jobs/         kö, lease, workerloop och indexeringsjobb
  core/         databas, bloblager, entiteter, referenser, historik, schema, telemetri
  app/          appfabrik, lifespan, auth/status och frontendmount
  cli/          worker, processing, maintenance, index_models, legacy_import, evaluate_chat
```

Anropsriktning: API → arbetsflöden → ansvarsspecifika funktioner. `chat.workflow` använder retrieval, källkontroll och samma beständiga meddelanden. Runner → index-/analysjobb → gemensam kökontroll; kön importerar inte runner/hanterare. Delade servicehjälpare har en ägare och anropas genom den ägarens modul. Funktioner som tar `session` använder fortsatt anroparens transaktion. Modell-/PDF-motorer kör i samma subprocessgräns som tidigare.

De gamla interna Python-importvägarna för flyttade moduler ersätts av paketen ovan. Samtliga kända repoanrop, inklusive `bim-data/scripts/recover_dental_mep.py`, är uppdaterade. Testernas monkeypatchar pekar på den modul som verkligen äger funktionen; återexporter används inte som generell proxy. Gemensam `client`-fixtur finns i `tests/conftest.py`, syntetiska byggare i `tests/helpers.py`; tester importerar inte längre andra testmoduler för dem.

Handler-/algoritmkroppar, konstanter, felstatusar, källidentiteter och transaktioner är bevarade efter normalisering av import-/ägarreferenser. Chattgeneratorn har flyttats sammanhållen och dess OpenAI-/källpolicy är densamma. Worker-CLI:ns `.env`-bas har justerats för den extra mappnivån; loggernamnet `workspace.worker` behålls. Inga nya paket, databasmigreringar, sökfunktioner eller AI-planerare tillkommer. [Körda kontroller och avgränsningar](verification.md#d-131--hela-backendens-organisation), [beroenden](dependencies.md#backendens-ansvar-d-131), [beslut](decisions.md#hela-backendens-ansvarsfördelning).

## API-mappar, D-130

24 oktober 2026: API-etappen minskade `main.py` från 1 218 till 114 rader. Appfabrik, lifespan, auth/status, valideringsfel, cacheägande och frontendmount låg kvar. 62 funktioner flyttades mekaniskt till `api/`; handlerkroppar och transaktionsgränser behölls. Samtliga 69 HTTP-registreringar, deras ordning och hela OpenAPI-kontraktet var identiska med före flytten. D-131 ovan anger dagens vidare uppdelning.

| Fil under `workspace/api/` | Ansvar |
| --- | --- |
| [router.py](../bim-main/backend/workspace/api/router.py) | Registrerar grupper i ursprunglig ordning under `/api/v1`. |
| [dependencies.py](../bim-main/backend/workspace/api/dependencies.py) | Läser databas från aktuell requests app; samma `get_database` återexporteras från `main` för befintliga overrides. |
| [capabilities.py](../bim-main/backend/workspace/api/capabilities.py), [buildings.py](../bim-main/backend/workspace/api/buildings.py) | Förmågor, byggnader och arbetsytehämtning. |
| [documents.py](../bim-main/backend/workspace/api/documents.py) | PDF-/modelluppladdning, versioner, sidkoppling, sidtext och modellmanifest/artefakt. |
| [issues.py](../bim-main/backend/workspace/api/issues.py) | Problem, revisionshistorik och aktuella/historiska bilagor. |
| [drawing_tools.py](../bim-main/backend/workspace/api/drawing_tools.py) | Annotationer, kalibrering, mått och revisionsinpassning. |
| [search.py](../bim-main/backend/workspace/api/search.py) | Sök-API; själva sökningen ligger efter D-131 i `retrieval/`. |
| [chat.py](../bim-main/backend/workspace/api/chat.py) | Bildkontext, konversationer och beständigt stopp. Stream-endpointen delegerar efter D-131 till `chat/workflow.py`. |
| [jobs.py](../bim-main/backend/workspace/api/jobs.py) | Jobbstatus/retry/cancel, analysköläggning och förslagsbeslut. |
| [dev.py](../bim-main/backend/workspace/api/dev.py) | Befintlig flaggskyddad demoseedning. Process-pending ligger med övriga jobbroutes. |

Under D-130 importerade routers inte `main` och använde då befintliga service-/schema-/worker-moduler; D-131 ersätter deras interna importvägar enligt ansvarskartan ovan. Flera appinstanser delar statslösa routefunktioner, medan databaser, viewer-cache och dependency-overrides ägs per app. Under denna API-etapp ändrades inte start-/CLI-vägar, `.env`, datarot eller frontendens `dist`; D-132 ändrar senare modulnamnen. [Verifiering](verification.md#d-130--försiktig-api-flytt), [beroenden](dependencies.md#api-flytt-d-130), [beslut](decisions.md#försiktig-api-flytt-med-oberoende-review).

[D-118:s förundersökning](../graphdatabase.md) dokumenterar det tidigare språk-/routingstoppet. [D-152](#rag-vid-obesvarad-modellfråga-d-152) för frågor vidare till RAG/AI. Typad AI-frågeplan och generell BIM-graf är fortsatt föreslagna etapper.

[Langfuse, D-115](langfuse.md): RequestTrace och geometriska workerjobb exporterar valfria metadata, modell, faktisk tokenförbrukning och tider. SDK/exportfel isoleras från svarsvägen. API-/workeravslut tömmer kön; operatörs-CLI hanterar anslutningskontroll och granskade kvalitetspoäng.

D-114 tillför frysta modell-/PDF-bilder i chatten; se [aktuellt bildkontrakt](visual-chat.md). Äldre beskrivningar av text-only-chatten nedan gäller flödet utan bifogad bild.

För källbelägg och återstående BIM-RAG, se [analysen](bim-rag-analysis.md). D-066–D-068 implementerar B0–B1 i [byggplanen](bim-rag-analysis.md#byggplan-för-objekt-anteckningar-och-utveckling): anteckningsrevisioner, generationsbundna modellkällor och gemensam objekt-/anteckningssökning. D-083 tillför en produktinventering från IFC, typade egenskaper/enheter/relationer och beräkningar över valt underlag. Hela IFC-schemat, tidsjämförelse och hybridrankning täcks inte av D-083.

Aktuell implementation är [workspace.app.main:app](../bim-main/backend/workspace/app/main.py). Den äldre FFU-appens routes, LlamaParse, embeddings och datumfunktioner är dokumenterad historik i [backendinventeringen](backend-audit.md) och [raderingsjournalen](repo-audit.md#raderingsjournal-äldre-backend). Workspace importerar inte legacy-appen, öppnar inte dess databas automatiskt och använder inte dess index. Den gamla hybrid-, referens-, highlight- och tidslinjefunktionen har ingen full workspace-motsvarighet.

[Data och API](data-and-api.md) äger HTTP-kontrakten. [Utveckling](development.md) äger start, miljö och drift. [Implementationsplanen](../IMPLEMENTATION_PLAN.md) innehåller även sådant som fortfarande återstår; dess tidigare rekommendationer är inte alla implementerade.

## Moduler och faktisk funktion

[Ansvarskartan ovan](#ansvarsfördelning-d-131) äger funktionspaketens filkarta. D-132 placerar gemensam infrastruktur i `core/` och driftkommandon i `cli/`:

| Modul | Ansvar |
| --- | --- |
| [db.py](../bim-main/backend/workspace/core/db.py) | Schema 2, explicit uppgradering, PostgreSQL/SQLite och transaktioner. |
| [schemas.py](../bim-main/backend/workspace/core/schemas.py) | Strikta Pydantic-indata, finita tal och typade koordinater. Analysens interna schemas finns i analysis/schemas.py. |
| [entities.py](../bim-main/backend/workspace/core/entities.py), [references.py](../bim-main/backend/workspace/core/references.py) | Gemensam entitetsåtkomst/revisionsuppdatering respektive käll-/plats-/versionskontroll. |
| [history.py](../bim-main/backend/workspace/core/history.py) | Oföränderliga snapshotar, tombstones och historiska bilagor. |
| [blobstore.py](../bim-main/backend/workspace/core/blobstore.py) | Oföränderliga nycklar, SHA-256 och valfri S3-lagring. |
| [observability.py](../bim-main/backend/workspace/core/observability.py) | Spårning och valfri Langfuse-export samt operatörs-CLI. |
| [processing.py](../bim-main/backend/workspace/cli/processing.py) | Tidsbegränsad PDF-/IFC-/analys-subprocess och bevarad barnprocessingång. |
| [worker.py](../bim-main/backend/workspace/cli/worker.py) | Tunn CLI till jobs.runner; kö/index-/analysarbete ligger i respektive paket. |
| [maintenance.py](../bim-main/backend/workspace/cli/maintenance.py) | Databassnapshot, backup, restore och explicit schemaövergång. |
| [index_models.py](../bim-main/backend/workspace/cli/index_models.py), [legacy_import.py](../bim-main/backend/workspace/cli/legacy_import.py), [evaluate_chat.py](../bim-main/backend/workspace/cli/evaluate_chat.py) | Uttrycklig omindexering, legacyinventering/import respektive avgränsad chattutvärdering. |

Runtimeberoenden är versionslåsta i [requirements-workspace.txt](../bim-main/backend/requirements-workspace.txt) och den valfria observability-filen. Den gamla opinnade kravfilen beskrivs i [raderingsjournalen](repo-audit.md#raderingsjournal-äldre-backend).

## Start, schema och lagring

FastAPI-livscykeln skapar en separat workspace-databas. `DATABASE_URL` väljer PostgreSQL eller SQLite. Utan variabeln används `workspace.db` under `PERSIST_DIR/workspace`; utan `PERSIST_DIR` blir roten `backend/.workspace-data/workspace`. Inga gamla PDF:er eller `ffu.db` kopieras vid start.

`Database.migrate()` skapar nytt schema 2 och avvisar befintligt schema 1 före någon tabelländring. `Database.upgrade()`/`python -m workspace.cli.maintenance upgrade` uppgraderar uttryckligen 1→2 med skrivande processer stoppade; se [utveckling](development.md#uppgradering-till-schema-2). Ingen generell ALTER-/Alembic-kedja finns. Befintliga anteckningsheads får baslinje med känt revisionsnummer och separat registreringstid; förlorade mellanrevisioner uppfinns inte. Kända aktuella modellmanifest binds till sin generation; generationlös legacy-modell får en ny märkt baslinje. Första tabellskapandet ska slutföras i API:t före parallell workerstart. Ingen byggnad/demodata skapas automatiskt; testseed kräver `seed_demo=True`. D-060/D-066.

Originalfilen strömmas i bitar till en ny UUID-baserad lagringsnyckel. Standardgränsen är 100 MiB per fil. Namn används för presentation, aldrig för att ersätta en tidigare fil. Versionspost och köjobb skapas i samma databastransaktion. En misslyckad ny version ersätter inte föregående färdiga version.

Med `WORKSPACE_S3_BUCKET` publiceras blobbar i S3; API och worker kan då ha olika lokala cachemappar. Uppladdning använder villkoret `IfNoneMatch='*'`. En befintlig nyckel får bara återanvändas om lagrad SHA-256 stämmer. Hämtade original, modellartefakter och bilagor kontrolleras mot sina lagrade hashvärden. Ingen live-S3-installation har verifierats; lagringsadaptern har testats med en minnesadapter.

Misslyckad databascommit efter en redan lyckad blobpublicering kan lämna en oanvänd blob. Automatisk garbage collection och lagringslivscykel finns inte. Radering/arkivering av domänobjekt skriver inte om historiska original.

## PDF och indexgenerationer

Flödet är uppladdning → oföränderlig filversion → `pdf-index`-jobb → verklig sidvis PyMuPDF-extraktion → sidmetadata och chunks → ny indexgeneration → atomisk publicering.

Varje verklig PDF-sida får egen metadata, även en tom eller skannad sida. Text delas i fönster om högst 1 400 tecken med steg 1 200. Tom text ger `textStatus: no-text`. D-090 OCR-tolkar textsaknade sidor lokalt. `textSource` skiljer native text från OCR, och extraktionsmetadata sparas i `Generation.config.pages`; [beteende, gränser och drift](ocr.md).

En ny bearbetning skapar nya generationer och chunk-ID:n. Tidigare generationer och chunks raderas inte. Historiska chattkällor fortsätter peka på den generation och de filbyte som valdes när svaret startade. Rapportanalys sparar också sitt generationsscope när jobbet köläggs.

Dokumentets aktuella version flyttas endast framåt i versionssekvens efter lyckad bearbetning. Ett långsamt V2-jobb som avslutas efter V3 gör inte V2 aktuell. Omindexering av samma version använder `active_job_id`; ett äldre bearbetningsjobb kan bevaras som historisk generation utan att ersätta den senare publicerade generationen.

## Jobb, lease och publicering

Kön är implementerad i `workspace_jobs`. **Procrastinate används inte.** API och separat `python -m workspace.cli.worker` delar samma kö. Lokal startupworker kan uttryckligen aktiveras; utvecklingsendpointen `process-pending` kräver separat flagga.

Status är `queued`, `running`, `succeeded`, `failed` eller `cancelled`. Claim sker med villkorad uppdatering; PostgreSQL använder även `FOR UPDATE SKIP LOCKED`. SQLite tar skrivlås före läsning i claim/publicering eftersom SQLite ignorerar `FOR UPDATE`.

En claim har unik token och 120 sekunders lease. Heartbeat förnyar var 20:e sekund. Publicering kontrollerar token, terminal status och faktisk lease giltighet under lås. Utgångna lease återköas upp till tre försök; därefter markeras jobbet och aktiv ofärdig version som misslyckade. Manuellt retry gäller misslyckade jobb under försöksgränsen. Avbryt serialiseras med publicering; ett redan lyckat jobb förblir lyckat.

D-104: workerloopen överlever fel i köhämtning, bearbetning och felregistrering. Återförsök väntar 1, 2, 4, 8, 16 och sedan högst 30 sekunder; lyckad iteration återställer väntan och stopp avbryter den. SQLAlchemy OperationalError/InterfaceError och pool-timeout under bearbetning lämnar beständig jobbstatus till lease recovery. Ett commit vars svar tappats kan redan vara lyckat och får inte skrivas över. Andra bearbetningsfel förblir terminala; felregistreringen kontrollerar ägarskap under lås.

Heartbeat försöker igen efter fel och kontrollerar aktuell lease efter låsväntan via samma `owns` som publicering. Den återupplivar aldrig utgången lease. Ett avbrott kan därför kräva upp till 120 sekunder från senaste heartbeat, plus poll-/återförsöksväntan, innan jobbet tas igen. Taket tre jobbclaims kvarstår. Inga nya paket, tabeller eller migreringar. API-lifespan → WorkerHealth ← köpoll/heartbeat ger processlokal hälsa; [statuskontrakt](data-and-api.md#workerhälsa-d-104), [driftgränser](development.md#återhämtning-och-hälsa-d-104).

PDF/IFC körs i en separat child process. Standardtidsgränsen är 180 sekunder och kan ställas mellan 1 och 3 600 sekunder. Vid timeout dödas processgruppen; halvfärdiga artefakter publiceras inte som klara. Detta är en tidsgräns, ingen bevisad minnesgräns eller generell säkerhetssandbox. Analysens externa AI-anrop har egna timeoutvärden och ligger utanför databastransaktioner.

## Sökning och chatt

D-081 för vidare fryst `searchScope/searchCoverage` till första citations-eventet, slutligt meddelande, historikläsning och återspelning av samma request. Filtitel/revision/typ sparas med versions-ID; underlaget återskapas inte från senare projektmetadata. `returnedCount/resultLimit/truncated` beskriver resultatlistan. Lexikal modellranking söker upp till en extra kandidat för att upptäcka avkortning; inget fullständigt träffantal påstås. [Fält och slutstatus](data-and-api.md#chattens-underlag-och-svarsslut-d-081).

AI:s normala stopp och svarstext krävs för `completed`. Längdgräns, innehållsfilter, oväntad avslutsorsak, tomt svar eller avslutad leverantörsström utan stopp ger `incomplete` och en sparad orsak; giltig deltext behålls. Befintligt cancel- och terminalskydd gäller även denna status. Ett normalt avslut säger inget om fullständig söktäckning eller semantiskt stöd för varje påstående. [Verifiering](verification.md#d-081--chattens-underlag-och-ofullständiga-svar).

D-072 tillför en strukturerad ärendelista för igenkända frågor om rapporterade/sparade problem, inklusive de rapporterade felskrivningarna. Frysta aktuella issue-revisioner inom valt scope listas utan ordpoäng; PDF-kommentarer blir inte rapporterade ärenden. Chatt visar högst 50 med totalantal/avkortning och `mode:records`, utan AI-anrop. Valda problem får separat revisionscitation för vanliga följdfrågor. `chat_evidence.py` äger formattering och referenskontroll; [kontrakt](data-and-api.md#ärendelista-och-källkontroll-d-072).

AI-text samlas före första token och numrerade hänvisningar kontrolleras mot just denna frågas citationer. Fel ger lokala källutdrag; helt tom evidens utan valt problem besvaras lokalt utan provider. Cancel förblir aktivt under buffring. Innehållsstöd för varje enskilt påstående är inte automatiskt bevisat.

Den tidigare sökvägen använder lokal lexikal ranking och D-083:s strukturerade modellfrågor. Vanlig modellsökning matchar typade objektfält, egenskaper och relationsmål från det generationsbundna indexet; PDF och anteckningar använder ordmatchning. Dess standardgräns på sex källutdrag, modellöversikt på 2 400 tecken och objektutdrag på 1 800 tecken är inte längre AI-RAG:s slutgränser: D-162 ovan tillför frågeplanering, flerkanalsfusion och tokenbudget. Embeddings och BM25/FTS ingår fortfarande inte.

**Strukturerat IFC-index, D-083:** `manifest.semanticIndex` schema 1 innehåller alla `IfcProduct`, även produkter utan representation eller lyckad triangulering. Renderingslistan `manifest.objects` och mesh-artefakten innehåller fortsatt enbart renderbara objekt; semantiken dupliceras inte i geometriartefakten. `coverage:ifc-products` anger produktinventering, medan `propertyCoverage:supported-ifc-properties` anger avgränsat egenskapsstöd. `inventoryComplete` och varningar redovisar identitets-/extraktionsproblem. Detta är inte ett fullständigt IFC-schema eller ett bevis på korrekt modellinnehåll.

Indexet bevarar skalärtyper, Pset-/Qto-sökvägar, ärvda typegenskaper med förekomstens värde som överordnat samt containment-, aggregate-, typ-, grupp-/system- och materialrelationer. Identiska upprepade egenskaper förenas; motstridiga värden på samma sökväg bevaras som tvetydiga. Enhet hämtas från egenskapen eller dess deklarerade projektenhet. Kända multiplikativa SI-/konverteringsenheter får separat SI-värde; saknad, okänd, härledd eller offsetbaserad enhet ger ingen gissad omräkning. Ett numeriskt värde utan enhet blir inte dimensionlöst. IFC:s uttryckliga count-/ratio-typer kan däremot ha enheten `1`.

`structuredQuery` i sök-/chattrequest kan filtrera objektklass, exakt vånings-ID, typade egenskaper och relationsmål. Antal och summor beräknas över alla matchande indexobjekt i det frysta urvalet före källistans limit. Identiteten är filversion + indexgeneration + objekt-ID; samma GUID i olika discipliner slås inte ihop till ett byggnadsantal. Summering kräver exakt egenskapssökväg och kompatibla SI-värden. Saknade, okända eller tvetydiga värden och ofullständig täckning redovisas, inte som verifierade totaler. Enkla svenska antalfrågor och summor med exakt sökväg kan tolkas lokalt; okända avgränsningar ger ett förtydligande. Beräkningsresultat, fråga och täckning sparas med meddelandet och besvaras lokalt utan AI-beräkning.

Äldre generationer får read-only-adaptern `coverage:manifest-only` och okända egenskapsenheter. `python -m workspace.cli.index_models` inventerar utan ändring; `--apply` extraherar originalets semantik och publicerar en ny generation med samma hashkontrollerade mesh. Originalhash, pågående jobb och aktuell generation kontrolleras; en konkurrerande publicering ersätts inte. Gamla generationer och deras citationer bevaras. Nya importer får indexet automatiskt; importens tidigare krav på användbar mesh består. [Kontrakt och drift](data-and-api.md), [utveckling](development.md), [verifiering](verification.md).

`retrieval.scope.freeze_scope` kopierar exakt filgeneration, modellmanifest, chunkinnehåll och anteckningsrevisioner före `rank_frozen`. Nuvarande problem-/anteckningstext och PDF-kommentarer söks med egna `entityRevision`-källor; bilageinnehåll indexeras inte. `includeNotes` väljer anteckningar. `noteScope:linked` kräver uttrycklig koppling till valt underlag; `project` inkluderar även Ej placerade i byggnaden. Explicit `versionIds:[]` ger inga källor. `objectRef` validerar modellversion/generation/objekt inom filurvalet och begränsar anteckningarna till verkliga objektlänkar. Dokumenttext vid objektsökning kräver underlagslänk och ska fortfarande ingå i valt filscope. D-083:s beräkningar använder samma frysta urval och breddar det inte.

D-070 filtrerar vanliga svenska frågeord före ordmatchning. Gemener `du` ska inte träffa den tekniska egenskapen `DU`; uttryckligt versalt `DU` kan fortfarande sökas. Sju uttryckliga rörformer lägger till `IfcPipeSegment`/`IfcPipeFitting` som söktermer utan att ta bort de svenska orden. D-070 behöll då scope, frysta källor, ordpoäng och högst sex träffar; D-162 ersätter AI-kontextens slutgräns. Detta var en avgränsad lexikal rättning, inte generell språk-/IFC-förståelse; [körbevis](verification.md#d-070--svenska-rörfrågor-22-oktober-2026).

Modellkällor och nya modellplatser binder `indexGenerationId`; manifest/artefakt kan öppnas med `generationId`. Oföränderliga manifest sparas i `Generation.config.manifest`, medan `Version.manifest` är aktuell projektion. Reindexfel eller pågående reindex tar inte bort en tidigare färdig generation från standardurvalet. Objektutdrag kan sakna navigeringspunkt; modelldata utan punkt är ingen verifierad problemplats. Legacy-modellkälla utan generation visas som sparat utdrag/original med okänd konverteringsgeneration.

[Den källbelagda BIM-RAG-analysen](bim-rag-analysis.md) är en tidigare analys. D-083 utökar D-059:s modellmetadata med separat IFC-extraktion och strukturerade beräkningar; hybridindex och fullständiga IFC-relationer återstår. Äldre generationer utan nytt index ser fortfarande endast konverterade manifestobjekt. Våningsantal gäller respektive modells registrerade IFC-våningar och summeras inte till ett deduplicerat byggnadstal över discipliner.

Efter [D-137](development.md#ai-alltid-aktiv-d-137) använder vanlig chatt alltid OpenAI. Saknad nyckel eller leverantörsfel ger ett misslyckat svar. Deterministiska beräkningar/ärendelistor och källskydd behålls; de är inte konfigurerbara AI-lägen.

I uttryckligt `openai`-läge skickar chatten frågan, tidigare användarfrågor och denna frågas frysta källutdrag till OpenAI. Tidigare assistentsvar återanvänds inte i prompten: de kan innehålla text utanför nytt scope och deras källnummer gäller ett annat svar. Full historik finns kvar i databasen/UI. Rapportanalys skickar avgränsade textutdrag; ritningsanalys skickar en renderad bild av vald sida. Modellnamn kommer från serverkonfigurationen. Live-anrop, kontobehörighet, kostnad och kvalitet hos externa modeller har inte verifierats av den lokala testsuiten.

Chattvägen skickar ingen modellvy, skärmbild eller geometri och utför ingen kollisionsanalys. D-069 tar bort det lokala startscriptets hårdkodade `sources`; [konfiguration och omstart](development.md#konfiguration) styr aktivering, med separat [körstatus](verification.md#d-069--ai-läge-från-konfiguration-22-oktober-2026).

Servern lagrar meddelanden, status, request-ID, versionsscope, generationer och citationer. Historik och vald problemrevision fryses vid requeststart. Vald problemkontext innehåller användarens titel, beskrivning, status, plats och källreferenser, tydligt skilda från verifierad analys. Utelämnad versionslista väljer alla aktuella färdiga dokument-/modellrevisioner i byggnadens oarkiverade projektinnehåll, även med valt problem. Explicit lista vinner; `[]` ger inga källor. Bilagors text läses inte automatiskt in. Requestskapandet serialiseras per konversation för säkra samtidiga återförsök. Dokument- och modelltext behandlas som underlag, aldrig som applikationsinstruktioner. Stoppa svar sparar `interrupted`; sena skrivningar får inte återöppna ett terminalt meddelande. Ett redan färdigt svar förblir `completed`. Vid nätfrånkoppling kan upptäckt och stängning av ett pågående externt anrop dröja till nästa streamsteg; HTTP-abort bevisar inte omedelbart stopp hos leverantören.

## Chattrouting, D-139

Historiskt beteende nedan: D-152 ovan ersätter stoppet för okända antal och tomma sökträffar. Dubbleringsrättningen och lyckade beräkningsresultat består.

`chat.tools.plan_tools` delar högst fyra explicita frågedelar vid frågetecken, semikolon och stödda former av ”och”. Även okända antal/avgränsningar får ett eget `ifc-query`-resultat med `unsupported` och `value=None` i blandade frågor. Återstående text kan därför sökas och besvaras separat. Ensam antalfråga följer fortsatt `search → infer_query → execute → calculation_answer`; okänd el-/antalfras blir ett förtydligande före lexikal sökning och AI.

`chat.workflow` fogar verktygssvaret till exakt en gång, även vid tom källista utan valt ärende. Då visas även kvarvarande frågetext med uttryckligt saknat källstöd. När AI används får den endast kvarvarande fråga som aktuell användartext; fryst bildmetadata/bild och verktygsresultat behålls som underlag. Servern instruerar AI att inte upprepa verktygsresultat och bevarar källnummerkontrollen. Detta är ingen semantisk garanti för modellens fria formuleringar. Partiella beräkningar behåller sin begränsning och blir inte säkra totaler.

Fler än fyra delar och annan fri språkstruktur får ingen ny planerare. Providerfel behåller befintlig felstatus; verktygstext publiceras fortfarande efter leverantörssteget i den grenen. [D-118:s separata bedömning](../graphdatabase.md#separat-bedömning-efter-u05-d-139), [regressionsprov](verification.md#d-139--chattrouting).

## Modellvisning och koordinater

IFC-original konverteras med IfcOpenShell till verkliga trianglar, objekt-ID:n, våningar och egenskaper. IFC-placeringar och enheter appliceras av konverteraren; axlar roteras en gång från IFC Z-up till viewer Y-up: `(x,y,z) → (x,z,-y)`. Modeller med samma ingenjörskoordinater får gemensamt origo, utan separat centrering per disciplin. CRS-/IfcMapConversion-reprojektion härleds inte automatiskt.

D-060 använder iterator med lokal geometri och två trådar för återanvända representationer. Engine-geometrins meterbaserade instansmatris appliceras före Y-up; källenhetsskalan appliceras inte igen. Representerade produkter utan triangulerat iteratorresultat ger varning. Manifest och publicerad indexgeneration anger faktisk konverterare (`ifcopenshell-iterator-mesh-v2`); mesh-format/schema och tidigare artefakter behålls.

Manifestet anger format, objekt, våningar, bounds, meter, axlar, origo och `modelToBuilding`. Det är `mesh-json`, inte XKT. Tydligt märkta demomodeller är exempelgeometri, inte importerade kundmodeller. Syntetiska IFC-fall har verifierats; kvalitet och prestanda för representativa kundfiler återstår att mäta.

PDF-geometri använder **oroterade PyMuPDF-punkter med origo uppe till vänster**, x åt höger och y nedåt. Metadata innehåller verklig rotation, CropBox, UserUnit och `pdfToPage`. PyMuPDF-sidan sätts tillfälligt till rotation 0 i minnet för korrekt CropBox/UserUnit-transform; originalet sparas inte om. UserUnit är redan inräknad i sidmått och transform och får inte appliceras en gång till i klienten.

Kalibrering binds till exakt version och sida. Backend beräknar längd, area, omkrets och antal. Avstånd utan kalibrering avvisas. Ny kalibrering markerar äldre avstånd/areor för omräkning utan att tyst ändra deras historiska resultat. Revisionsinpassning använder antingen två verkliga punktpar eller en explicit transform från överlagringens sidrymd till basens sidrymd.

## Problem, bilagor och förslag

Problem sparar typad plats, kamera, synliga modellrevisioner och exakta källor. Ett stabilt `createRequestId` med innehållshash skyddar återförsök. Samma nyckel med andra data ger 409. Uppdateringar kräver `entityRevision`; stale ändringar ger 409. Geometri valideras före commit, inklusive NaN/Infinity, punktdimensioner, sidgränser och kamera.

Problem/annotationer har även append-only `EntityRevision` vid skapa/ändra/radera. Borttagning tar bort aktuell post men sparar tombstone och tidigare snapshots. Bilageändring höjer problemrevision och sparar exakt dåvarande bilageuppsättning i samma transaktion. Historiska fil-URL:er läser snapshotens blob/version och fungerar efter bortkoppling/radering. Sena create/upload-retry får inte återuppliva borttagna poster. `entityRevision` är fortsatt konfliktskydd; journalen är en separat beständig historik.

Bilagor är antingen `documentVersionReference` eller `uploadedBlob`. Referenser binds till revision och valfri sida; en identisk aktiv referens får inte läggas till två gånger. Valfritt `requestId` på dokumentreferensen skiljer ny återkopplingsavsikt från en gammal retry efter unlink. Filuppladdning med stabilt multipart-`requestId` kan återförsökas utan dubbla bilagor eller ny publicerad blob. Samma request-ID med andra filbyte/namn eller annan dokumentreferens ger 409.

Rapportanalys skapar beständiga problemförslag med källsida och initialt okänd plats. Efter D-137 används alltid strukturerad OpenAI-granskning och varje föreslaget citat måste kunna beläggas i källutdraget. Ingen lokal ordmatchning ersätter ett misslyckat AI-anrop. Användaren kan korrigera, placera, avvisa eller godkänna. Godkännande serialiseras och kan återförsökas utan dubbla problem.

Modell från ritning är ett **avgränsat genomförbarhetsprov**: en kalibrerad sida, synliga segment och angiven höjd. Efter D-137 ger bildbaserad AI segmenthypoteser som måste granskas. Ingen lokal vektorspårning används som ersättning. Det rekonstruerar inte dolda installationer eller garanterar att en ritningslinje är en vägg.

Modellförslag har en dold, arkiverad förhandsvisningsmodell. Geometriredigering skapar en ny oföränderlig meshversion; källa, sidmått, skala och proveniens får inte skrivas om. Godkännande visar modellen i arbetsytan. Tidigare förhandsvisningar och original finns kvar. Ett förslag är inte en verifierad relationshandling eller fullständig BIM-rekonstruktion.

## Import, backup och verifiering

Legacy-importens standard är read-only-inventering. Endast `--apply` kopierar till ny lagring och köar färsk extraktion. Gamla embeddings eller påhittad revisionshistorik importeras inte. Källfilens hash kontrolleras efter kopiering; förändrat original under kopiering avvisas. En mapping binder källdatabasens identitet, äldre dokument-ID och filhash till ny version. Import av samma kombination hoppas över. Ett senare ändrat original får i nuläget ett nytt Document, inte automatisk sammanslagning med tidigare import.

Backup läser en transaktionellt konsekvent databasögonblicksbild och alla schemadefinierade blobreferenser. Original och artefakter kontrolleras mot lagrade hashvärden. Restore kräver tom rot och tom måldatabas, rätt tabelluppsättning, exakt uppsättning refererade filer och giltiga checksummer före datainläsning. Restore startar inte automatiskt worker; beständiga jobb och deras lease följer med och återhämtas av kön vid senare körning.

Fokuserade tester finns för [versioner/API/racefall](../bim-main/backend/tests/test_workspace.py), [IFC](../bim-main/backend/tests/test_model_conversion.py), [AI-validering](../bim-main/backend/tests/test_intelligence.py), [backup/lager](../bim-main/backend/tests/test_maintenance.py) och [legacy-import](../bim-main/backend/tests/test_legacy_import.py). Syntetiska tester mot SQLite och lokal PostgreSQL är genomförda. De bevisar inte live-AI, live-S3, produktionsdrift eller kundmodellernas kvalitet.

`SITE_PASSWORD` är en gemensam installationsgrind. Ingen användaridentitet, organisationsisolering eller RBAC finns. Alla inloggade delar åtkomst till installationens byggnader. Servern kontrollerar relationer mellan byggnad, version, källa och problem; det ska inte beskrivas som individuell behörighetskontroll.

## Native PDF-runtime

`documents.pdf_engine.py` stänger av oanvänd layoutinference och ONNX-telemetri. PDF-/IFC-barnprocessen skriver och fsync:ar sitt resultat efter stängda filer och avslutas uttryckligen; förälderns timeout och generationspublicering gäller fortfarande. Detta undviker en observerad ONNX shutdown-loop efter redan färdig PDF-extraktion; D-048 och verifieringsprotokollet beskriver felet.

## Verkliga sökfall, D-076

`retrieval.notes.issue_statuses` filtrerar igenkända ärendelistor före antal/limit. `retrieval.search._query_terms` normaliserar avgränsade svenska dörr-/fönster-/rums-/väggord till IFC-typer samt rörformer till `rör`. Generiska IfcFlowSegment omklassas inte. Detta utökar lexikal sökning; det inför ingen generell språkförståelse eller helmodellberäkning.

PDF-sökningen behåller frysta textblocks hela innehåll, även de sista 200 överlappstecknen. En träff ger också lägre rankad kontext från samma fysiska sida, så en rubrikträff kan följas av sin fortsatta anmärkning. Varje källa behåller eget chunk-ID, revision, generation och sida; andra sidor tillkommer inte utan egen träff. Samma totala limit gäller, så långa sidor/rapporter kan fortfarande vara ofullständigt representerade. Vanliga `finns`/`många` filtreras som frågeord. [Verkliga bevis och begränsningar](real-buildings-verification.md).

## Sidbundna planritningar, D-084

documents.plan_pages.py validerar byggnad, dokument, färdig PDF-version, verklig sida och registrerade våningar före skrivning. Dokumentlås serialiserar ändringar även på SQLite. Entity(kind=planPage) är aktuell head; history bevarar snapshotar. Borttagning behåller inaktiv head och revisionsnummer. documents.versions.document_json exponerar planPages; schema 2 och befintlig backup/restore återanvänds. Plansidesmetadata blir inte automatiskt chattkälla. [Kontrakt](data-and-api.md#säker-sidkoppling-för-planritningar-d-084).

## Modellanalys och strikt parser, D-091/D-092

`models.parser.open_ifc` används av konvertering och geometrisk analys. Källhash och parserprovenance följer manifest/rapport. NUL-skadad STEP ger ett explicit korruptionsfel; partiella modeller accepteras inte som reparation. Dental får separata källbelagda disciplinexporter med egna revisioner.

`model-analysis` använder befintlig jobbkö, frysta generationer och tidsbegränsad barnprocess. `model_analysis_jobs` validerar källor och publicerar rapport/granskningsförslag under claim-lås; avbrutna resultat publiceras inte. Ingen direkt ändring av sparade problem. [Metod, täckning, rörmätning och källkedja](model-analysis.md).


## Rapportanalysens täckningskvitto, D-103

`analysis.report.analyze_report` returnerar validerade förslag samt faktisk skickad teckenlängd per källblock. Efter D-106 måste alla delar lyckas; citat valideras i respektive dels faktiska segment. Identiska citat/titlar/beskrivningar på samma revisions-/generationsbundna sida dedupliceras, medan olika fynd bevaras. Citat kontrolleras mot skickat prefix, och ett ofullständigt leverantörssvar avvisas. `analysis.jobs.process_analysis` läser jobbets frysta generationers sidmetadata och text; `report_coverage` bygger sid-/blockräknare och begränsningar. Kvittot sparas atomiskt med förslagen även när fyndlistan är tom. Lokal nyckelordssökning läser alla block även när fyndlistans gräns nåtts och redovisar bortfall av matchningar separat.

D-106 ersätter totalgränsen med automatisk delning av all indexerad text. Högst tre anrop pågår samtidigt per jobb; varje del innehåller upp till 40 segment om 1 800 tecken. Långa block delas med 200 teckens överlapp. Fler anrop innebär högre kostnad och längre total tid för stora rapporter. Generationsmetadata saknas för vissa äldre index; de får okänd extraktionstäckning. [Fullt kontrakt](data-and-api.md#rapportanalysens-täckning-d-103).

## Föreslagen organisation, D-129

Status: ursprungligt förslag 24 oktober 2026, genomfört i D-130/D-131 ovan. Avsnittets inventering och rekommenderade etapper bevarar planeringshistoriken. Omfattning: `bim-main/backend/workspace` och dess tester. Målet var att hitta rätt ansvar och kunna ändra en funktion utan att gå genom en gemensam samlingsfil. Ingen prestandaförbättring är uppmätt eller utlovad.

### Vad som behöver delas

Inventeringen före D-130 visade 31 Python-moduler plus `__init__.py`, totalt 6 493 rader. Tabellen bevarar det dåvarande nuläget och motiven. Flera delar var redan avgränsade, exempelvis bloblagring, modellgenerationer och IFC-index. Börja med samlingsfilerna:

| Nuläge | Konsekvens | Föreslagen delning |
| --- | --- | --- |
| [main.py](../bim-main/backend/workspace/app/main.py): 1 218 rader, 69 HTTP-registreringar inklusive routealias. Nästan allt ligger inuti `create_app`. | Appstart, HTTP, databasändringar, geometri och AI-flöde måste läsas tillsammans. | Separata API-routers; `main.py` behåller appfabrik och registrering. |
| `main.stream_message`: 270 rader inklusive nästlad generator. | Requesthash, fryst underlag, provider, källkontroll, lagring och SSE delar closure-state. | Flytta först sammanhållet till chattmodulen; skilj därefter förberedelse, svarsgenerering och HTTP/SSE. |
| [service.py](backend.md#ansvarsfördelning-d-131): 447 rader, 27 funktioner. | Uppladdning, versioner, problem, källvalidering, ranking och mått har samma hem. | Flytta varje ansvar med sina anropare; behåll en liten gemensam bas för entitetsåtkomst och revisionsuppdatering. |
| [search.py](../bim-main/backend/workspace/retrieval/search.py) och [structured_search.py](../bim-main/backend/workspace/retrieval/structured.py) använder `service._lexical_score`/`_model_center`. `service.retrieve` importerar sökningen lokalt. | Funktionerna är praktiskt delade trots privata namn; beroendet går åt båda håll. | Ge ranking och geometriska hjälpfunktioner tydliga ägare. Flytta fråge-/anteckningsregler från `chat_evidence` till retrieval så vanlig sökning inte behöver en chattmodul. Lokala importer är inte i sig ett fel. |
| [worker.py](../bim-main/backend/workspace/cli/worker.py): 372 rader med kö, hälsa, indexering, rapport- och ritningsanalys. [model_analysis_jobs.py](../bim-main/backend/workspace/analysis/model_jobs.py) importerar `worker.owns` lokalt. | Jobbhanterare behöver den runner som i sin tur anropar dem. | Egen kömodul för claim/lease/ägarskap; runner anropar separata jobbhanterare. |
| [intelligence.py](backend.md#ansvarsfördelning-d-131): 307 rader med rapportgranskning, ritningstolkning och modellpublicering. | Två olika analysflöden och beständig publicering blandas. | Dela rapport och ritningsmodell; håll publicering separat från leverantörsanrop. |

### Målbild

Inför paket när respektive ansvar flyttas. Trädet är målbild, inte ett krav att skapa alla mappar direkt. Pythonpaketen får tomma `__init__.py` utan sidoeffekter.

```text
workspace/
  main.py             # befintlig appfabrik/startväg
  worker.py           # befintlig worker-CLI; tunn ingång efter uppdelning
  processing.py       # befintlig subprocess-ingång
  db.py, blobstore.py  # gemensam databas och lagring
  schemas.py          # befintliga indatakontrakt, tills vidare samlade
  history.py          # gemensam revisionsjournal
  observability.py    # gemensam spårning
  entities.py         # extraherad entitetsåtkomst/revisionsuppdatering
  api/                # HTTP-routers och requestberoenden
  documents/          # uppladdning/versioner, PDF/OCR, sidkoppling, mått/annotationer
  models/             # IFC-parser, konvertering, produktindex, generationer/geometri
  issues/             # problem, bilagor och deras skrivflöden
  retrieval/          # fryst scope, ranking, strukturerad sökning, anteckningskällor
  chat/               # meddelandeflöde, verktyg, provider, källkontroll, återhämtning/bild
  analysis/           # rapport, ritningsmodell, geometriska jobb, förslag/placering
  jobs/               # kö, lease, hälsa, runner och indexeringsjobb
  maintenance.py, index_models.py, legacy_import.py, evaluate_chat.py
                      # befintliga CLI-ingångar behålls
```

`api/` kan börja med routers för system/auth, byggnader, underlag/modeller, problem/historik/bilagor, ritverktyg, sökning, chatt/bild, jobb/analys och dev-endpoints. Varje grupp får egen router med samma URL, verb, status och beroenden. Små närliggande routes kan dela fil.

Efter uppdelningen anropar API:t funktionernas arbetsflöden; affärsmoduler importerar inte `api` eller `main`. `chat` använder `retrieval` och köläggning. `jobs.runner` anropar jobbhanterarna; både runner och hanterare använder `jobs.queue`, som inte importerar dem. IFC-/PDF-motorerna kör fortsatt i subprocess där de gör det i dag. Delad käll-/platsvalidering ska ha en gemensam implementation för problem och analys, inte kopieras mellan mappar.

Behåll SQLAlchemy, datamodell och transaktionsmodell. Funktioner som i dag tar `session` fortsätter använda anroparens session; uppdelningen får inte införa en commit per hjälpfunktion. Flytta inte `db.py` eller inför generiska repository-/serviceklasser i första etappen: det löser inte de observerade samlingsfilerna.

### Rekommenderad ordning och kontroll

1. **Routes först.** Flytta endpointgrupper till `api/`, initialt med befintliga handlerkroppar. Behåll `create_app` och tydligt ägande av lifespan/auth och `app.state`. Lägg `get_database` i `api/dependencies.py` och återexportera samma funktionsobjekt från `main`, så befintliga testoverrides fortsätter träffa rätt utan att routers importerar appstarten. Kontrollera hela routeuppsättningen, OpenAPI, auth/dev-grindar, status och frontendmount före/efter. Ändra inte samtidigt chattgeneratorns internstruktur.
2. **Chatt separat.** Flytta den sammanhållna request-/generatorfunktionen till `chat`, dela sedan förberedelse, provider och eventserialisering. Bevara explicit fryst data när closure ersätts; SSE-adaptern äger och stänger generatorn. Kontrollera replay, avbrott under providerbuffring, sena token, lease, bildscope, källfallback och Langfuse även vid fel.
3. **Töm service stegvis.** Flytta version/uppladdning, problem/bilagor, ritverktyg och retrievalhjälpare med respektive anropare. Befintliga `history`- och generationsregler återanvänds. Sök upp alla anrop innan eventuell borttagning: `_model_results`, `_property_lines` och `retrieve` saknar hittade externa anrop i backendens Python-källor, men det är inte ensamt bevis för säker radering.
4. **Kö och analys.** Bryt ut köprotokollet före runner och jobbhanterare. Dela sedan `intelligence` i rapport-/ritningsansvar. Bevara claim-token, lås, heartbeat och atomisk publicering; V2 efter V3, cancel och tappat commitsvar får samma utfall som nu.
5. **Samla återstående domänfiler och teststöd.** Flytta stabila IFC-/PDF-filer när anroparna är tydliga. `tests/conftest.py` får gemensamma fixturer; rena byggare kan ligga i `tests/helpers.py`. Flera testmoduler importerar i dag `client`, `upload` och `stored_model` från `test_workspace.py`. Flytta dessa före en eventuell uppdelning av testfilerna. Testernas mappar behöver inte ändras samtidigt som produktionsmodulerna.

Varje etapp ska lämna appen körbar. Dåvarande plan var att behålla `python -m workspace.worker/processing/maintenance/index_models/legacy_import/evaluate_chat` och `workspace.main:app`; D-132 ersätter senare detta med mappar även för startmodulerna. Uppdatera interna importer och monkeypatchmål tillsammans; en återexport från gammal modul garanterar inte att en patch fortfarande träffar rätt anrop. Vid filflytt måste `.env`, datarot och frontendens `dist` fortfarande upplösas från samma bas; flera moduler använder i dag `Path(__file__).parents[...]`.

Godkänn först när HTTP/SSE-kontrakt, requesthashar, historiska källor, tomt scope, versions-/generationspekare och transaktionsgränser ger samma utfall. Kör berörda tester efter varje etapp och hela backendsviten enligt [utvecklingsguiden](development.md#testkommandon) före färdig leverans. Delad PostgreSQL-drift behöver egen `_test`-databas; SQLite ensam verifierar inte dess låsbeteende. Inga nya paket, databasmigreringar, sökfunktioner eller AI-planerare behövs för organisationsarbetet.

Granskningens verifiering: statisk kod-/import-/testläsning och AST-inventering; förslagets lokala länkar och diff kontrollerade. Inga apptester, AI-anrop, importjobb eller driftdataändringar kördes. Det är inte ett godkännande av framtida refaktorering. [Beslut](decisions.md#föreslagen-organisation-av-workspace-backend), [beroenden](dependencies.md#föreslagen-backendorganisation-d-129), [kravspårning](traceability.md#föreslagen-backendorganisation-d-129).
