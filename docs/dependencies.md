# Stack, beroenden och ändringspåverkan

## LlamaIndex för chatt, D-162

`requirements-workspace.txt` låser `llama-index-core==0.14.25`. `retrieval/context.py` använder bibliotekets `BaseRetriever`, `TextNode` och `NodeWithScore`, med lokal lexikal poäng och normaliserad poängfusion mellan text, objekt, graf och frågeexpansioner. Detta är inte RRF. Paketerad `cl100k_base` används för kontextbudget utan tokenizerhämtning vid körning. Ingen embeddingmodell, LlamaParse, separat grafdatabas eller ändrad PDF-import införs.

Kedjan är `ChatPanel.focusRef` → fryst scope och befintliga deterministiska verktyg → DB-commit → `retrieval/planner.py` → `chat/context.py` → LlamaIndex-retrievers/validerade strukturerade frågor → budgeterad evidens → slutmodell, citations och sparat svar. Planeraren använder befintlig OpenAI-SDK och `CHAT_MODEL`, högst ett extra anrop med högst tre expansioner och fyra strukturerade frågor. Explicit fråga/komplett verktygssvar går direkt; sökning utan AI och objektgranskning behåller tidigare kedjor.

Ändra scope, katalogvalidering, grafproveniens, tokenbudget, källnummer och replay tillsammans. Budgeten gäller evidenskontext, inte hela modellfönstret. `planning_usage` är separat från slutgenereringens kostnad. Historiska analysavsnitt nedan som säger att LlamaIndex eller AI-planering inte infördes avser respektive dåvarande beslut. [Kanoniskt kontrakt](../graphdatabase.md#llamaindex-för-chatt-d-162), [verifiering](verification.md#d-162--llamaindex-för-chatt).

## IFC-relationsgraf, D-161

IFC-original → `models.graph` → `models.index` → befintlig generationspublicering → `retrieval.scope`/`retrieval.graph` → search/chat → källor och sparad beviskedja. CLI `index_models` använder samma grafkapabilitetskontroll och publicerar nya generationer för äldre index. `core.schemas` validerar vägar; `chat.tools` bevarar obesvarade beräkningar till provider; ChatPanel undantar grafresultat från produktgranskning.

Befintliga IfcOpenShell, Python, Pydantic, SQLAlchemy och manifest används. Ingen ny databas, dependency eller grafdata i viewer-manifestet. PDF/parser, vektorindex och extern grafmotor är inga krav för denna leverans. [Kontrakt](data-and-api.md#ifc-relationsgraf-d-161).

**D-160:** [grafresearch](../graphdatabase.md#kombinerad-bim-graf-research-d-160) pekar på IFC-original → schemabunden mappning → byggnadsgraf/detaljer → frågekontext med källkedjor. Produktindexet tappar viss betydelse och räcker inte som enda råkälla. IFCtoLBD/BOT/Brick/REC är utvärderingsalternativ; inget nytt beroende valt eller installerat.

**D-159:** [aktuell utforskning](../graphdatabase.md#bim-grafen-först-d-159) gäller BIM-modell → objekt/relationer → graf → frågekontext. PDF/parser är inget villkor för diskussionen. Inga runtimeberoenden ändras.

## Objektfrågans sökområde, D-158

[D-158](../graphdatabase.md#objektfrågan-och-sökområdet-d-158) väljer produktbeteende för objektfrågor över byggnadens underlag. Framtida ändringar berör fokus/filurval → retrieval → källpresentation och möjlig kopplingslagring. Motor, schema, agentorganisation och lagring av kandidater är fortfarande öppna; inga runtimeberoenden ändras.

## Gemensam grafutforskning, D-157

[D-157](../graphdatabase.md#gemensam-utforskning-d-157) gör originalidéer och gemensamma implementationsval till fortsatt arbetsform. D-154/D-155:s tekniska beroenden är förslag att pröva; inga paket, tjänster eller runtimekontrakt ändras.

## Dokumentparsning och grafdatabas, D-155

D-155: se [samlad grafplan](../graphdatabase.md#beroenden-d-155).

## Byggnadsgraf, D-154

D-154: se [samlad grafplan](../graphdatabase.md#beroenden-d-154).

## Chatt utan screenshot, D-153

Capturekedjan visare → WorkspaceTabHost → App → ChatPanel → createVisualContext är borttagen ur klienten. Text/urval → streamMessage → serverns sökning/beräkning består. Historiska bildkällor använder fortsatt getVisualContext/visualContextImageUrl och serverns Entity/BlobStore; backendens bild-API och utvärderingsverktyg består. Inga nya beroenden eller migreringar. [Detaljer](visual-chat.md#chatt-utan-screenshot-d-153).

## RAG-fortsättning, D-152

chat/tools → retrieval/search.rank_frozen → rank_passages återanvänder frysta generationer, PDF-chunks, IFC-egenskaper/relationer och anteckningar. chat/workflow → befintlig AI-klient får också obesvarade frågor och eventuell bild. Inga nya paket, tabeller eller tjänster. Fler frågor når leverantören; svarstid och kostnad kan därför öka. Ingen generell graftraversering tillkommer. [Kontrakt](data-and-api.md#rag-i-chatten-d-152).

## Bildmetadata, D-151

`ModelViewport` fryser synlighet → `VisualContextInput` → `chat.visual_context.create` validerar högst 32 MiB metadata → Entity lagrar hela listan. `chat.workflow` använder `provider_metadata` för en separat promptkopia med antal dolda objekt; originalets filter muteras inte. Samma JSON-, databas- och bildberoenden. [Kontrakt](visual-chat.md#större-bildmetadata-d-151).

## Dalux-inspiration, D-147–D-149

`IssueEditor` → native IndexedDB/`IssueOutbox` → befintliga issue-/bilage-API:er. Web Locks samordnar flikar. Inga nya paket eller backendtabeller. `ModelViewport` → `Location.modelGenerations` → servervalidering/journal → `modelViewSources`/`WorkspaceTabHost` öppnar frysta generationer. Mätningen använder redan installerade Vite/Playwright/xeokit och lokala publika artefakter. [Full filkedja och gränser](dalux-improvements.md#ägare-och-beroenden).

## Objektisolering, D-150

Objektkort → `ModelViewport`:s lokala isolerings-/synlighetsstate → `reset(false)` med bevarad xeokit-kamera. Verktygsfältets **Visa hela modellen** använder fortsatt `reset()` med kamerainpassning; inga nya paket, backendanrop eller lagrade fält. [Beteende](frontend.md#objektisolering-d-150).

## Återkontroll, D-146

Ärende/förslag → ursprunglig Job.analysis → frysta recheckTargets → befintlig tidsbegränsad IFC-barnprocess → validerade issueRechecks → ärende-API/kontrollkort/chatt. Historiska Version/Generation och IFC-ID måste bevaras. Samma SQLAlchemy-, IfcOpenShell-, React- och jobbberoenden; inga nya paket eller tabeller. [Statusregler](model-analysis.md#återkontroll-mellan-modellrevisioner-d-146), [API](data-and-api.md#ärendets-återkontroller-d-146).

## Gemensamt objekturval, D-145

`ChatPanel` → `ObjectReviewPanel` → `api/reviews.py` → `retrieval/reviews.py` → `freeze_scope`/`structured.execute` → befintlig `Entity`. Samma snapshot ger paginerade rader och fullständigt medlemskap. `App` → `WorkspaceTabHost` väljer exakta modellgenerationer → `ModelViewport` markerar version/generation/objekt. Detaljklick → bevarat semantiskt index. Inga nya paket, externa tjänster eller schemamigreringar. Historiska generationer och befintligt backupinnehåll måste bevaras. [API](data-and-api.md#objektgranskningar-d-145), [prov](verification.md#d-145--gemensamt-objekturval).

## Langfuse U17, D-142

`api/jobs.py` eller `chat/workflow.py` → sparad `traceContext` i jobbpayload → `analysis/tracing.py` → workerförsök → rapportdelens egen `RequestTrace`/ritningens generation → Langfuse/OpenTelemetry. Frysta underlag och befintlig lease/publicering består. Samma trace-ID, olika observationer; ingen global trådkontext krävs. SDK 4.18.0 återanvänds. `core/observability verify` → Observations v2 med tidsfönster/paginering; `score --observation-id` → granskat betyg för exakt försök. [Kontrakt](langfuse.md), [verifiering](verification.md#d-142--langfuse-u17).

## Gemensam utvärderingsbaslinje, D-140

Låst `study.json` + frågor → `workspace.cli.evaluate_baseline` → ny isolerad SQLite/app → ordinarie upload/worker/parser/index → search eller chat/SSE → sparade svar/trace → separat originalfacit + granskningsfil → sammanställning/A–B. Bara original-IFC/PDF importeras; frysta PNG-bilder går genom visual-context. Facit och bedömningar har ingen väg till retrieval. Befintliga FastAPI TestClient/httpx, IfcOpenShell, PyMuPDF och standardbibliotek används; inget nytt paket, schema eller produkt-API. [Kontrakt och gränser](cross-document-test-plan.md#u06--körbar-gemensam-baslinje-d-140), [kommandon](development.md#gemensam-utvärderingsbaslinje-d-140).

## Chattrouting, D-139

`infer_query` → `plan_tools` → fryst scope/`execute` per antalfråga + `rank_frozen` för kvarvarande text → `workflow` → källskydd eller AI → SSE/sparat svar. Okända antal hålls nu isär från övriga delfrågor. Samma `calculation_answer` bevarar partiella resultat; samma bildmetadata, källnummer, request-ID och generationer används. Inga nya paket, tabeller, API-fält eller externa planeringsanrop. [Beteende](backend.md#chattrouting-d-139), [beslut](decisions.md#bevarade-delfrågor-och-enkla-verktygssvar).

## CPU-skanning, D-138

`meshStream` använder nu begränsad inbyggd regex-sökning mellan JSON:s strukturella tecken → samma `JSON.parse`/objekt → samma `meshGeometry`/SDK → samma atomiska publicering. `LoadWork` kontrolleras även mellan sökblock. Ingen worker, ny dependency, artefakt, datamigrering eller API-ändring. [CPU-experimentet](../bim-data/experiments/viewer-cpu/benchmark.mjs) använder separat Vite/Chrome och förladdad Blob; ingen DB eller import. [Beslut](decisions.md#cpu-skanning-vid-modellladdning), [verifiering](verification.md#d-138--cpu-skanning).

## AI alltid aktiv, D-137

Chattens workflow → OpenAI chat completions; worker → report/drawing → analysis.provider → befintliga OpenAI SDK. `cloud_enabled` och konfigurationsgrenen för `WORKSPACE_AI_MODE` är borttagna. Capabilities har inget `aiMode`; App skickar inget lägesprop till ChatPanel och ReviewDialog beskriver alltid AI-granskning. Gamla svar och kvitton läses med sparad metod. Inga nya paket, endpoints eller tabeller. [Beslut](decisions.md#ai-alltid-aktiv), [konfiguration](development.md#ai-alltid-aktiv-d-137).

## Första laddningen, D-136

[U01:s förundersökning](TODO_GRANSKNING.md#u01--första-3d-laddningen-och-respons): `models.conversion` → fryst generationsmanifest/artefakt → `api.documents`/`models.generations` → `meshStream` → `meshGeometry`/`ModelLoading` → `ModelViewport` → aktivt urval/bildkontext. Manifestoptimering berör lagring och äldre generationer; komprimering berör HTTP/artefakttransport; SDK-batcher berör renderlager och minne. Worker flyttar inte automatiskt SDK-/GPU-arbete. Stegvis publicering kräver ändrat urvalskontrakt. Inga nya beroenden eller runtimeändringar i denna förundersökning. [D-136](decisions.md#avgränsad-förundersökning-för-u01).

## Samlad granskningslista, D-135

[U01–U20](TODO_GRANSKNING.md) följer befintliga kedjor: viewer → laddning/cache → konverterad geometri; chatt → fryst scope → retrieval/verktyg → svar; worker → extraktion/analys → publicering; API/worker → gemensam databas/bloblagring. Undersökning av parser eller index måste därför omfatta källidentitet och koordinater, och ändrad 3D-publicering måste omfatta aktivt urval/bildkontext. U03/U06 ger koordinatkrav och facit före senare teknikval; AI-kontraktet är genomfört i D-137. Ingen ny dependency, grafmotor, parser, driftkonfiguration eller produktfunktion införs genom listan. [Beslut](decisions.md#samlad-granskningslista), [spårning](traceability.md#samlad-granskningslista-d-135).

## Workerval, D-133

`app.main` läser och validerar `WORKSPACE_RUN_WORKER` vid lifespan-start före `core.db.Database`. Därefter styr booleska `run_worker` om `jobs.runner.run_loop` startas i en tråd. Ingen ny modul eller extern dependency. Lokal startprofil exporterar fortsatt `1`; Compose behåller `0` i API och separat `cli.worker`. [Konfiguration](development.md#workerval-d-133), [beslut](decisions.md#tydligt-workerval), [verifiering](verification.md#d-133--tydligt-workerval).

## Rotmodulernas beroenden, D-132

`app.main` → `api.router` och `jobs.runner`; API och funktionspaket → delad `core.db/blobstore/entities/references/history/schemas/observability`. `core` importerar inte appstart eller API-routers. CLI → respektive arbetsflöde; `cli.worker` → `jobs.runner`, `cli.processing` kör samma tidsbegränsade PDF-/IFC-/analysprocess som tidigare. En ORM-modul, inga rotalias eller dubbla klassidentiteter.

Docker/start_workspace startar `workspace.app.main:app`; Compose använder `workspace.cli.worker`; subprocessargument följer `workspace.cli.processing`. `.env`, standarddata och frontend/dist behåller basen genom justerade `__file__.parents`-nivåer. D-131:s startvägar nedan är historiska och ersatta av D-132. [Kodkarta](backend.md#mappar-för-rotmoduler-d-132), [beslut](decisions.md#mappar-även-för-backendens-rotmoduler), [verifiering](verification.md#d-132--mappar-för-rotmoduler).

## Backendens ansvar, D-131

Funktionskedja efter D-131, med D-132:s nya kodhem: `app.main` → API-grupper → dokument-/problem-/retrieval-/chatt-/analysfunktioner. Chattens HTTP-adapter → `chat.workflow` → `retrieval.scope/search/structured`, `chat.tools/evidence/recovery/visual_context` och delad entitetslagring. Fråge-/anteckningskällor och deterministiska beräkningssvar ägs av retrieval; vanlig sökning behöver ingen chattformatterare.

`cli.worker` är CLI → `jobs.runner` → `jobs.indexing` eller `analysis.jobs/model_jobs`. Samtliga använder `jobs.queue` för claim/lease/ägarskap och samma LostLease-klass. Kön importerar inte runner eller hanterare. Analysens provider och schema delas av rapport-/ritningsmoduler; publicering är separat. `entities` och `references` ersätter service-samlingsfilen utan egen commit per hjälpfunktion. Gemensamt db/blob/history/schema/observability-beteende består; kodhem och manuella CLI-vägar följer D-132 ovan. [Ägarkarta och importgränser](backend.md#ansvarsfördelning-d-131), [körbevis](verification.md#d-131--hela-backendens-organisation).

Samtliga kända interna Pythonimporter och monkeypatchmål har uppdaterats; externa användare av gamla interna modulvägar behöver följa nya ägare. Testernas `client` upptäcks via conftest och syntetiska byggare importeras från helpers. Inga nya paket, API:er, miljövariabler eller lagringsrelationer införs.

## API-flytt, D-130

Dåvarande kedja vid API-etappen, före D-131: `workspace.main` → `api/router` → nio API-grupper → befintlig service/sökning/chattstöd/worker. Grupperna läser databasen via `api/dependencies.get_database`; `main.get_database` är återexport av samma funktionsobjekt, så äldre overrides fungerar. Routers importerar inte appfabriken. Delade endpointfunktioner använder requestens appstate; appinstanser behåller egna databaser/cache/overrides. Handlerkroppar, lokala importer, routeordning och OpenAPI är oförändrade. `main` äger fortsatt lifespan, auth/status, frontendmount och filbaser. Inga nya beroenden eller startkommandon. [Filkarta](backend.md#api-mappar-d-130), [verifiering](verification.md#d-130--försiktig-api-flytt).

## Föreslagen backendorganisation, D-129

Historiskt läge före D-131: före D-130 anropade `main` service/sökning/chatt/worker. Efter API-etappen låg handleranropen i `api/`, men följande kopplingar fanns kvar: sökning och strukturerad sökning → privata servicehjälpare; `service.retrieve` → sökning via lokal import; worker → modellanalysjobb → `worker.owns` via lokal import. Även vanliga sök-API:t använder fråge-/anteckningsregler från `chat_evidence`. Detta beskriver kopplingar, inte reproducerade importfel.

Ursprungligt förslag, därefter genomfört i D-130/D-131: API-routers → funktionernas arbetsflöden; chatt → retrieval/köläggning; runner → jobbhanterare; runner och hanterare → gemensamt köprotokoll. Kömodulen ska inte importera runner/hanterare. Gemensam databas, bloblagring, historik och observability återanvänds; affärsmoduler ska inte importera API/appstart. CLI-/subprocessvägar, filbaser och testernas monkeypatchmål måste följa filflytt. Inga paket eller runtimevägar ändras genom förslaget. [Målbild, nuvarande kod och verifieringskrav](backend.md#föreslagen-organisation-d-129), [beslut](decisions.md#föreslagen-organisation-av-workspace-backend).

## Valt modellobjekt i chatt, D-128

Befintlig kedja: modellklick eller `ModelObjectBrowser` → `ModelViewport`/App `selectObject` → `ChatPanel.selectedObject` → `objectRefForQuestion` → API:s frysta sökscope på modellversion, `indexGenerationId` och objekt-ID. Referensen används när modellversionen ingår i chattens urval; användaren kan ta bort den. Frågeregler kan släppa objektbegränsningen för kompletta antal-/summefrågor. Detta skickar inte hela modellen eller geometrin till chatten. Skärmbild är en separat, uttrycklig visuell kontext. Inga nya beroenden tillkommer. [Kodväg och kontrakt](chat-function-inventory.md#valt-modellobjekt-i-chatten-d-128), [beslut](decisions.md#valt-modellobjekt-som-chattkontext-i-3d-granskningsanteckningen).

## Möjlig modellvåning som chattfilter, D-127

Nuvarande kedjor är separata: `ModelViewport/storeys` håller modellvyns explicita våningsval; `ChatPanel` → API → fryst sökscope → `chat_tools`/`structured_search` hanterar chattens modellfrågor. Chatten kan räkna våningar per fryst modellgeneration och söka med ett `levelId`, men läser inte automatiskt modellvyns valda `levels:`-lista. En framtida koppling behöver skicka vald modellversion + `indexGenerationId` + IFC-vånings-ID som uttryckligt scope. Detta är en möjlig kedja, inte ett runtimeberoende. [Förslag och gränser](chat-function-inventory.md#möjlig-chattkoppling-till-modellvåning-d-127), [beslut](decisions.md#generationsbundet-våningsurval-som-möjlig-chattkontext).

## Mittflikens vyvärd, D-125

`App` → `LazyViewport` → `WorkspaceTabHost` väljer komponent efter `WorkspaceTab.kind`: modell → `ModelViewport`, dokument → `PdfViewport`, jämförelse → `CompareViewport`. PDF-sidmetadata och sparfunktioner används endast i dokument-/jämförelsegrenarna. Chatt, toppfält och byggnadsöversikt ägs separat av `App`; namnändringen tillför inget runtimeberoende eller produktkrav. [Kod och ansvar](frontend.md#mittflikens-vyvärd-d-125), [beslut](decisions.md#mittflikens-vyvärd).

## Projektinnehållspanelens namn, D-124

App → `LibraryPanel` visar samma byggnadsunderlag, problem och jobb. UI-namnet **Project content** ändrar inga komponentimporter, dataflöden, lagringsnycklar eller paketberoenden. [Frontendbeskrivning](frontend.md#projektinnehållspanelens-namn-d-124), [beslut](decisions.md#projektinnehållspanelens-namn).

## Chattkarta, D-123

`ChatPanel` → workspace-API och fryst urval → `workspace.api.chat.stream_message` → `workspace.chat.workflow.stream_message` → sökning/strukturerade IFC-verktyg → direkt evidenssvar eller eventuellt provideranrop. Rapportanalys, modellanalys och ritning-till-modell startas som separata arbetsflöden. `PlanPageEditor` kopplar PDF-sidan till en våning; `CompareViewport` visar två PDF-revisioner och sparar deras inpassning. `LazyViewport` laddar komponentkod; `ModelLoading` laddar modellgeometri. [Aktuell funktionskarta](chat-function-inventory.md) och [förbättringspunkter](../FUNKTIONER_ATT_TANKA_PA.md). Inga runtimeberoenden eller anropsvägar ändras av dokumentationen.

## Prioriterad modelladdning, D-122

App/WorkspaceTabHost → ModelViewport → ModelLoading → LoadWork/meshStream/meshGeometry → xeokit 2.6.114. LoadWork använder browserns postTask/AbortController, med timerfallback; inga nya paket eller backendberoenden. `preFinalize` delar SDK-slutarbetet över vertexbatcher; `_setAABBDirty` behövs efter collidable-byte eftersom denna SDK-version inte invaliderar scenbounds i settern. Kontrollera båda vid SDK-uppgradering. Bildkontext, modellplan och gång läser aktivt urval, inte cache. [Gränser och livscykel](model-switching.md#aktuellt-beteende-d-122), [verifiering](verification.md#d-122--små-laddningspass-och-prioritet-vid-påslag), samt [kort granskning i reporoten](../GRANSKA_3D_LADDNING.md).

## Workspace-mappar, D-120

`workspace/App.tsx` → `components/*` och `utils/*`; komponenter → samma `api.ts`/`types.ts` och befintliga `viewports/*`; komponenter/visare → `styles/*`. `ModelProposal` laddar fortsatt ModelViewport dynamiskt. Tester samlas i `workspace/tests`, med lokala workersökvägen anpassad för PDF-testet. Vitest-/TypeScript-konfiguration och paketberoenden är oförändrade. Global `src/styles.css` laddas fortfarande i `index.html`. [Struktur och ansvar](frontend.md#mappstruktur-d-120), [körkontroller](verification.md#d-120--workspace-mappar).

## Föreslagen frågeplan och BIM-graf, D-118

[Förundersökningen och P0–P4](../graphdatabase.md) skiljer nuvarande regexrouting/IFC-beräkningar från föreslagen schema-validerad frågeplan och relationssökning. Planerad kedja: frysta filer/bild → frågeplan → servervaliderat urval → beräkningsverktyg, IFC-graf eller dokument/bild → källbundet svar. Frontendens objektkontext och backendens explicita objectRef behöver ett gemensamt kontrakt innan parallell implementation.

Grafen föreslås återanvända IFC-indexets belagda relationer och revisionsbundna ärendekällor. LlamaParse användes i den äldre appen; en framtida workspace-adapter påverkar parser, generationer, sidkoordinater och källöppning tillsammans. Langfuse mäter stegen. Inga paket, grafdatabaser, scheman eller runtimeberoenden införs genom förundersökningen. [Beslut](decisions.md#förundersökning-av-bim-frågor-och-graphrag), [kontroller](verification.md#d-118--bim-frågor-och-graphrag).

## Langfuse, D-115

Chatt/geometry-worker → observability.py → valfri langfuse==4.18.0 med OpenTelemetry → valt Langfuse-projekt. requirements-workspace-observability.txt inkluderar basruntime och låst SDK. SDK är installerat lokalt och ingår i Dockerbilden; basinstallation fungerar utan det när export är avstängd. Compose delar inställningarna mellan API/worker. Separat SDK-provider exporterar endast Langfuses observationer. Aktiv .env och .env.example har skilda roller; pytest isolerar export via tests/conftest.py även med aktiverad lokal .env. [Env-kontrakt D-116](development.md#env-filer-d-116). [Drift och datagräns](langfuse.md), [verifiering](verification.md#d-115--langfuse).

D-114 tillför frysta modell-/PDF-bilder i chatten; se [aktuellt bildkontrakt](visual-chat.md). Äldre beskrivningar av text-only-chatten nedan gäller flödet utan bifogad bild.

## Sammanhörande testunderlag, D-112

[Källkartläggningen](correlated-test-sources.md) och [testplanen](cross-document-test-plan.md) tillför en separat utvärderingskedja: utgivarens filer och villkor → låsta original/hashar → granskad byggnads-/revisionsrelation → ordinarie import/indexering → fryst sökurval → separat bedömning mot facit. Facit och frågesvar ska hållas utanför sökindexet. Befintliga sidkopplingar registrerar PDF-version/sida/våning; de binder inte automatiskt ett IFC-objekt eller geometriska koordinater.

[Mercell](mercell-value.md) är en möjlig framtida väg till nordiska projektunderlag. Ingen integration eller runtime-dependency tillkommer. Bilageåtkomst, fullständighet, export/API och återanvändning måste avgöras för respektive tjänst och upphandling innan ett sådant dataflöde kan byggas. [D-112](decisions.md#sammanhörande-testunderlag-och-mercell) ändrar inga paket eller appkontrakt.

## Standardpaketering, D-113

Compose → API/separat worker → gemensam `workspace-data:/data` använder lokal BlobStore utan AWS-/S3-variabler i standardkonfigurationen. `.env.example` följer samma avgränsning efter D-117:s konsolidering. Backendens valfria S3-implementation och `boto3` behålls; de aktiveras bara vid uttrycklig bucketkonfiguration. Inga paket eller API-/datakontrakt ändras. [Drift och återaktivering](development.md#rensad-standardkonfiguration-d-113), [beslut](decisions.md#rensad-standardkonfiguration).

## Föreslagen visuell chatt, D-111

Planerad kedja: ModelViewport/PdfViewport → App/WorkspaceTabHost → fryst bildartefakt i BlobStore → ChatPanel/API:s typade bildkälla → sökning, multimodalt svar eller befintligt modellanalysjobb → historisk källöppning. Requestens bildhash, revision/generation, kamera/filter och sidkoordinater måste följa idempotens, retry och backup tillsammans. Bildkontext skapar inget geometriskt problemankare och utvidgar inte manuellt sökurval.

Langfuse var D-111:s föreslagna serverintegration; själva planen lade inte till paket eller tjänstberoenden. D-114/D-115 implementerar nu den avgränsade kopplingen enligt avsnittet ovan. LangGraph behövs inte. [Ursprunglig byggordning och källor](visual-chat-plan.md), [beslut](decisions.md#föreslagen-visuell-chatt-och-utvecklarspårning).

## Startplatspanel, D-107

ModelViewport:s befintliga `walkMode/walkCandidate/confirmedFloor/walkMessage` → kompakt panel i viewports.css → samma startWalking/cancelPlacement. Planträffar går genom samma presentation. Befintliga lucide-react-ikoner och systemfonter används; ingen ny dependency eller backendändring. Ytvalidering, golvbekräftelse, kameraåterställning och skilda problemankare ska bevaras tillsammans. [Beteende](frontend.md#gångläge-d-080), [verifiering](verification.md#d-107--startplatspanel).

## Stora modeller, D-102

service/main:s versionslistor → SQLAlchemy deferred manifestkolumn → oförändrade metadatafält. `model_generation(viewer=True)` → `manifest?view=viewer` → ModelViewport → meshStream/meshGeometry → xeokit VBO-batch och Float64-geometri för picking/ground. Normaler behövs av renderaren men inte appens kvarhållna objektkarta. XKT behåller manifestobjekt och SDK-geometri. Inga nya paket eller lagringsformat; [kontrakt, avbrott och mätgränser](large-models.md) måste bevaras tillsammans.

SQLite använder JSON-projektion; PostgreSQL native JSON-aggregation undviker stora JSONB-containrar. API-ägd `ViewerManifestCache` återanvänder små frysta manifest efter generations-/statuskontroll och delas av manifest-/artefaktvägen. Den förutsätter det befintliga kontraktet att publicerade generationssnapshotar är oföränderliga; ny konvertering/semantik får nytt generations-ID. Ingen databaskopiering eller ny beständig lagring.

## Återställning och chattomstart, D-105

Restore → samma SQLite-sökväg som Database/vanlig appstart. API-livscykel och meddelanderoutes → `chat_recovery` → befintliga Entity-transaktioner. `retryInput` och fryst scope → `chatRetry`/ChatPanel → historikläsning, cancel och ny stream med nytt request-ID. Alla led behövs för nytt försök efter krasch utan förlorat delsvar eller tyst filrevisionsbyte. Inga nya paket, tabeller eller endpoints. [Kontrakt](data-and-api.md#avbruten-chatt-och-återförsök-d-105), [drift](development.md#återställning-och-chattomstart-d-105).

## Strukturerad modellsökning och beräkningar, D-083

Hashkontrollerat IFC-original → befintlig IfcOpenShell → `model_index.build_ifc_index` → oföränderligt `Generation.config.manifest.semanticIndex` → fryst `search`-urval → `structured_search` → typad källista och sparat beräkningsresultat. Samma index ger vanlig objektsökning tillgång till typade egenskaper, enheter och relationsmål. Beräkningen görs före källistans limit och blir ett lokalt svar via `chat_evidence`; AI får inte räkna en begränsad träfflista som om den vore hela urvalet.

Indexet omfattar alla IFC-produkter, medan viewer och mesh fortsatt använder renderbara objekt. Produkter utan geometri kan sökas men ger ingen verifierad punkt. Pset/Qto-arv, deklarerade enheter, identiteter och stödda relationer binds till exakt generation; ändras detta måste filter, summeringar, täckningsfält och citationer provas tillsammans. Okända enheter får inga SI-värden, och tvetydiga egenskaper får ingen tyst vald summa. [Beteende och begränsningar](backend.md#sökning-och-chatt).

`index_models` återanvänder BlobStore och schema 2. Standard är läsande inventering; `--apply` skapar semantiska generationer för befintliga IFC-versioner utan ny triangulering. Original och mesh kontrolleras mot SHA-256, sedan publiceras endast mot oförändrad versions-/jobbpekare. Gamla generationer behåller `manifest-only`-täckning och sparade källor fortsätter öppna dem. Nya importer skapar indexet automatiskt. Inga nya paket, databastabeller eller externa index-/AI-tjänster; API:s befintliga sök-/chattrequest utökas med `structuredQuery`. [Drift](development.md), [kontrakt](data-and-api.md), [verifiering](verification.md).

## Byggnadsöversikt genomförd, D-079

D-110 ändrar endast BuildingOverview-markup/CSS och återanvänder ChevronDown från lucide-react. Native select behåller tangentbordsval och befintligt `levelId` → buildingContent-filter; inga nya beroenden eller kontrakt. [Beteende](frontend.md#byggnadsöversikt-d-079).

Befintligt Workspace → buildingContent → BuildingOverview/LibraryPanel → App:s exakta öppning → befintlig visare. App:s surface och aktiva flik styr active via WorkspaceTabHost; dold arbetsyta behåller komponenterna men stoppar modellnavigation. Ingen ny dependency, API-route eller schema. [Verifiering](verification.md#d-079--byggnadsöversikt).

## Chatt i byggnadsöversikten, D-082

App:s gemensamma `workspace-shell` → samma ChatPanel/breddreglage medan `surface` väljer BuildingOverview eller monterad `workspace-workarea`. Översiktens registerfilter kopplas inte till chattscope; befintliga flikrevisioner och valt objekt fortsätter styra urvalet. Källklick → `openSource`/`openDocument` och aktuellt ärende → `chooseIssue` gör arbetsytan synlig när visaren behövs. `active` stoppar fortfarande dold modellinput. Ingen ny dependency, API-route, modellscen eller chattinstans. [Beteende](frontend.md#chatt-i-byggnadsöversikten-d-082), [verifiering](verification.md#d-082--chatt-i-byggnadsöversikten).

## Föreslagen byggnadsöversikt, D-078

[Planen](building-overview-plan.md#teknik-och-bevarat-arbete) återanvänder befintligt Workspace → grupperade metadata/statusrader → App:s exakta PDF-/modellöppning → befintlig viewport. Samma härledning återanvänds i LibraryPanel. Inga nya paket, backendroutes eller schema behövs för första leveransen. Manuella klienttyper kompletteras bara med behövliga redan returnerade versionsfält. Senare sidbunden planritningsklassning och eventuell beständig versions→jobbkoppling kräver eget kontraktsarbete.

App:s översikt/arbetsyta → utökad `active` via LazyViewport/WorkspaceTabHost → stoppad input i dold ModelViewport är ett leveransförkrav, delat med [D-077](walk-mode-plan.md#en-ägare-för-input-och-kamera). Aktuell arbetskod för aktiv flik är grund, inte verifiering av översiktsövergången. Översikten hämtar inte extra PDF-original/manifest/geometri och skapar ingen andra WebGL-scen. Befintliga utkast, generationsidentiteter, dirty-grind och atomiskt modellbyte måste bevaras tillsammans. [T19](building-overview-plan.md#föreslagen-verifiering-t19) är inte kört.

## Föreslagna BIM-RAG-beroenden

D-038 är en preliminär rekommendation: workspace-indexering → embeddings och konfiguration per generation → hybrid retrieval → typade dokument-/modellcitationer → SSE, sparad historik och klientens källöppning. IFC-semantik och relationer ska kunna indexeras separat från viewertriangulering. Dessa kontrakt måste ändras tillsammans; se [P02–P06 och arbetsordning](bim-rag-analysis.md#föreslagen-datakedja). Separat grafdatabas, LlamaIndex, pgvector och lokal GPU-stack är inte införda genom analysen. Inga beroendefiler ändras.

D-066–D-068 implementerar B0/B1 från D-061–D-063:s [byggplan](bim-rag-analysis.md#byggpaket-och-agentansvar): `EntityRevision`/`history.py` → gemensam `search.py`/källunion → SSE/problem → klientens sparade revisionsvy. `Generation.config.manifest`/`model_generations.py` → generationsbundna modellkällor/platser → manifest-/artefakt-API → staged modellscen. `maintenance` samlar båda kedjornas historiska blobbar och kan återställa schema-1-backup till uppgraderat nytt mål. Separat objektcallback bär metadataurval utan uppfunnen problemplats. Inga nya paket; befintlig SQLAlchemy/JSON och BlobStore används. D-083 inför avgränsad IFC-semantik; hela IFC-schemat, explicita revisionsjämförelser och hybrid är fortsatt senare arbete.

Aktuell runtime är `workspace`-applikationen. Äldre `backend/main.py` och `requirements.txt` behövs inte för migration eller återställning: `workspace.cli.legacy_import` läser gammal databas/original direkt. [Repoinventering D-119](repo-audit.md) skiljer kod, data och historik.

## Aktuell kedja

```mermaid
flowchart LR
  UI[React + TypeScript + Vite] -->|/api/v1, samma origin| API[FastAPI workspace.app.main]
  UI --> PDF[PDF.js + lokal worker]
  UI --> VIEW[Xeokit SDK]
  API --> DB[(PostgreSQL / SQLAlchemy)]
  API --> BLOB[BlobStore: lokal disk / S3]
  DB --> JOB[Beständiga jobb med lease och heartbeat]
  JOB --> WORKER[Python worker]
  WORKER --> IFC[IfcOpenShell: IFC till mesh-json]
  WORKER --> PARSE[PyMuPDF: fysisk sida till text/geometri]
  API --> SEARCH[Lexikal revisionsbunden retrieval]
  API --> AI[OpenAI för chatt och analys]
  WORKER --> REVIEW[Rapportförslag / schematiskt modellprov]
```

Den implementerade kön ligger i egna SQLAlchemy-tabeller med claim-token, lease, heartbeat och retry. Procrastinate var ett preliminärt val i planen och används inte. API och worker delar databas och BlobStore. SQLite stöds för isolerade tester; delad pilot kör PostgreSQL. Se [utvecklingsguiden](development.md) för kommandon och faktisk verifiering.

D-104 använder befintlig SQLAlchemy och standardbibliotek för avbrytbar retry och processlokal hälsa: API-lifespan → workerloop/heartbeat → WorkerHealth → `/status`, plus en separat databasfråga i status. Ingen migration eller ny dependency. Hälsa för separat worker delas inte mellan processer; [kontrakt och begränsning](data-and-api.md#workerhälsa-d-104).

## Frontend: direkt deklarerat och låst

[package.json](../bim-main/frontend/package.json) och [package-lock.json](../bim-main/frontend/package-lock.json) är källorna. Lockfilformat 3; Docker använder `npm ci`.

| Paket | Deklaration | Låst version | Ansvar |
| --- | --- | --- | --- |
| `react` | `^19.2.0` | `19.3.1` | Komponenter och hooks. |
| `react-dom` | `^19.2.0` | `19.3.1` | Browserroot. |
| `react-markdown` | `^9.0.1` | `9.1.0` | Svarstext och versionsbundna källknappar. |
| `react-pdf` | `^9.1.1` | `9.2.1` | PDF-rendering; transitivt `pdfjs-dist 4.8.69`. |
| `@xeokit/xeokit-sdk` | `^2.6.114` | `2.6.114` | Modellrendering, kamera, picking, snitt och XKT-loader. |
| `lucide-react` | `^1.61.0` | `1.61.0` | UI-ikoner. |
| `typescript` (dev) | `^7.0.2` | `7.0.2` | Separat typkontroll. |
| `vite` (dev) | `^7.0.0` | `7.3.7` | Dev-/previewproxy, bundling och lokala PDF-workerbyte. |
| `vitest` (dev) | `^4.1.12` | `4.1.12` | Fokuserade enhetstester. |
| `@playwright/test` (dev) | `^1.64.1` | `1.64.1` | Webbläsartester. Installerad browser krävs separat. |
| `@types/react` (dev) | `^19.2.2` | `19.3.0` | Typer. |
| `@types/react-dom` (dev) | `^19.2.2` | `19.3.0` | Typer. |

Vite kräver Node `^20.19.0 || >=22.12.0`; Docker använder Node 22. `npm run typecheck` kör `tsc --noEmit`, `npm run build` kör Vite och `npm test` kör Vitest. Dessa kontroller är separata. `npm run test:e2e` kräver en tillgänglig Playwrightmiljö och relevanta testfiler.

PDF-workern paketeras från samma installerade `pdfjs-dist` i [pdf.ts](../bim-main/frontend/src/workspace/viewports/pdf.ts). Den nya visaren hämtar ingen worker från unpkg. Modellvisare och PDF-host laddas dynamiskt. Ett lokalt bygge gav ungefär 417 kB app-JS, 374 kB PDF/host och 923 kB modell-JS före gzip; stor modellchunk ger varning men är separerad från appskalet. Måtten beror på den slutliga byggversionen.

Xeokit-SDK:s licensvillkor och distribution måste bedömas för den valda installationen; en fungerande teknisk integration är inte ett licensbesked. Nuvarande import använder IfcOpenShell och `mesh-json`, inte xeoIFC eller xeokit-convert. XKT-loader finns, men API accepterar för närvarande IFC-uppladdning.

## Gångberoenden, D-080

[Walk mode-planen](walk-mode-plan.md) genomförs med App:s aktivstatus → WorkspaceTabHost/ModelViewport → `useWalkNavigation` → kamera. Exakt triangelträff/normal + golvbekräftelse och modellversion/generation/våningsidentitet styr startytan. Samma scen → `planImage` höjdfiltrerade topdown → cache med en bild + world↔karttransform → `WalkMap`/SVG-pil. Planbild och kamera-/snitt-/synlighets-/canvasåterställning verifieras tillsammans med frysta problemplatser. Inga nya paket, routes, scheman eller extra WebGL-visare. Xeokits StoreyViewsPlugin är referens; dess MetaModel-hierarki behövs inte av manifestadaptern. Egen projektion och explicit snapshot undviker lokala SDK-mementots ofullständiga projektionsåterställning. PDF→modell-inpassning och fysisk gångbarhet är senare separata beroenden. Chattens faktiskt laddade revisionsurval ändras inte av gång/karta. [Aktuellt beteende](frontend.md#gångläge-d-080), [prov](verification.md#d-080--gångläge).

## Backend: separat pinnad runtime

[requirements-workspace.txt](../bim-main/backend/requirements-workspace.txt) pinnar direktberoenden. Det är inte en komplett hashbaserad transitiv lockfil. [Dockerfile](../bim-main/Dockerfile) använder Python 3.12 och systembiblioteken `libgomp1`/`libgl1` för modellkedjan.

| Paket | Pinnad version | Ansvar |
| --- | --- | --- |
| `fastapi` | `0.159.1` | API och middleware. |
| `uvicorn` | `0.54.0` | ASGI-server. |
| `SQLAlchemy` | `2.1.6` | Domän-/jobbtabeller, transaktioner, revisioner och scope. |
| `psycopg[binary]` | `3.3.6` | PostgreSQL-adapter. Lokal compose använder PostgreSQL 16. |
| `pydantic` | `2.14.1` | Strikta requestschemas och finita koordinater. |
| `python-multipart` | `0.0.32` | Original och bilagor. |
| `python-dotenv` | `1.2.4` | Konfiguration. |
| `pymupdf` | `2.0` | Fysisk sidextraktion, text, sidtransform och schematisk ritningsgeometri. |
| `openai` | `3.36.1` | Valfria AI-svar och rapport-/ritningsanalys. |
| `ifcopenshell` | `0.9.0.post1` | IFC-geometri samt separat produkt-/egenskaps-/enhets-/relationsindex. |
| `boto3` | `1.43.117` | S3-kompatibel BlobStore. |
| `httpx` / `pytest` | `0.28.1` / `9.1.1` | API-/beteendetester. |

Backendens PyMuPDF-schema är oroterade fysiska PDF-punkter med origo uppe till vänster. PDF.js sidtransform och serverns `pdfToPage` måste ändras tillsammans. Modellmanifest anger enhet, axlar, koordinater och objekt-ID:n; viewer och konverterare hör ihop.

D-052:s anteckningsöversikt använder befintliga relationer: `Issue.location.modelVersionId/objectId` → laddad modellrevision/`ModelObject` → manifestets våning; revision → ägande modells disciplin. Xeokits projicerade pinpositioner och bubbellistans skärmpositioner ger SVG-ledlinjer. Problemurvalet går via `WorkspaceTabHost` till samma informationskort som tidigare. Ändras dessa identiteter, metadata eller viewportmått måste urval och linjer verifieras tillsammans. Ingen ny lagring, API-route eller paketberoende; se [frontend](frontend.md#modell-problem-och-granskning) och [D-052](decisions.md#anteckningsöversikt-i-modellen).

D-054 kopplar dessutom ledlinjernas synlighet till modellens lagerordning: React-portalen placerar SVG bakom transparent WebGL-canvas men under pins, kort och kontroller. Ändrad canvasbakgrund, alpha eller stacking context kräver gemensam visuell kontroll. Problemkortets gemensamma **Underlag** visar både `sources` med dokument/version/sida och `attachments` med fil- eller versionslänk. De behåller sina egna spar-/öppningsvägar; samlad rubrik innebär ingen schemamigrering. Inga nya paket.

D-055 kopplar bubbellistans CSS-position till den öppna objektlistan och skickar dess `objectsOpen` från `ModelViewport` till `ModelNotes`. När panelen öppnas eller stängs räknas SVG-ändpunkterna om; enbart `ResizeObserver` fångar inte en positionsändring utan ändrad storlek. Verifiera därför panelplacering, klick och ledlinjer tillsammans på desktop och smal vy, även med stillastående kamera. Ankare, urval, lagerordning och paketberoenden är oförändrade.

## Sökning och AI

D-081 kopplar frysta `scope.files` och täckningsfält i search → sparat assistentmeddelande → citations/done/GET/retry → ChatPanels underlagsbeskrivning. UI:t använder sparad metadata, inte senare flikar eller registertitlar. Leverantörens slutorsak styr `incomplete/incompleteReason`; resultatgräns och sökluckor är en separat beskrivning. Samma källunion och cancel-skydd består. Inga nya paket, endpoints, bildanrop eller databasmigreringar. [Kontrakt](data-and-api.md#chattens-underlag-och-svarsslut-d-081), [verifiering](verification.md#d-081--chattens-underlag-och-ofullständiga-svar).

D-072 genomför D-071:s kedja Entity/EntityRevision → uttryckligt ärendescope → fryst strukturerad lista → numrerade revisionskällor → EvidenceDialog. `chat_evidence.py` delar avsiktsigenkänning, formattering och källnummerkontroll med search/main. AI/SSE buffrar providertext före publicering; cancel kontrolleras i buffertloopen. D-075 ersätter ChatPanels separata ärendeurval med automatisk kontext. `search` → `contextual_note_scope` → `freeze_scope` löser frågeavgränsningen gemensamt för chatt och sök; objektreferensen kommer direkt från visaren och fryses i utkastet. Okända källnummer renderas som text. Inga nya paket/schemaändringar; se [kontrakt](data-and-api.md#ärendelista-och-källkontroll-d-072) och [verifiering](verification.md#d-072--ärendechatt-och-källkontroll-22-oktober-2026).

Retrieval är revisionsbunden med lexikal ranking och D-083:s strukturerade modellfilter/beräkningar; D-162 tillför LlamaIndex, frågeplanering och normaliserad poängfusion i AI-kontexten. Det gamla embedding-/FTS-indexet läses inte direkt av arbetsytans chatt. Parsern använder PyMuPDF per fysisk sida; LlamaParse är inte ett nytt standardberoende.

D-070 normaliserar svenska frågetermer i gemensamma `search.py` före befintlig PDF-/modell-/anteckningsrankning. Frågeord filtreras och uttryckliga rörformer utökas med två IFC-typer; versalt `DU` kan fortfarande sökas som teknisk egenskap. Scope, källgenerationer och SSE använder samma kontrakt. Inga nya paket, embeddings eller fullständigt IFC-index; [verifiering](verification.md#d-070--svenska-rörfrågor-22-oktober-2026).

Efter D-137 använder AI-funktioner alltid OpenAI med konfigurerad nyckel och rätt modelltillgång. Chatt/analys måste skilja faktiskt genererad text från källutdrag. Befintligt `CHAT_MODEL` används för modellval; inga liveanrop eller modellpriser verifieras av ett frontendbygge.

D-069 kopplar lokalt startscript → processmiljö/`bim-main/.env` → backendens AI-gren → OpenAI → SSE/sparat svar. D-137 ersätter lägesvalet: endast nyckel och modellkonfiguration används. Processmiljön vinner över `.env`, och konfigurationsändringar kräver omstart; se [utveckling](development.md#konfiguration) och [körstatus](verification.md#d-069--ai-läge-från-konfiguration-22-oktober-2026). Inga nya paket, scheman eller retrievalfunktioner. Chatten skickar textutdrag, ingen viewportbild eller geometri för kollisionsanalys.

Rapportanalys använder strukturerad AI. Ritning-till-modell använder bildanalys för en kalibrerad sida; D-137 tar bort lokala ersättningar. Resultatet granskas som ett separat förslag; det ersätter inte representativ BIM-kvalitetsverifiering.

## Drift, kopplingar och ändringsrisk

- Vite dev och preview proxar `/api/v1` utan att ta bort prefixet och `/auth` till backend. Klienten använder samma vägar i produktion. Den äldre `/api`-rewritevägen är borttagen; se [frontendinventeringen](frontend-audit.md).
- `workspace.app.main:app` monterar byggda statiska filer efter API-/authvägarna. Docker startar denna app, inte gamla `main:app`.
- API, worker, PostgreSQL och BlobStore måste dela samma schema och original/artefakter. Beständig lagring och backup är separata driftskrav. S3-kod finns, men en verklig S3-installation är inte verifierad av lokala diskprov.
- En gammal `entityRevision` ska ge 409. Originalrevisioner och historiska källor ska bevaras även när ett nytt index eller en modellkonvertering misslyckas.
- Vid PDF.js-/PyMuPDF-byte: verifiera rotation, CropBox, UserUnit, verklig källsida och mätning. Vid IfcOpenShell-/xeokit-byte: verifiera koordinater, GUID:er, våningar, dolda/snittade ytträffar och återställd kamera.
- Vid SSE-/proxybyte: verifiera partial frames, Unicode, terminalstatus, avbrutna anrop och att sena event inte uppdaterar fel konversation.
- Vid ändrat auth-/originupplägg: både vanlig fetch, PDF-byte och modellartefakter måste bära rätt åtkomst.

## Legacyberoenden

Den tidigare opinnade `backend/requirements.txt` hörde till LlamaParse, NumPy, pypdf, OpenAI och embeddingvägen i dokumentappen. D-119:s [raderingsjournal](repo-audit.md#raderingsjournal-äldre-backend) bevarar syfte och återimplementationsväg. Aktiv installation använder `requirements-workspace*.txt`. Legacyimport kopierar verifierbara original och köar ny indexering; den återskapar inte gamla överlagrade filer eller historiska revisioner. Tidigare DOM-highlights och andra äldre UI-funktioner har ingen automatisk workspace-motsvarighet.

Frontendens aktuella state- och livscykelkontrakt finns i [frontendguiden](frontend.md). Resultat för riktiga IFC-filer, live-AI, objektlager och driftsättning redovisas separat i [utveckling](development.md) och [kravspårning](traceability.md).

## Paketgranskning vid implementation

`npm audit` den 22 oktober 2026 rapporterade sju transitiva träffar (fem high, två moderate) via xeokit → loaders.gl → texture-compressor: image-size och sprintf-js. Dessa paket tillhör även CLI-verktyg i beroendeträdet; applikationen använder IFC/mesh-JSON och kör inte texture-compressor. Ingen tillräcklig kompatibel korrigering verifierades. Audits föreslagna automatiska byte till xeokit 2.2.5 genomfördes inte. Separat dependencyuppföljning behövs inför distribution; kör audit igen i målbygget och bedöm faktisk exponerad kod. Testresultat innebär inte att paketgranskningen är helt ren.

PyMuPDF 2:s medföljande layout/ONNX används inte för arbetsytans plain-page-kontrakt. `workspace/documents/pdf_engine.py` stänger av layout och ONNX-telemetri. Den disponibla konverteringsprocessen avslutar explicit efter fsync:at resultat för att undvika observerad native shutdown-loop; D-048.

## Lokalt designtypsnitt

@fontsource-variable/tektur 5.3.0 är tillagt och låst för D-050. Fonten importeras i main.tsx och Vite paketerar WOFF2-filer lokalt. Ingen font-CDN används. Tekturs SIL Open Font License följer med bygget på /licenses/Tektur-OFL.txt. Övriga paket och tidigare auditfynd är oförändrade.

## Separat datakedja för utvärdering

D-053:s [bim-data](../bim-data/README.md) använder egen venv och [pinnad miljö](../bim-data/requirements-data.txt): Python 3.11.15, huggingface_hub 2.2.0, IfcOpenShell 0.9.0.post1, pypdf 6.21.2 och PyMuPDF 2.0. Exakta transitiva versioner finns i kravfilen; inga appkravfiler ändrades av dataleveransen. PyMuPDF används för läsbilder och vektorkontroll utan layout/OCR, med explicit processavslut enligt D-048.

Kedjan är datauppdrag → källregister/låst SHA → oförändrade original/manifest → IFC-/PDF-/CSV-kontroller → separata objekt-/sidregister och granskningar → frågor utan facit + A/B-bedömningsmall. Hash, GUID, modellversion och fysisk PDF-sida förbinder delarna. LTU:s CSV→fil→GUID kräver explicit mappning; SKR/OVK är inte underlag för huvudbyggnaderna. Rådata, cache och stora bearbetningar hålls utanför Git; OVK:s public_access_only skiljer sig från övriga källlicenser.

Datakitets objektrader matas inte automatiskt in i workspace eller chatt. D-059 söker nu även i appimportens befintliga modellmanifest; datakitets separata objektregister används inte. Variant B behöver fortfarande D-038:s bredare index-/retrievaländringar. Några filer överskrider standardgränsen 100 MB; större testmiljö kräver separat konfigurations-/resursprov. Inget sådant prov kördes av dataleveransen.

D-059:s chattkedja är `App`-flikernas exakta revisions-ID → `chatContext`/utkastets frysta urval → blandad `versionIds`-lista → byggnadsvaliderad PDF-/manifestretrieval → sparad dokument-/modellcitation → `App.openSource`. Allt projektinnehåll använder aktuella färdiga revisioner även när fil eller modell inte är öppnad/laddad. Modellkällor öppnas via befintliga manifest-/artefaktvägar och objekt-ID; 3D-synlighet styr inte åtkomst till sökningen. Inga paket, nya tabeller eller externa tjänster tillkommer.


D-056: IssueInspector exponerar `data-issue-id`; ModelNotes binder endast matchande öppet kort till vald modellprick. Kortets DOM-mått och xeokits canvasPos ger den tillfälliga förbindelsen. Den valda tråden ligger över canvasen, under pins och kort; övriga linjer ligger fortsatt bakom.

## Lokal import och demostädning, D-060

Ingen ny runtime-dependency: importskriptet använder backendens httpx, städning/audit befintlig SQLAlchemy/psycopg och backup/restore. Flöde: validerat original/manifest → normal multipart-API → versionsblob och jobb → samma worker/IfcOpenShell/PyMuPDF → färdigt manifest/sidindex → UI. Källhash och versions-ID sparas i separat importrapport. Frågor/facit matas inte in i retrieval. LTU-komponenter får egen arbetsyta; SKR/OVK ligger inte på internationella byggnader. Database.migrate:s syntetiska seed är nu explicit testval; testfixturer uppdaterades samtidigt. Ingen API-/schemaändring.

Stora återanvända IFC-representationer kräver iteratorns geometricache, inte `create_shape` med world-coords för varje produkt. IfcOpenShells befintliga Numpy-beroende används för lokal → gemensam meterplacering → Y-up. Geometrins enheter, instansmatris, GUID/våning/egenskaper och viewer-kontrakt måste ändras/valideras tillsammans. Missade former ska synas som varningar; färdig status är inget kompletthetsintyg.


D-057 återanvänder en gemensam thread-funktion för alla modelltrådar. Högerspaltens DOM-mått och öppna Kommentar-kortets nederkant är mål; kortutvidgning kräver ny layoutberäkning. Alla modelltrådar ligger över canvasen, under pins/kort. Detta ersätter D-054:s bakre trådlager.

## Verklig chatt- och modellverifiering, D-076

Ingen ny dependency. Browserns befintliga Response/ReadableStream/TextDecoder → `meshStream` → xeokit staging ersätter helfilens `Response.json()` för mesh-geometri. Converter-kontraktet metadata före objects-array, generations-URL, hashkontroller och atomiskt modellbyte måste bevaras tillsammans. Strömning minskar behovet av en enda mycket stor JSON-sträng; renderingsgeometrin finns fortfarande i minnet.

Fryst issue-snapshot → frågans statusfilter → antal/limit → records-svar. Svenska objektord → befintlig lexikal manifeståtkomst. Frysta PDF-block → matchande fysisk sida → lägre rankade kontextblock → samma begränsade källista. Inga nya tabeller eller indexmotorer. Det läsande [original-/API-provet](../bim-data/scripts/verify_chat_real_models.py) använder redan installerade IfcOpenShell/httpx och kräver faktiska datakitets original; syntetiska CI-fixturer är separata. [Bevis](real-buildings-verification.md).

Generationsbunden modellkälla/GUID → `App`/`WorkspaceTabHost` ModelViewTarget → renderat objekts bounds → kamerafokus. Den vägen får inte anropa platsval eller konstruera ModelLocation för ett nytt problem. Källöppning utan punkt måste därför provas separat från geometrisk ytträff, både i fixtur och verklig modell.

## Planritningens sidkoppling, D-084

BuildingOverview → PlanPageEditor → api → main/plan_pages → Entity/EntityRevision → service.document_json → buildingContent/översikt. App håller editorn monterad och kopplar utkastgrind/exakt PDF-öppning. Inga nya paket eller tabeller; backup/restore omfattar befintliga tabeller. IFC-våningar och chatturval ändras inte. [Kontrakt](data-and-api.md#säker-sidkoppling-för-planritningar-d-084).

## OCR, parserdiagnos och modellanalys, D-090–D-092

PyMuPDFs befintliga OCR-API → Tesseract `swe+eng` → generationsbundna chunks/sidmetadata → gemensam sökning/API/klientens OCR-märkning. Lokalt hämtar `setup_ocr.py` hash- och revisionslåsta officiella språkdata; Docker installerar Tesseract/språkpaket. Inga nya Python-dependencies. [Konfiguration](ocr.md).

IFC-original/hash → gemensam strikt parser → IfcOpenShells redan installerade triangulering/BVH och Numpy → fryst analysrapport → granskningsförslag → exakta modellkällor. `model_analysis_jobs` och worker/processing delar befintliga timeout-/lease-/publiceringsregler. Frontendens ReviewDialog/ModelAnalysisResults använder samma Job/Proposal-API; inga nya tabeller eller externa analystjänster. Backupens databassnapshot bevarar rapport/provenance och befintliga modellgenerationer. [Kedja och begränsningar](model-analysis.md).


## Trappstöd, D-094

ModelViewport:s laddade revisioner/geometriereferenser → ground.ts bounds-index vid gångstart → synlighetskontroll och exakt triangelstöd → useWalkNavigation:s delsteg → kamera 1,65 m över ytan. Indexet rensas vid exit/scenbyte. Inga geometriarrayer kopieras; stora enskilda mesh kan fortsatt kosta många triangelprov. Gången ändrar inte chatturval/problemankare. WalkMap bevarar startvåningen och döljer pil på annan höjd. [Beteende och gränser](frontend.md#trappor-och-golvföljning-d-094).


## Rapportanalysens täckning, D-103

Befintliga Chunk/Generation → worker → intelligence + report_coverage → Job.result → ReviewDialog/ReportAnalysisResults. Samma frysta revisions-/generationsidentitet och transaktion som förslagen används. Befintlig PDF-källöppning visar originalets sida; den ändrar inte kvittot. Inga nya paket, tabeller, externa tjänster eller endpoints. [Kontrakt](data-and-api.md#rapportanalysens-täckning-d-103).


D-106 utökar samma rapportkedja med standardbibliotekets `ThreadPoolExecutor`: högst tre leverantörsanrop per analysjobb. Progress går tillbaka till worker och beständig Job under egen lease-kontrollerad transaktion; leverantörstrådar använder inga DB-sessioner. Alla delar valideras innan den befintliga förslagstransaktionen publicerar. [Kontrakt](data-and-api.md#hela-rapporter-i-delar-d-106).
## Fragments-prov, D-108

Isolerat `bim-data/experiments/fragments` har egna låsta Fragments/Three/web-ifc-beroenden och en lokal worker. Konvertering läser originalfiler, browsern läser försöksartefakter, verifiering använder backendens befintliga IfcOpenShell. Vite/Playwright återanvänds från frontendens utvecklingsberoenden. Ingen koppling från produktionsvisaren eller generations-API:t till Fragments införs. [Kedja och versionsval](fragments-experiment.md).
