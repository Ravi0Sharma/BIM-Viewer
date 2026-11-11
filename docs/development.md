# Utveckling och drift

## LlamaIndex för chatt, D-162

Installera backendens uppdaterade `requirements-workspace.txt` och starta om API; bygg/ladda om frontend. `llama-index-core==0.14.25` är redan installerat i denna arbetskopias backendmiljö och pip check godkänt. Ingen databasändring krävs. Ordinarie server har inte startats om genom proven. Grafretrieval kräver D-161-index; befintliga modellgenerationer uppgraderas enligt nästa avsnitt. Text-/objektfält kan återhämtas även från äldre index med synlig grafbegränsning.

`WORKSPACE_CHAT_CONTEXT_TOKENS` har standard 16000, tillåtet 1024–64000. Avser källutdrag, kompakt täckning, verktygsresultat och valt ärende i cl100k-tokens; inte systemprompt, hela historiken, bild eller svarets tokens. Tokenizerns vokabulär följer installerat paket och laddas lokalt. Planner använder befintliga `OPENAI_API_KEY`/`CHAT_MODEL`, en providerbegäran med 20 s timeout och inga SDK-retries. Plannerfel ger ursprungsfrågans retrieval samt synlig diagnos. Replay av färdigt request kör inte om planeringen. `planning_usage` hålls separat; slutgenereringens kostnadsfält är inte sammanlagd kostnad för båda anropen.

Riktade tester från backend: `.venv/bin/python -m pytest -q tests/test_retrieval_planner.py tests/test_context_retrieval.py tests/test_context_chat.py`. Full backend och frontend enligt ordinarie guide; browser `WORKSPACE_E2E_URL=http://127.0.0.1:5188 npx playwright test tests/e2e/chat-context.spec.ts` mot separat Vite och isolerade API-fixturer. [Faktiska resultat](verification.md#d-162--llamaindex-för-chatt).

Liveprovets CLI från repo-roten: `PYTHONPATH=bim-main/backend bim-main/backend/.venv/bin/python bim-data/experiments/graph/verify_context.py --help`. Prov använder syntetiskt underlag, inte ordinarie projektdata; liveanrop kostar. [Rapport](../bim-data/reports/context-d162.json) redovisar modell, tokenanvändning och avgränsade utfall.

## IFC-relationsgraf, D-161

Nya IFC-index innehåller grafen. Befintliga modeller behöver ny generation. Kör först `PYTHON_DOTENV_DISABLED=1 .venv/bin/python -m workspace.cli.index_models --building BYGGNADS_ID` med explicit rätt databas-/lagringsmiljö, och därefter samma urval med `--apply` när uppgraderingen ska publiceras. Utan apply skrivs inget. Redan aktuella grafindex hoppas över; äldre semanticIndex uppgraderas, original/mesh och historik bevaras. Ingen driftomindexering eller omstart av ordinarie server har gjorts i implementationstesterna. Starta om API/worker för nya koden.

Från backend: `PYTHON_DOTENV_DISABLED=1 .venv/bin/python -m pytest -q tests/test_model_graph.py tests/test_graph_api.py tests/test_graph_search.py tests/test_model_index.py tests/test_index_models.py tests/test_structured_search.py tests/test_structured_api.py tests/test_chat_tools.py tests/test_chat_routing.py tests/test_search_evidence.py`. Fullsvit enligt ordinarie guide nedan. Alla fixturer använder isolerad databas; inga live-AI-anrop behövs.

Läsande originalprov från repo-roten: `PYTHONPATH=bim-main/backend bim-main/backend/.venv/bin/python bim-data/experiments/graph/verify_original.py --help`. Scriptet jämför direkta IfcRel-poster med fryst graftraversering och kan skriva separat JSON-rapport. [Körresultat](verification.md#d-161--ifc-relationsgraf).

## Chatt utan screenshot, D-153

Bygg/ladda om frontend; ingen backendändring eller migration krävs. Kör npm run typecheck, npm test, npm run build samt tests/e2e/chat-context.spec.ts och tests/e2e/model-priority.spec.ts mot separat Vite-port via WORKSPACE_E2E_URL. Browserproven använder isolerade API-fixturer och riktig WebGL/PDF-visning, inga AI-anrop eller driftdata. [Resultat](verification.md#d-153--chatt-utan-screenshot).

## RAG-fortsättning, D-152

Starta om API-processen för nytt chattbeteende. Ingen migration, omindexering, frontendbyggning eller ny miljövariabel krävs. Befintlig OPENAI_API_KEY/CHAT_MODEL används även när sökningen saknar träffar. Gamla request-ID:n återspelar sina tidigare svar; skicka frågan som nytt meddelande för ny körning.

Riktade prov från backend: PYTHON_DOTENV_DISABLED=1 .venv/bin/python -m pytest -q tests/test_chat_routing.py tests/test_chat_tools.py tests/test_structured_api.py tests/test_issue_chat.py tests/test_visual_chat.py tests/test_search_evidence.py tests/test_structured_search.py. [Faktisk körstatus](verification.md#d-152--rag-vid-obesvarad-modellfråga).

## Kö, revisioner och formatprov, D-147–D-149

Ingen backendmigration eller nytt paket. Starta om API och ladda om frontend för den nya generationskartan. Oskickade registreringar finns i webbläsarens `bim-issue-outbox`, inte i serverns backup; radera inte webbplatsdata för att felsöka kön. Vanlig sparning av befintliga problem kräver nätanslutning. [Driftgränser och återställning](dalux-improvements.md#sändkö-d-147).

Riktade prov från respektive backend/frontend: `python -m pytest -q tests/test_saved_view_generations.py tests/test_model_analysis_jobs.py tests/test_workspace.py`, `npm test`, `npm run typecheck`, `npm run build`. Browserfilerna `issue-outbox.spec.ts`, `viewer-loading.spec.ts`, `object-evidence.spec.ts` och `model-priority.spec.ts` använder isolerade HTTP-fixturer; kör mot separat Vite-port med `WORKSPACE_E2E_URL`.

Format-/GPU-prov från projektroten, en körning åt gången:

```sh
VIEWER_CPU_BENCH=1 VIEWER_CPU_VARIANTS=baseline VIEWER_CPU_CYCLES=1 \
VIEWER_FORMAT_AUDIT=1 VIEWER_CPU_REPORT=/private/tmp/dalux-format-gpu.json \
node bim-data/experiments/viewer-cpu/benchmark.mjs
```

Kräver installerad Chrome och D-138:s lokala publika VS-artefakter. Ingen appdatabas eller extern AI. [Mätmetod och begränsningar](dalux-improvements.md#format-och-gpu-anrop-d-149).

## Återkontroll, D-146

Starta om API och worker efter koduppdatering. Ingen migration eller driftomindexering behövs. Äldre accepterade fynd använder bevarad ursprungsanalys där entydig identitet finns. Riktat backendprov: `.venv/bin/python -m pytest -q tests/test_issue_rechecks.py tests/test_model_analysis.py tests/test_model_analysis_jobs.py`. Frontend: vanliga typkontroll/test/bygge samt `tests/e2e/issue-rechecks.spec.ts` och `tests/e2e/model-analysis.spec.ts`; dessa browserprov mockar API och skapar ingen driftdata. [Körstatus och begränsningar](verification.md#d-146--återkontroll-mellan-modellrevisioner).

## Objektgranskningar, D-145

Starta om API med ny kod och bygg/ladda om frontend. Ingen migration eller workerändring. Nya granskningar sparas i befintlig databas; bevara historiska generationer och vanlig backup. Ordinarie lokal server har inte startats om genom implementationstesterna.

Riktad backend: `PYTHON_DOTENV_DISABLED=1 .venv/bin/python -m pytest -q tests/test_object_reviews.py tests/test_structured_search.py tests/test_structured_api.py tests/test_chat_tools.py tests/test_chat_routing.py tests/test_api_routing.py`. Frontend: `npm run typecheck`, `npm test`, `npm run build`. Browser: `WORKSPACE_E2E_URL=http://127.0.0.1:5184 npx playwright test tests/e2e/object-review.spec.ts tests/e2e/viewer-usability.spec.ts tests/e2e/chat-context.spec.ts` mot separat Vite. Dessa browserprov mockar API och använder riktig WebGL; ingen åtkomst till ordinarie projektdata eller AI. [Körstatus och gränser](verification.md#d-145--gemensamt-objekturval).

## Langfuse U17, D-142

Befintlig privat `.env` innehåller aktivering och projektinställningar; ändra inte nycklar för denna uppdatering. Starta API/worker med ny kod. Ingen migration eller nytt paket. `python -m workspace.core.observability check` kontrollerar autentisering; `verify TRACE_ID` läser mottagna observationer från senaste dygnet. Använd `--since 2026-10-26` för ett äldre spårs startdatum. Fulla kommandon och kostnadsgränser i [Langfuse-guiden](langfuse.md); [faktiskt körresultat](verification.md#d-142--langfuse-u17).

## Gemensam utvärderingsbaslinje, D-140

[U06:s kontrakt, facit och körresultat](cross-document-test-plan.md#u06--körbar-gemensam-baslinje-d-140). Kör från repo-roten med befintlig backendmiljö och datakitets original på plats:

```sh
PYTHON_DOTENV_DISABLED=1 PYTHONPATH=bim-main/backend bim-main/backend/.venv/bin/python -m workspace.cli.evaluate_baseline check
PYTHON_DOTENV_DISABLED=1 PYTHONPATH=bim-main/backend bim-main/backend/.venv/bin/python -m workspace.cli.evaluate_chat
PYTHON_DOTENV_DISABLED=1 PYTHONPATH=bim-main/backend bim-main/backend/.venv/bin/python -m workspace.cli.evaluate_baseline run --output .runtime/u06-local-new --variant A-retrieval
PYTHONPATH=bim-main/backend bim-main/backend/.venv/bin/python -m workspace.cli.evaluate_baseline run --output .runtime/u06-live-new --variant A-current --live --env-file bim-main/.env
```

Utmatningskatalogen måste vara ny. `--live` gör riktiga AI-anrop med kostnad; användarens godkännande av den genomförda U06-körningen gällde Dental/OVK-utdrag och två frysta PDF-bilder till OpenAI. Utan `--live` körs endast retrieval, inte falska AI-svar. `--env-file` läser bara nyckel, modellnamn och OCR-inställningar; privat databas, S3 och traceexport används inte. Ny SQLite/datamapp skapas under output, inbyggd worker är av och importjobb körs uttryckligen. Original, ordinarie byggnader och `.env` ändras inte.

`results.json` är körresultat, `review-template.json` är en **tom mall**. Kopiera mallen till en ny granskningsfil, fyll granskare/metod och samtliga 0/0,5/1-bedömningar med originalbelägg. Ändra aldrig referenssvar för att passa ett appsvar. CLI avslutar med 1 vid blockerad körning och 2 när en livekörning har icke-slutförda fall; resultaten sparas ändå. Kvalitetsbrister i slutförda svar syns först vid granskning. Sammanställ separat:

```sh
PYTHONPATH=bim-main/backend bim-main/backend/.venv/bin/python -m workspace.cli.evaluate_baseline summarize --results .runtime/u06-live-new/results.json --review .runtime/u06-live-new/review.json --output .runtime/u06-live-new/summary.json
PYTHONPATH=bim-main/backend bim-main/backend/.venv/bin/python -m workspace.cli.evaluate_baseline compare --a .runtime/u06-a/results.json --review-a .runtime/u06-a/review.json --b .runtime/u06-b/results.json --review-b .runtime/u06-b/review.json --change 'Beskriv den enda avsedda ändringen' --output .runtime/u06-ab.json
```

A/B kräver samma studiehash och alla fall. Dölj variantetikett vid oberoende bedömning, balansera ordning och skilj kalla/varma upprepningar vid prestandajämförelse. Prisöverstyrningar stöds via befintliga `WORKSPACE_TRACE_PRICE_*` enligt [Langfuse-guiden](langfuse.md); runner sparar uttryckligen konfigurerade prisfält. Saknas pris ska kostnaden vara okänd. Ändrade original, frågor eller facit kräver en ny studieversion, inte uppdaterade hashvärden i samma publicerade v1.

Den sparade A-koden finns i [code.zip](../bim-data/evaluation/u06/baseline-2026-10-26/code.zip), med [hashar och paketversioner](../bim-data/evaluation/u06/baseline-2026-10-26/metadata.json). För exakt äldre kod: packa upp i en separat `<replay>/bim-main/backend`, gör `<replay>/bim-data` till en länk till originaldatakitet och sätt `PYTHONPATH` till den uppackade backenden. Använd samma Python/paketversioner och en ny outputkatalog; skriv inte över arbetskoden. Kör med explicita sparade modell/OCR-inställningar. Leverantörens modellalias och slumpvariation kan fortfarande ändra AI-svaren. Den arkiverade första runnern föregår tillägget `summarize` och exitkod 2; granskning/jämförelse kan göras med aktuell runner mot oförändrade gamla resultat.

Riktade tester från backend: `PYTHON_DOTENV_DISABLED=1 .venv/bin/python -m pytest -q tests/test_evaluate_baseline.py tests/test_visual_chat.py tests/test_structured_api.py tests/test_chat_tools.py tests/test_observability.py`. [Körbevis](verification.md#d-140--gemensam-utvärderingsbaslinje).

## CPU-prov, D-138

Isolerat CPU-/SDK-prov, utan databas eller nätverk i den mätta laddfasen. Befintliga DigitalHub-/Sixty5-VS-artefakter måste finnas under importprofilen; provet vägrar gissa mellan flera generationer. [Harness](../bim-data/experiments/viewer-cpu/benchmark.mjs) startar egen Vite på loopback 8025 och separat Chrome med ordinarie grafikbackend. Inga importjobb eller skrivande API-anrop. Kör från repo-roten, utan samtidiga byggen/tester:

```sh
VIEWER_CPU_BENCH=1 \
VIEWER_CPU_BASELINE_REF=2d62e62c63b93958da05d929da481587f4d86956 \
VIEWER_CPU_PARSER="$PWD/bim-main/frontend/src/workspace/viewports/meshStream.ts" \
VIEWER_CPU_VARIANTS=baseline,parser \
VIEWER_CPU_CYCLES=3 \
VIEWER_CPU_REPORT=/private/tmp/viewer-cpu-parser-ab.json \
node bim-data/experiments/viewer-cpu/benchmark.mjs
```

Git-referensen materialiserar de fem ursprungliga laddningsfilerna i en tillfällig mapp. Kandidaten är aktuell parser; övriga laddningsfiler är samma i båda varianterna. Käll-/artefakthashar sparas och källor ska vara orörda under varje serie. Sätt `VIEWER_CPU_INPUT=1` och ett annat rapportmål för klickprovet; Event Timing mäter bara observerade interaktioner och injektorn begränsar samtidiga klick. Det är inte appens INP. `VIEWER_CPU_VARIANTS=baseline,batch125k,batch62k,edges-off` ger SDK-diagnostik. `edges-off` skickar tomma kantindex, ändrar bilden och är ingen produktvariant. `VIEWER_CPU_PROFILE=1` sparar CPU-profiler; håll profilerade diagnoser skilda från A/B-tider utan profiler.

Artefakten hämtas till Blob före tidtagning. Mätt kedja är strömläsning → parsing → geometri → SDK → direkt publicering i en fristående viewer. Reacts urval/publicering ingår inte. Tre frames efter commit är en bildapproximation, inte bevisad skärmpresentation. Heap/backing och renderer-RSS omfattar inte allt GPU-minne; Blob kan räknas in. Fasvärden överlappar delvis, bland annat `finalize`/`preFinalize`, och ska inte summeras till ett CPU-facit. [Resultat och gränser](verification.md#d-138--cpu-skanning).

Full parserparitet över samtliga avkodade objekt/metadata/geometri, separat från browsermätning:

```sh
VIEWER_CPU_BENCH=1 node bim-data/experiments/viewer-cpu/parity.mjs
```

`VIEWER_CPU_PARITY_OUTPUT` väljer rapportmål; standard är en fil i systemets temporärmapp. Den låsta Git-parsern och aktuell appparser körs genom samma 64 KiB-ström; längdprefixade objektserialiseringar jämförs med SHA-256. Frontendens vanliga typecheck/test/build samt `viewer-loading.spec.ts`, `model-priority.spec.ts` och `viewer-usability.spec.ts` täcker appregression. Verklig modellväxling återkörs via [D-122:s skrivskyddade prov](#stora-modellprov-d-102).

## AI alltid aktiv, D-137

Chatt, rapportgranskning och ritningsanalys använder alltid OpenAI. `WORKSPACE_AI_MODE` är borttagen och eventuellt gammalt värde ignoreras. Ange `OPENAI_API_KEY` i befintlig privat `.env` eller processmiljö. `CHAT_MODEL` och `ANALYSIS_MODEL` behåller sin prioritet. Starta om API och worker efter ändringar; ingen migration behövs.

Saknad/tom nyckel ger ett tydligt fel vid AI-anrop. Leverantörsfel ger misslyckat svar/jobb, utan lokal rapport- eller ritningsersättning. Capabilities beskriver stödda funktioner, inte leverantörshälsa, och har inget `aiMode`. Deterministiska verktyg och chattens källkontroll behålls. Äldre D-069-konfiguration nedan är historik och ersätts här.

Offlineprov använder SDK-dubblar i tester, separat testdatabas och `PYTHON_DOTENV_DISABLED=1`; en flagga kan inte stänga av produktens AI-anrop. Den vanliga dataprofilens privata nyckel ändras inte. [Beslut](decisions.md#ai-alltid-aktiv), [körresultat](verification.md#d-137--ai-alltid-aktiv).

## Mappar för rotmoduler, D-132

Aktuell API-start är `workspace.app.main:app`. Driftkommandon körs med `python -m workspace.cli.worker`, `workspace.cli.processing`, `workspace.cli.maintenance`, `workspace.cli.index_models`, `workspace.cli.legacy_import` eller `workspace.cli.evaluate_chat`. Observability-kontroll: `python -m workspace.core.observability`. Tidigare `workspace.main` och motsvarande rotmoduler finns inte kvar; uppdatera egna externa skript/importer.

`start-dev.sh`, `bim-data/scripts/start_workspace.sh`, Docker och Compose använder nya vägar. Samma `.env`, datarot och frontend `dist`; inga databaser flyttas och ingen schema-/indexuppgradering krävs. Starta om äldre API-/workerprocesser för att undvika sena importer från borttagna rotmoduler. [Kodkarta](backend.md#mappar-för-rotmoduler-d-132), [kontroller](verification.md#d-132--mappar-för-rotmoduler).

## Hela backendens organisation, D-131

Alla kända repoimporter följer [funktionspaketen](backend.md#ansvarsfördelning-d-131). Efter D-132 är driftkommandon `workspace.app.main:app`, `python -m workspace.cli.worker`, `workspace.cli.processing`, `workspace.cli.maintenance`, `workspace.cli.index_models`, `workspace.cli.legacy_import`, `workspace.cli.evaluate_chat` och `workspace.core.observability`. Worker-CLI delegerar till jobs.runner; dess `.env`-bas är samma appkatalog trots extra mappnivå. Ingen schema-/indexuppgradering krävs.

Starta om äldre API-/workerprocesser när filflytten tas i bruk: redan importerad kod kan ha lokala importer till de gamla modulvägarna. Kontrollera pågående jobb/strömning före omstart. Testfixturen `client` finns i tests/conftest.py; pdf/upload/work/issue_payload/stored_model i tests/helpers.py. Patcha ägarmodulen (entities, jobs.queue/runner/indexing eller analysis.provider), inte en gammal samlingsfil. [Faktiska körningar](verification.md#d-131--hela-backendens-organisation).

## Backendens API-mappar, D-130

Appen och `create_app` ligger efter D-132 i `workspace.app.main`. Appfabriken registrerar grupperna från `workspace/api/router.py`; endpoints finns nu under `workspace/api/`. `get_database` definieras i `api/dependencies.py` och återexporteras från `main` med samma identitet för befintliga testoverrides. Databas-/workerbeteende, `.env`-bas och frontendmount är bevarade; modul-/CLI-vägar följer D-132. [Filkarta](backend.md#api-mappar-d-130), [körbevis](verification.md#d-130--försiktig-api-flytt). Kör backendtester enligt de befintliga kommandona nedan; ingen omindexering eller migrering behövs.

## En aktiv app, D-119

Startkedjan är verifierad i källkod: `start-dev.sh` → `bim-data/scripts/start_workspace.sh` → `workspace.app.main:app`, och `frontend/index.html` → `src/main.tsx` → `workspace/App.tsx`. Docker använder samma API och byggda frontend; Compose startar dessutom `workspace.cli.worker`. Äldre appkod är borttagen efter inventering, medan `workspace.cli.legacy_import`, schemaövergångar och backup/restore finns kvar. [Funktionskarta och raderingsjournal](repo-audit.md), [säkerhetsgränser](backend-audit.md), [aktuella körresultat](verification.md#d-119--repogranskning-och-en-appversion).

Compose kontrollerar nu `http://127.0.0.1:8000/status`, samma port som Dockerbildens API. Den tidigare porten 5173 var Vites utvecklingsport och hindrade en separat worker från att starta efter en frisk API-container. `docker compose --env-file /dev/null config --quiet` validerar strukturen utan att läsa privat `.env`; det bevisar inte containerdrift.

`start_workspace.sh` är en maskinspecifik profil: den anger den befintliga lokala PostgreSQL-databasen, dataroten och tomt `SITE_PASSWORD`. Använd inte den för isolerade tester. Följ testkommandona nedan med egen databas/rot; sätt `PYTHON_DOTENV_DISABLED=1` när testprocessen inte ska läsa privat konfiguration. Kör inte skrivande browserprov mot vanlig port 8000.

## Git och importhistorik

Repo har Git-historik. Den äldre appkoden kan läsas från basrevision `6774ec8`; [raderingsjournalen](repo-audit.md#raderingsjournal-äldre-backend) och [frontendjournalen](frontend-audit.md) bevarar funktion, motiv och återimplementation. Detta ersätter inte databasbackup. Import av gamla databaser sker endast genom uttryckligt CLI nedan. Historiska dokument som anger att arbetsmappen saknade Git beskriver sin dåvarande leverans.

## Env-filer, D-116

| Fil i bim-main | Användning |
| --- | --- |
| .env | Aktiv privat konfiguration. API, separat worker och CLI läser filen vid processstart. Processmiljön har företräde. Git-ignorerad; hemligheter stannar här. |
| .env.example | Enda delbara mallen, komplett för nuvarande workspace-app. Laddas inte vid körning; använd vid ny installation. |

D-117 ersätter D-116:s val att behålla två mallnamn: den kompletta workspace-mallen har flyttats till .env.example och .env.workspace.example har tagits bort. Aktiv .env och dess befintliga nycklar bevaras. TESSDATA_PREFIX pekar nu på de verifierade lokala swe/eng-språkfilerna; gäller vid nästa backendstart. Prisvariabler ingår inte i standardmallen eller Compose: använd Langfuses modellkatalog. Lokala avancerade prisöverstyrningar stöds fortfarande enligt [Langfuse-guiden](langfuse.md). [Verifiering](verification.md#d-116--env-aktivering).

Pytest stänger alltid av extern traceexport och den vanliga tracefilen via conftest.py innan varje test. SDK-prov använder explicit testdubbel eller minnesexportör. Därmed kan lokal .env ha aktiv Langfuse utan att tester exporterar provdata.

## Langfuse, D-115

Se [aktivering, anslutningskontroll, token/kostnad och kvalitetspoäng](langfuse.md). Installera backendens requirements-workspace-observability.txt; Dockerbilden inkluderar det. WORKSPACE_TRACE_LANGFUSE=1 samt public/secret key och LANGFUSE_BASE_URL krävs för export. API/worker läser befintlig .env och behöver omstart vid ändring. Ingen frontendnyckel. Riktade prov: tests/test_observability.py och tests/test_observability_api.py. [Körstatus](verification.md#d-115--langfuse).

D-114 tillför frysta modell-/PDF-bilder i chatten; se [aktuellt bildkontrakt](visual-chat.md). Äldre beskrivningar av text-only-chatten nedan gäller flödet utan bifogad bild.

## Fragments-prov, D-108

Separat experiment, inte produktionsserver. Kör `npm ci --prefix bim-data/experiments/fragments` för låsta försöksberoenden. Ordinarie frontendberoenden behövs för Vite/Playwright. Generera IFC-facit:

```sh
bim-main/backend/.venv/bin/python bim-data/experiments/fragments/verify_ifc.py
```

Konvertera ett original till `.runtime/fragments/<projekt>-<disciplin>.frag` med `node bim-data/experiments/fragments/convert.mjs INPUT.ifc OUTPUT.frag`; befintliga artefakter kräver uttryckligt `--overwrite`. De fem exakta originalen och hasharna finns i [rapporten](../bim-data/reports/fragments-conversion.json). Kör stora konverteringar sekventiellt före browsermätning.

```sh
node bim-main/frontend/node_modules/vite/bin/vite.js --config bim-data/experiments/fragments/vite.config.mjs
FRAGMENTS_BENCH=1 FRAGMENTS_CYCLES=6 node bim-data/experiments/fragments/benchmark.mjs
bim-main/backend/.venv/bin/python bim-data/experiments/fragments/verify_ifc.py --compare .runtime/fragments/browser.json
```

Servern binder loopback 8024. `FRAGMENTS_REPORT` väljer utdata, `FRAGMENTS_PROJECTS` väljer `digital_hub,sixty5`; minst tre varv krävs. Ändra inte viewer/paket/benchmark under mätning; källhashar kontrolleras. Vanliga appen på 8000 används inte. Provet blockerar externa browseranrop och skrivande HTTP-metoder. [Metod, importskillnader och mätgränser](fragments-experiment.md).

Sexobjektsbryggan återkörs med `mesh_bridge.py` i backendens Pythonmiljö följt av `node bim-data/experiments/fragments/bridge.mjs`; redan skapad artefakt kan enbart verifieras med `--verify-existing`. `node bim-data/experiments/fragments/check_bridge.mjs` kräver provservern och aliasar en fixture-URL till bryggartefakten enbart i sitt separata browsercontext. Det skriver också en PNG av den sparade `bim-data/reports/fragments-section.svg`. Inga produktions-API-anrop görs.

## Stora-modellprov, D-102

D-122 har ett separat av/på-/prioritetsprov mot samma skrivskyddade API nedan. Bygg frontend först och ändra inte `dist` under körning. Från projektroten:

```sh
WORKSPACE_VIEWER_BENCH=1 WORKSPACE_E2E_URL=http://127.0.0.1:8023 node bim-data/scripts/benchmark_model_switching.mjs
```

`BIM_BENCH_OUTPUT` väljer JSON-/bildmål, standard `/private/tmp/bim-model-switching.json`. `BIM_BENCH_PROJECTS=digital_hub,sixty5` är standard. Provet initierar VS, väljer bort under pågående laddning, återväljer, växlar tre cachevarv och kontrollerar en artefakthämtning samt prioriteringar, objektantal, minne och förutbestämda tidsgränser. Sixty5 provar också tre discipliner samt att ventilation över cachebudgeten laddas om vid återval; omförsöket avbryts. Ingen import, migrering, AI eller skrivande API-anrop. [Funktion/gränser](model-switching.md#aktuellt-beteende-d-122), [körprotokoll](verification.md#d-122--små-laddningspass-och-prioritet-vid-påslag). Äldre `benchmark_viewer.mjs` väntar alltid på ny artefakthämtning i avbrottsfasen och är därför inte anpassat till cacheträffar; använd D-122:s prov för detta flöde.

Bygg färdig frontend och låt `dist` vara oförändrad under körningen. Provet läser befintliga offentliga DigitalHub-/Sixty5-importer, använder separat Chrome med datorns ordinarie grafikbackend och blockerar skrivande API-/externa anrop:

Starta först [isolerad read-only-API](../bim-data/scripts/viewer_benchmark_api.py) från projektroten. Standarddataprofilen är samma lokala PostgreSQL/lagringsrot som start_workspace.sh; `DATABASE_URL`/`PERSIST_DIR` kan ange en annan **befintlig** PostgreSQL-profil. Bootstrappen sätter databasens transaktioner read-only, ersätter normal startup och blockerar skrivande HTTP-metoder. Inga migreringar, workers eller chattåterhämtning körs vid start. Kör bara på loopback:

```sh
PYTHONPATH=bim-main/backend SITE_PASSWORD='' WORKSPACE_RUN_WORKER=0 WORKSPACE_S3_BUCKET='' bim-main/backend/.venv/bin/python -m uvicorn viewer_benchmark_api:app --app-dir bim-data/scripts --host 127.0.0.1 --port 8023
```

```sh
WORKSPACE_VIEWER_BENCH=1 WORKSPACE_E2E_URL=http://127.0.0.1:8023 node bim-data/scripts/benchmark_viewer.mjs
```

`BIM_BENCH_OUTPUT` anger JSON-rapport, `BIM_BENCH_CYCLES` antal varv (standard 3), `BIM_BENCH_PROJECTS` projekt (`digital_hub,sixty5`) och `BIM_BENCH_TIMEOUT_MS` tidsgräns (standard 180000). Endast minst tre varv kan godkänna stabilitetsdelen. Mätningar/gränser ägs av [stora-modellprotokollet](large-models.md); renderer-RSS är inte totalt GPU-minne. API:s chattläsning kan återhämta gamla svar enligt D-105 även vid GET: för strikt skrivskyddat prov används DB-läsbehörighet/read-only-transaktioner, vilket kan ge chattfel utan att modellprovet fallerar.

## Lokal start

Python 3.11 verifierades lokalt; containern använder 3.12. Frontend bygger med Node 22 i Docker. En befintlig `.env` ska inte skrivas över. Se [exempelkonfigurationen](../bim-main/.env.example); värden kan sättas i servermiljön. Standardläget gör inga externa AI-anrop.

```sh
cd bim-main/backend
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements-workspace.txt
SITE_PASSWORD='' WORKSPACE_RUN_WORKER=1 WORKSPACE_ENABLE_DEV_ENDPOINTS=0 PERSIST_DIR=../.runtime/local .venv/bin/python -m uvicorn workspace.app.main:app --host 127.0.0.1 --port 8000
```

Tom/utelämnad `DATABASE_URL` ger en separat SQLite-databas under lagringsroten. För delad pilot: `DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE`. API och worker måste ha samma URL och bloblager.

```sh
cd bim-main/frontend
npm ci
npm run dev
```

Öppna `http://127.0.0.1:5173`. Vite proxar `/api/v1` och `/auth` till port 8000; `BACKEND_URL` kan ändra målet. Samma proxy finns för `npm run preview`. Produktionsbygget serveras direkt av nya FastAPI när `frontend/dist` finns.

För separat worker: sätt `WORKSPACE_RUN_WORKER=0` i API och kör med samma servermiljö:

```sh
cd bim-main/backend
.venv/bin/python -m workspace.cli.worker
```

`--once` bearbetar väntande jobb och avslutar. Demo skapas bara med uttrycklig knapp/endpoint och `WORKSPACE_ENABLE_DEV_ENDPOINTS=1`; den består av märkt exempelrapport och egen exempelgeometri. Testbyggnader och demo är inte kundunderlag.

### Återhämtning och hälsa, D-104

Långkörande inbyggd och separat worker återförsöker automatiskt efter databasfel. Loggen visar felklass och väntan utan SQL/parametrar. Importen återtas genom befintlig 120-sekunders lease; tre claims per jobb gäller fortfarande. Felaktig PDF/IFC räknas fortsatt som bearbetningsfel. `--once`, process-pending och uppstartens databas-/schemavalidering är engångskörningar och omfattas inte av loopens retry.

Övervaka `GET /status`: HTTP 503 betyder databasfel eller sjuk inbyggd worker; HTTP 200 återkommer efter återhämtning. `worker:external` betyder uttryckligen oövervakad separat process. API-hälsa i Compose bevisar därför inte separat workers hälsa. API och worker delar fortsatt databas/bloblager, inga nya runtimeberoenden. [Exakta statusfält](data-and-api.md#workerhälsa-d-104), [köregler](backend.md#jobb-lease-och-publicering).

Regression: från `bim-main/backend`, kör `.venv/bin/python -m pytest -q tests/test_worker_recovery.py tests/test_workspace.py`; full backend enligt testkommandona nedan. Proven använder isolerad databas och syntetisk PDF. De injicerar avbrott och tidigarelägger lease-utgång för att slippa två minuters väntan. [Faktisk körstatus](verification.md#d-104--självläkande-worker).

## Konfiguration

| Variabel | Standard och innebörd |
| --- | --- |
| `DATABASE_URL` | Tomt: lokal SQLite. PostgreSQL för delad databas. |
| `PERSIST_DIR` | Lokal separat `.workspace-data`; arbetsytan lägger data under `workspace/`. |
| `SITE_PASSWORD` | Tomt: ingen grind. Annars gemensam cookie-session, inte användarroller. |
| `WORKSPACE_RUN_WORKER` | `1`: inbyggd worker. `0` eller saknat värde: ingen inbyggd worker; separat process behövs för jobb. Övriga värden stoppar API-start. |
| `WORKSPACE_ENABLE_DEV_ENDPOINTS` | Endast `1` öppnar demo-seed/process-pending. Standard stängt. |
| `OPENAI_API_KEY` | Krävs för AI-anrop. Skickas aldrig till frontend. |
| `CHAT_MODEL` / `ANALYSIS_MODEL` | Konfigurerbara modellnamn. Analys faller tillbaka till CHAT_MODEL; kodens reserv är `gpt-5.5`, inte en tillgänglighetsgaranti. |
| `WORKSPACE_MAX_UPLOAD_MB` | 100 MB per fil. |
| `WORKSPACE_JOB_TIMEOUT_SECONDS` | 180 sekunder för PDF-/IFC-subprocess, högst 3600. |
| `WORKSPACE_S3_BUCKET` | Valfritt: gemensamt S3-lager med checksumkontrollerad lokal cache. |
| `WORKSPACE_S3_PREFIX` / `WORKSPACE_S3_ENDPOINT` | `workspace` / standard AWS-endpoint. |
| `AWS_REGION` | `eu-north-1`; credentials via vanliga AWS-miljövariabler eller IAM-roll. |

### Workerval, D-133

API validerar `WORKSPACE_RUN_WORKER` före databasstart: exakt `1` startar inbyggd worker och exakt `0` stänger av den. Saknat värde använder `0`; tom sträng, `5`, `true` och omgivande blanksteg är ogiltiga och ger ett tydligt startfel. `.env.example` väljer `1` och förklarar båda lägena. `main.py` använder därefter det booleska värdet `run_worker` för startvillkoret.

Processmiljön har fortsatt företräde framför `.env`. Den maskinspecifika profilen `start_workspace.sh` exporterar uttryckligen `1`, så ett annat värde i `.env` påverkar inte den profilens workerval. Compose använder fortsatt `0` i API:t och startar separat worker. Inställningen startar eller övervakar inte den separata processen; `/status` visar då `worker:external`. Privat `.env` och startprofilernas prioritet ändras inte. [Beslut](decisions.md#tydligt-workerval), [kontroller](verification.md#d-133--tydligt-workerval).

### Rensad standardkonfiguration, D-113

Compose och `.env.example` innehåller inte längre AWS-/S3-inställningar. Standardpaketeringen använder lokal disk; API och separat worker delar volymen `workspace-data:/data`. Den vanliga lokala startprofilen stänger redan av S3. Timeout, uppladdningsgräns och worker-/devflaggor behålls eftersom koden använder dem. Dockerfile, Compose och Railway-konfiguration behålls för befintlig containerpaketering.

Backendens valfria S3-stöd och `boto3` finns kvar. Tabellen ovan beskriver fortfarande backendens möjligheter; S3 i Compose kräver att bucket, region och autentisering åter konfigureras uttryckligen för både API och worker. Ingen privat `.env` ändras. [Beslut](decisions.md#rensad-standardkonfiguration), [beroenden](dependencies.md#standardpaketering-d-113), [verifiering](verification.md#d-113--rensad-standardkonfiguration).

API och separat worker läser `bim-main/.env` vid start. Processmiljön har företräde; `.env` fyller endast värden som saknas. Ändrad `.env` kräver omstart av berörda processer. AI-chatt kräver `OPENAI_API_KEY`; något lägesval finns inte efter D-137. `GET /api/v1/capabilities` beskriver funktionerna men bevisar inte fungerande leverantörsanrop. Se [D-069:s körstatus](verification.md#d-069--ai-läge-från-konfiguration-22-oktober-2026).

Inga legacy LlamaParse-/embeddingnycklar behövs för den nya lokala indexeringen. PyMuPDF extraherar text per verklig sida; skannade sidor utan text märks och får inte uppfunnen text. D-090 aktiverar lokal OCR på helt textsaknade sidor när språkdata finns; se [installation och gränser](ocr.md).

## Containerpaketering

```sh
cd bim-main
docker compose up --build
```

Compose beskriver PostgreSQL 16, API och separat worker med databas-/filvolymer. API exponeras på lokal port 8000; en egen TLS/proxy behövs vid extern drift. Worker har 4 GB minnesgräns och två CPU. Sätt egna produktionsvärden via servermiljön. En enstaka Railway-service behöver ansluten PostgreSQL, beständigt bloblager och workerprocess; `railway.toml` ensam skapar inte detta.

Docker-daemon var inte igång under implementationens verifiering. Containerbygget och Compose-start har därför **inte körverifierats**. Lokal PostgreSQL, API, worker och frontend har körts separat; se [protokollet](verification.md).

## Backup, återställning och legacyimport

### Uppgradering till schema 2

D-066 kräver uttrycklig uppgradering för en befintlig schema-1-installation. Ny databas får schema 2. Kör med installationens befintliga `DATABASE_URL` och `PERSIST_DIR`; stoppa API och workers före uppgraderingen. Skriv aldrig över `.env`. Från `bim-main/backend`:

```sh
.venv/bin/python -m workspace.cli.maintenance backup /ny/saker/plats/fore-schema2.zip
.venv/bin/python -m workspace.cli.maintenance restore /ny/saker/plats/fore-schema2.zip --root /ny/tom/provaterstallning
.venv/bin/python -m workspace.cli.maintenance upgrade
```

Restore uppgraderar gamla backuper endast i det nya målet. Kontrollera kopian före uppgradering av originaldatabasen och starta sedan API/worker med samma profil. Uppgraderingen är additiv: anteckningsbaslinjer och kända modellgenerationer bevaras, äldre förlorad historik förblir okänd. En gammal server ska inte fortsätta skriva efter övergången. D-060:s `clear_demo_workspace.py --apply` är ett schema-1-engångsverktyg och vägrar schema 2 för att skydda revisionshistoriken.

### Backup och import

Backup tar en konsistent databassnapshot och samlar alla refererade original/artefakter med SHA-256. Målfiler skrivs inte över.

```sh
cd bim-main/backend
.venv/bin/python -m workspace.cli.maintenance backup /ny/saker/plats/workspace.zip
.venv/bin/python -m workspace.cli.maintenance restore /ny/saker/plats/workspace.zip --root /ny/tom/aterstallning
```

Återställning kräver tom databas och ny tom rot. `--database-url` väljer separat tom mål-PostgreSQL; utelämnat ger ny SQLite. Produktionsåtkomstdata ska hanteras i servermiljö. Skrivstopp behövs för slutlig övergång, trots att backupens databasläsning är konsistent.

### Återställning och chattomstart, D-105

Restore skriver SQLite till `<--root>/workspace/workspace.core.db`. Starta vanlig app med samma rot. Ange tom `DATABASE_URL` uttryckligen för SQLite så att en befintlig `.env` inte väljer en annan databas. Från `bim-main/backend`:

```sh
PERSIST_DIR=/ny/tom/aterstallning DATABASE_URL='' .venv/bin/python -m uvicorn workspace.app.main:app --host 127.0.0.1 --port 8000
```

För explicit återställd PostgreSQL måste startens `DATABASE_URL` vara samma mål-URL. Restore utan `--database-url` ignorerar processens URL för att skydda källdatabasen. Äldre återställningar i `<root>/restored.db` flyttas inte: starta dem med uttrycklig SQLite-URL till den filen och samma `PERSIST_DIR`, eller skapa backup därifrån och återställ till en ny tom rot. Originalet ska bevaras tills kopian kontrollerats.

Stoppa äldre API-processer vid uppgradering. Gamla leaselösa `streaming`-poster markeras avbrutna vid start. Nya strömmar har 300-sekunders lease; andra levande API-processers strömmar avbryts inte av omstart. Utgångna strömmar återhämtas vid nästa start, historikläsning eller identiskt anrop. I chatten kan **Avbryt och försök igen** användas omedelbart efter omladdning. **Försök igen** bevarar gammalt svar och utkast men gör en ny sökning; det återupptar inte en avbruten AI-generering. [Kontrakt](data-and-api.md#avbruten-chatt-och-återförsök-d-105), [körbevis](verification.md#d-105--återställning-och-chattomstart).

### Legacyimport

Legacyimport är ett separat uttryckligt kommando. Standard gör endast inventering; `--apply` kopierar till nya arbetsytan, sparar gammalt ID → ny version och köar ny indexering. Ursprunglig databas öppnas read-only, gamla embeddings återanvänds inte, saknade filer redovisas. Tidigare överskrivna revisioner och datum kan inte återskapas.

```sh
cd bim-main/backend
.venv/bin/python -m workspace.cli.legacy_import --database /gammal/ffu.db --files /gammal/data
.venv/bin/python -m workspace.cli.legacy_import --database /gammal/ffu.db --files /gammal/data --building BEFINTLIGT_BYGGNADS_ID --apply
```

Gör backup och provåterställning först, kontrollera inventeringen och stoppa gamla skrivningar före slutimport. Implementationens tester använder egna syntetiska filer; befintlig `ffu.db` och privata PDF:er har inte migrerats automatiskt.

## Verifiering

### Semantiskt IFC-index för befintliga modeller, D-083

Nya IFC-importer får ett separat strukturerat produktindex. Befintliga generationer ändras inte automatiskt. Kör först inventering från `bim-main/backend` med rätt installationsmiljö (`DATABASE_URL`/`PERSIST_DIR`); `.env` fyller bara saknade värden:

```sh
.venv/bin/python -m workspace.cli.index_models --building BYGGNADS_ID
.venv/bin/python -m workspace.cli.index_models --building BYGGNADS_ID --apply
```

`--version VERSION_ID` kan upprepas för exakta äldre revisioner. Utan urvalsflaggor avses aktuella versioner i oarkiverade modeller. Utan `--apply` sker endast inventering. Verktyget kräver befintligt schema 2, verifierar originalets och återanvänd mesh-artefakts SHA-256, läser IFC-semantik och publicerar en ny generation utan ny triangulering. Gamla generationer/källor och original bevaras. Köad/pågående konvertering hoppas över; ändrad generation eller jobbpekare under extraktionen förhindrar publicering. Modeller med aktuell grafkapabilitet hoppas över; äldre semantiska index uppgraderas enligt D-161.

Publicering är atomisk per modellversion, inte för hela batchen. Om en senare fil felar finns tidigare lyckade generationer kvar. Kontrollera JSON-resultatet och kör om berörda återstående versioner. IFC utan användbar geometri kan fortfarande inte nyimporteras genom den befintliga mesh-konverteraren; semantiskt index ändrar inte dess importkrav. Äldre manifest får fortsatt `manifest-only` och ofullständig beräkningsstatus tills de indexerats. Ingen sådan driftomindexering ingår i kodändringens isolerade testkörningar.

### Testkommandon

Frontendens enhetstester ligger efter D-120 i `src/workspace/tests/`, med visartester i `tests/viewports/` under samma mapp. Vitests befintliga `src/**/*.test.ts` hittar dem fortsatt; `npm test` är oförändrat. Riktat exempel från frontend: `npm test -- src/workspace/tests/viewports/pdf.test.ts`. Det testets lokala PDF-worker är relativ till testfilens nya plats; produktionsworkern paketeras fortsatt av `viewports/pdf.ts`. [Mappkarta](frontend.md#mappstruktur-d-120).

```sh
cd bim-main/backend
.venv/bin/python -m pytest -q tests
```

För PostgreSQL: sätt `WORKSPACE_TEST_DATABASE_URL` till en separat databas vars namn slutar `_test`. Testerna raderar och återskapar endast de nya workspace-tabellerna där. Använd aldrig driftens databas.

```sh
cd bim-main/frontend
npm run typecheck
npm test
npm run build
npm run test:e2e
```

Playwright kräver startad ny backend med worker och frontend. `WORKSPACE_E2E_URL` ändrar klientadress. På macOS används installerad Google Chrome; annars Playwrights Chromium eller `PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH`. Testerna skapar egna byggnader i den anslutna arbetsytan; kör mot särskild testinstallation. Valda flöden dokumenteras i [verifieringsprotokollet](verification.md).

## Verkliga utvecklingsdata

[bim-data/README.md](../bim-data/README.md) innehåller hämtnings-/valideringskommandon, miljöversioner och källguider enligt D-053. Datakitet är separat från appens runtime och databas. Validatorn ger avsiktligt exitkod 1 vid det kända parserfelet i Dental Clinic MEP; läs rapporten och kör övriga steg separat. Återkörning med download_data.py --offline verifierar lokala hashes och hämtar inget. Ny källversion ska få separat körningsrot, inte skriva över gamla original.

Börja appprov med Duplex/DigitalHub och Ekerö-PDF. Sixty5 arc/plumbing/ventilation överskrider standardgränsen 100 MB och behöver särskilt isolerat konfigurations-/resursprov; Dental Clinics stora MEP-fil är dessutom parserblockerad. [A/B-protokollet](../bim-data/docs/ab-test.md) håller frågor/facit skilda och beskriver framtida jämförelse mot förbättrad BIM-sökning. Ingen B-implementation eller appimport ingick i dataleveransen.

## Lokal profil med verkliga underlag, D-060

Vanlig migrering skapar numera inga byggnader. Skapa en egen byggnad i appen; endast uttryckliga testfixturer använder Database.migrate(seed_demo=True). Ny legacyimport ska ange befintligt byggnads-ID via --building. Den rensade lokala dataprofilen startas med `sh bim-data/scripts/start_workspace.sh` från projektroten: befintlig PostgreSQL på 55432, API 8000, dev-endpoints av, en worker, 512 MiB uppladdning och 1 800 sekunders konverteringsgräns. Under massimport hjälpte två tillfälliga extra workers till; profilen använde då `sources` utan ändrad `.env`. [Användarguide och status](../bim-data/docs/browser-guide.md).

Historiskt tog D-069 bort startscriptets hårdkodade AI-läge och aktiverade AI i lokal konfiguration. D-137 ersätter därefter hela lägesvalet: AI används alltid med befintlig nyckel; `WORKSPACE_AI_MODE=sources` kan inte stänga av anrop. Starta om API/worker efter uppdatering. [Aktuellt konfigurationskontrakt](#ai-alltid-aktiv-d-137), [historiskt körbevis D-069](verification.md#d-069--ai-läge-från-konfiguration-22-oktober-2026).

## Isolerat ärendechattprov, D-072

Det nya `tests/e2e/issue-chat-live.spec.ts` skapar syntetiska dokument, ärenden och historik. Kör det mot separat SQLite-rot, aldrig den vanliga dataprofilen. Exempel från `bim-main/backend`:

```sh
PERSIST_DIR=/private/tmp/bim-issue-test DATABASE_URL=sqlite:////private/tmp/bim-issue-test.sqlite SITE_PASSWORD='' WORKSPACE_RUN_WORKER=1 WORKSPACE_ENABLE_DEV_ENDPOINTS=1 .venv/bin/python -m uvicorn workspace.app.main:app --host 127.0.0.1 --port 8014
```

Bygg frontend först. Från frontend: `WORKSPACE_E2E_URL=http://127.0.0.1:8014 npx playwright test tests/e2e/issue-chat-live.spec.ts`. Listvägen anropar ingen AI, även i openai-läge. Backendens `tests/test_issue_chat.py` provar providerfel med fake-klient. PostgreSQL-fullsvit kräver fortsatt separat databas med namn som slutar `_test`; testfixturerna raderar dess workspace-tabeller. [Körresultat](verification.md#d-072--ärendechatt-och-källkontroll-22-oktober-2026).

## Läsande prov mot verklig dataprofil, D-076

Med originalen och de 13 importerade DigitalHub-/Dental Clinic-/Sixty5-modellerna tillgängliga, kör från projektroten:

```sh
bim-main/backend/.venv/bin/python bim-data/scripts/verify_chat_real_models.py --output /private/tmp/chat-real-models.json
```

Provet jämför originalhash, konverterade GUID/typer och vånings-GUID samt 26 sökfrågor och sex urvalsgränser. Det skapar inga dialoger/ärenden och använder ingen extern AI. `--base-url` ändrar lokal API-adress, standard `http://127.0.0.1:8000`.

Det särskilda browserprovet läser en redan sparad D076-dörrdialog och blockerar skrivande API-anrop. Från frontend:

```sh
WORKSPACE_REAL_E2E=1 WORKSPACE_E2E_URL=http://127.0.0.1:8000 npx playwright test tests/e2e/real-model-evidence.spec.ts
```

Det hoppas över utan opt-in och kräver den lokala importen samt provdialogen; det ersätter inte isolerade tester och ska inte blandas med den skrivande browser-sviten ovan. [Omfattning, resultat och begränsningar](real-buildings-verification.md).

## Prov av planritningens sidkoppling, D-084

Ingen ny schemamigrering krävs från schema 2. Kör backend `.venv/bin/python -m pytest -q tests/test_plan_pages.py` och frontendens vanliga typkontroll/test/bygge. `tests/e2e/plan-pages.spec.ts` skapar syntetiska byggnader och PDF-revisioner; kör endast mot isolerad backend med worker och SDK-dubbel för AI-anrop. Vite kan använda BACKEND_URL för separat testport; WORKSPACE_E2E_URL väljer frontend. [Körstatus](verification.md#d-084--säker-sidkoppling-för-planritningar).

## Åtgärdade underlagsluckor, D-090–D-092

Installera/verifiera språkdata enligt [OCR-guiden](ocr.md). Den vanliga lokala profilen tar därefter `TESSDATA_PREFIX` från runtime-katalogen om ingen extern variabel satts. Starta om API/worker; befintliga PDF-index kräver omindexering.

```sh
bim-main/backend/.venv/bin/python bim-data/scripts/setup_ocr.py --offline
bim-main/backend/.venv/bin/python bim-data/scripts/recover_dental_mep.py --download --convert
bim-main/backend/.venv/bin/python bim-data/scripts/apply_data_gaps.py --apply
bim-main/backend/.venv/bin/python bim-data/scripts/apply_data_gaps.py
```

Ta databasbackup först. Apply-scriptet gäller den befintliga lokala importprofilen, kontrollerar originalhashar, bevarar äldre generationer och återanvänder registrerade jobb/modellhashar. Utan `--apply` läser det status och uppdaterar lokal rapport. Dental-exporter får egna modellidentiteter; korrupta IFC-Bench MEP förblir bevarad och underkänd. Scriptet godkänner inga förslag.

Kollisioner/rör startas i Granska underlag, eller via `analysis-jobs` med `type:model-analysis`. Samma worker, lease/cancel och `WORKSPACE_JOB_TIMEOUT_SECONDS` gäller. Stora modeller kan ge ofullständig täckning eller timeout; använd rapportens räknare. [Användning](model-analysis.md), [verifieringsresultat](verification.md#d-090d-092--ocr-dental-och-modellanalys).

DigitalHubs fyra aktuella modellrevisioner omindexerades enligt D-093 den 23 oktober 2026. [Generationer och kontroll](verification.md#d-093--digitalhub-index). Övriga äldre modellindex ändrades inte. Ladda om arbetsytan för att hämta nya generationspekare; sparade historiska källor fortsätter öppna sin tidigare generation.

D-095 utökar D-093:s driftaktivering till samtliga 29 aktuella modeller och sex PDF-källor den 23 oktober 2026. Alla aktuella importerade underlag har nu index; framtida importer använder samma flöden. [Körbevis och kvarvarande egenskapsvarningar](verification.md#d-095--index-för-alla-aktiva-underlag). Omladdning hämtar de nya generationspekarna; gamla sparade källor behåller sina tidigare generationer.


## Rapportanalys i delar, D-106

Ingen migration eller ny miljövariabel. Starta om API/worker för ny kod. Befintlig ANALYSIS_MODEL/CHAT_MODEL-konfiguration används. Varje rapportjobb granskar all indexerad text i upp till tre samtidiga anrop; längre underlag använder fler anrop och kostar mer. Ett fel stoppar nya delar och slutpublicering. Retry kör hela det frysta urvalet igen; redan avslutade delar återanvänds inte.

Riktad verifiering: backend `tests/test_intelligence.py tests/test_report_coverage.py`; frontend `ReportAnalysisResults.test.ts` och `tests/e2e/report-analysis.spec.ts`. [Körstatus](verification.md#d-106--hela-rapporter-i-delar).
