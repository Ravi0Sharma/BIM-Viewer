# Repoinventering och appgräns, D-119

Status 23 oktober 2026: källkod, startkommandon, importer och dokument har granskats statiskt; fyra äldre backendfiler och den isolerade frontendgruppen har därefter raderats från arbetskopian. [Backendinventering](backend-audit.md), [frontendinventering](frontend-audit.md), [beslut](decisions.md#en-aktiv-app-och-bevarad-historik) och [körkontroller](verification.md) kompletterar kartan. Kodnärvaro och statisk sökning bevisar inte lyckad driftsättning. Äldre beslut och planer är historik; deras dåtida ”befintligt beteende” är inte dagens startväg.

## Nuvarande start och runtime

D-130/D-131 organiserar hela backend i API, dokument, modeller, problem, retrieval, chatt, analys och jobb. `workspace.app.main:app`, auth/status och appens livscykel ligger kvar; worker-CLI delegerar till jobs.runner. [Aktuell backendkarta](backend.md#ansvarsfördelning-d-131); HTTP-/lagringskontrakt och driftkommandon består, interna modulimporter följer nya ägare.

D-120 organiserar den aktiva frontendens `workspace` i `components`, `tests`, `styles` och `utils`. Startpunkten `App.tsx`, API/typer och funktionsgruppen `viewports` ligger kvar. [Aktuell filkarta och importrelationer](frontend.md#mappstruktur-d-120). Detta är flyttar av aktiv kod, separata från D-119:s borttagna äldre filer nedan.

```mermaid
flowchart LR
  Browser[Webbläsare] --> Entry[frontend/index.html → src/main.tsx]
  Entry --> UI[workspace/App.tsx]
  UI -->|/api/v1 och /auth| API[workspace.app.main:app]
  Docker[Dockerfile / Compose / Railway] --> API
  Local[start-dev.sh / bim-data start_workspace.sh] --> API
  API --> DB[(SQLite lokalt / PostgreSQL i Compose)]
  API --> Store[BlobStore / original och artefakter]
  API --> Jobs[Beständig jobbkö]
  Jobs --> Worker[workspace.worker]
  Worker --> DB
  Worker --> Store
  Worker --> PDF[PyMuPDF / OCR]
  Worker --> IFC[IfcOpenShell / modellindex]
  API -.->|valfritt openai-läge| OpenAI[OpenAI API]
  Worker -.->|valfri AI-analys| OpenAI
  API -.->|valfri spårning| Langfuse[Langfuse]
  Worker -.->|valfri spårning| Langfuse
  Store -.->|valfritt konfigurerat objektlager| S3[S3]
  Import[workspace.legacy_import, uttryckligt CLI] -->|read-only inventering av gammal källa| Old[(Äldre ffu.db och PDF-original)]
  Import -->|--apply, nya kopior och indexjobb| DB
```

`bim-main/Dockerfile` bygger frontend, installerar `requirements-workspace-observability.txt` och kopierar endast `backend/workspace/` till serverbilden. Dess CMD kör `uvicorn workspace.app.main:app`. `compose.yaml` kör samma bild som API och `python -m workspace.cli.worker` separat; API-hälsokontrollen pekar efter D-119 på dess port 8000. `railway.toml` väljer Dockerfile och `/status`; den skapar inte själv databas, beständigt lager eller en worker. `start-dev.sh` startar datakitets workspace-script och Vite. Vite har utvecklingsproxy. Frontendens `index.html` laddar `src/main.tsx`, som importerar `WorkspaceApp`. Det finns ingen startreferens till äldre `backend/main.py` eller äldre Reactkomponenter i denna kedja.

## Följ ett anrop genom appen

Alla frontendnamn nedan ligger under `frontend/src/workspace`; backendnamn ligger under `backend/workspace`. [Frontendgranskningen](frontend-audit.md) äger klientens tillstånd, [backendgranskningen](backend-audit.md) äger bearbetning och säkerhetsgränser.

| Flöde | Från användare till lagring och tillbaka |
| --- | --- |
| Auth | `src/main.tsx: Root/check/login` → `/auth/session`, `/auth/login` → `main.auth_session/login/auth_token` → cookie → `Root` visar `WorkspaceApp`. `main.auth` kontrollerar efterföljande `/api/v1`-anrop. Ingen användartabell eller individuell byggnadsbehörighet. |
| Uppladdning | `components/Dialogs.tsx: UploadDialog.submit` → `api.uploadDocument/uploadModel` → `api.documents.create_document/create_model/create_version` → `upload_document` → `documents.versions.store_upload/add_version`. Klienten får HTTP 202, version och jobb-ID; `App` läser arbetsytan igen medan jobbet bearbetas. |
| Dokumentindex | `jobs.queue.claim` → `jobs.indexing.process_version` → `processing.run_bounded` → `documents.pdf_extract.extract_pdf` → PyMuPDF och eventuell lokal OCR → sidmetadata/chunks/ny `Generation` → publicerad aktuell version. `api.getWorkspace` → `api.buildings.workspace` visar status; `WorkspaceTabHost/PdfViewport` hämtar exakt versionsfil och sidmetadata. |
| Modellindex | Samma jobbkö → `models.conversion.convert_model` → IfcOpenShell, mesh och `models.index` → ny generation/manifest/artefakt. `ModelViewport` hämtar `api.documents.model_manifest/model_artifact`, laddar meshström och återger objekt i xeokit. `index_models.index_version` är separat explicit CLI för äldre index, inte automatisk startup. |
| Sökning | `components/ChatPanel.tsx` → `api.search` → `api.search.search_content` → `retrieval.scope.freeze_scope` och `retrieval.search.search/rank_frozen` och vid strukturerad fråga `retrieval.structured.execute` → resultat, fryst scope och täckning → källkort. Bibliotekets lokala filter är ett annat flöde. |
| Chatt/SSE | `ChatPanel.send/sendMessage` → `api.createConversation/streamMessage` → `api.chat.stream_message` → `chat.workflow.stream_message/generate` → fryst sökning, lokala utdrag eller OpenAI → sparade `Entity`-meddelanden → SSE `citations/token/error/done` → klientens strömparser och källknappar. `api.cancelMessage` avbryter serverstatus; ett nytt request-ID behövs för ett nytt försök. |
| Historik | `api.getMessages` → `api.chat.list_messages` återläser sparad chatt. Problem/annotationer sparar `history.record_revision`; `EvidenceDialog` → revisionsroute → `api.issues.entity_revision/revision_attachment_file` öppnar gammal snapshot och dåvarande bilagor, även efter ändrad/raderad head. Källklick behåller version och generation. |
| Backup/restore | Ingen frontendknapp eller HTTP-route. Operatörens `python -m workspace.cli.maintenance backup` → databassnapshot + `_referenced_blobs` + SHA-256 → zip. `restore` → kontroll av nytt tomt mål, referenser och hashar → ny DB/blobrot. Appen startas sedan uttryckligen mot samma mål; vanlig `Root`/arbetsytehämtning används efter återställning. |

## Inventeringsmatris

| Del | Status och roll | Beslut | Motiv/gräns |
| --- | --- | --- | --- |
| `bim-main/backend/workspace/` | Aktiv FastAPI, schema, jobb, PDF/IFC, sökning, chatt, observability, driftverktyg. | **behåll** | `legacy_import.py` är en aktiv, uttrycklig migreringsväg. |
| `bim-main/backend/tests/` | Isolerade workspaceprov, inklusive bevarad legacyimport. | **behåll** | Verifierar aktivt kontrakt enligt utvecklingsguiden. |
| `bim-main/frontend/src/main.tsx`, `workspace/`, `styles.css` | Aktiv Reactstart, UI, PDF/modellvyer och klientkontrakt. | **behåll** | Se frontendinventeringen för filvis importgräns. |
| Möjligen döda selektorer i aktiv `frontend/src/styles.css` | Samma stilfil laddas av `index.html`; enskilda regler kan vara historiska. | **utred** | Ingen automatisk selektorrensning. Kräver faktisk användnings- och visuell kontroll. |
| `bim-main/frontend/tests/`, `package.json`, låsfil, Vite/Playwright/Vitest-konfiguration | Verifierings- och byggkedja för aktiv app. | **behåll** | Ingen generell test- eller verktygsrensning. |
| `bim-main/frontend/public/` | Lokal fontlicens för den paketerade frontendresursen. | **behåll** | Följer med bygget. |
| `bim-main/Dockerfile`, `compose.yaml`, `railway.toml`, `.env.example` | Aktiv paketering respektive exempelkonfiguration. | **behåll** | Privat `.env` är inte rensningsmål; faktisk containerdrift måste provas separat. |
| `bim-main/backend/main.py`, `embed_date_metadata.py`, `ref_patterns.json`, `requirements.txt` | Äldre dokumentapp, visionverktyg, referensregler och opinnade beroenden. | **ta bort — genomfört, 4 filer** | Inte importerade av workspace/startkedjan. Journal nedan; originalkod i Git `6774ec8`. |
| `bim-main/frontend/src/components/` och äldre `api.ts`, `types.ts`, `documentMeta.ts`, `utils/` | Frånkopplat äldre dokumentgränssnitt. | **ta bort — genomfört, 15 filer** | [Filvis journal](frontend-audit.md); aktiv start och tester saknade importer. |
| `bim-data/scripts/` | Käll-/hash-/valideringsverktyg, lokal start/import, OCR, samordning och riktiga modellprov; vissa importerar `workspace`. | **behåll** | Självständiga verktyg. Skrivande körningar följer respektive guide. |
| `bim-data/experiments/fragments/` | Självständigt Fragments-prov med eget paket; D-108:s jämförelse. | **behåll** | Verifieringsunderlag, inte produktionsvisare. |
| `bim-data/raw/`, `processed/`, `reports/`, manifest och källguider | Original, härledda underlag, körbevis och facit. | **behåll** | Proveniensregler; inga dataset ändras av rensningen. |
| `bim-data/research/`, `sources.json`, `ATTRIBUTION.md`, `requirements-data.txt` | Forskningsunderlag, proveniens/rättigheter och separat datamiljö. | **behåll** | Självständigt underlag, inte appens runtimekrav. |
| `start-dev.sh`, `AGENTS.md`, `AGENT_BIM_DATA.md`, `skills folder/` | Lokal start, arbetsregler och datakitets regler. | **behåll** | `start-dev.sh` ingår i aktiv utvecklingsstart. |
| `docs/`, `req.md`, `IMPLEMENTATION_PLAN.md`, `DESIGN.md`, rotens `README.md` | Aktuella guider samt historiska krav, planer och designreferenser. | **behåll** | Historik märks som historik; kodens nuvarande beteende skiljs ut. |

`bim-data/scripts/viewer_benchmark_api.py`, `recover_dental_mep.py` och `clear_demo_workspace.py` importerar `workspace` direkt. `start_workspace.sh` kör `workspace.app.main:app`. Experimentets Fragments-paket är en egen undersökningsmiljö. Deras självständiga roller är skäl att inte rensa dem via appens importgraf. Inga original, dolda miljöfiler eller dataset har ändrats av denna dokumentinventering.

## Raderingsjournal: äldre backend

Journalen avser borttagning av **appkällkod**, inte migrering eller radering av användardata. Fyra backendfiler ovan är raderade ur arbetskopian efter granskning; originalkoden finns i Git vid `6774ec8`. [historiska beslut D-001–D-004](decisions.md) beskriver dåtidens beteende. Git-historiken är källan om implementationen behöver läsas igen.

| Fil eller funktion | Syfte och tidigare beteende | Varför bort från aktiv kod | Återimplementation vid behov |
| --- | --- | --- | --- |
| `backend/main.py`: `init_db`, `rebuild_fts`, `upload`, `process`, `extract_pages`, `embed_batch`, `extract_and_chunk`, `embed_all`, `write_index` | FFU-dokumentapp. Filnamnsbaserad SQLite-lagring, chunkar, FTS och embeddings; uppladdning och omindexering kunde ersätta en dokuments gamla sökindex. | `workspace` har egna oföränderliga original, versioner, generationer och kö. Ingen aktiv import eller startväg använder gamla appen. | Utgå från `workspace.service`, `db`, `processing` och `worker`. Lägg ny funktion i versionsbundna kontrakt; kopiera inte filnamnsidentitet eller gamla tabeller. |
| `backend/main.py`: `load_chunk_matrix`, `keyword_search`, `retrieve`, `build_messages`, `chat_stream` | Hybrid BM25/vektor med RRF, FFU-prompt och SSE-svar utan workspace:s byggnads-/revisionsidentitet. | Aktiv chatt söker i fryst workspaceurval och sparar källor/svar. Gammal retrieval återanvänds inte. | Implementera och verifiera mot `workspace.search`, `structured_search`, `chat_tools`, `main` och fryst scope. Framtida hybrid kräver eget generationskontrakt och kvalitetsprov. |
| `backend/main.py`: `list_documents`, `document_file`, `get_chunk`, `document_references`, `get_highlights`, `get_timeline` | Gamla dokument-/PDF-, referens-, highlight- och tidslinjeroutes med numeriska dokument-/chunk-ID:n. `_load_reference_patterns` läste `ref_patterns.json`; `_page_text`, `_normalize_for_match` och `_snap_to_corpus` stödde markering. | Aktiva routes ligger under `/api/v1` med versionsbundna källor. Den gamla referens- och tidslinjefunktionen har ingen full workspace-motsvarighet. | Definiera först revisionsbundna referenser/händelser och exakt PDF-sida i workspace:s schema/API; bygg därefter UI och kontrollerade textmarkeringar mot original. |
| `backend/main.py`: `auth_session`, `auth_login`, `status`, statisk frontend | Gemensamt lösenord, status och servering av äldre frontend. | `workspace.app.main` äger motsvarande aktiv start- och driftgräns. | Ändra aktivt `workspace.app.main` och dess prov. |
| `backend/embed_date_metadata.py`: `to_iso_date`, `render_pages`, `vision_extract`, `normalize`, `embed`, `verify`, `process`, `main` | Fristående FFU-verktyg: normaliserade datum, renderade och skickade PDF-sidor till visionmodell, normaliserade händelser, skrev `/FFU_ImportantDates` och `/FFU_DocumentDate` i en kopia och kunde kontrollera metadata. | Ingick inte i workspaceimport, produktionsbild eller aktivt datakontrakt. Manuell körning kunde göra externa AI-anrop och skapa nya PDF-filer. | Definiera först versionsbunden datum-/händelsekälla och granskningsflöde i workspace. Bevara original och mät fel mot riktiga dokument innan ny funktion införs. |
| `backend/ref_patterns.json` | Regler för gamla `/documents/{id}/references`; lästes bara av `backend/main.py`. | Ingen aktiv workspacekonsument. | Bygg ny explicit referensparser med testade käll- och versionskontrakt om funktionen efterfrågas. |
| `backend/requirements.txt` | Opinnad installation för gamla FastAPI/LlamaParse/NumPy/pypdf/embeddingvägen. | Docker och aktuell installation använder `requirements-workspace*.txt`; gammal kravfil vilseleder om runtime. | Ange nya behov i låst workspacekravfil, motivera beroendet och verifiera bygg/test. |

`workspace.cli.legacy_import` öppnar den äldre SQLite-källan read-only, inventerar tillgängliga PDF-original och kopierar verifierade byte med ny versionsidentitet endast med `--apply`. Den läser inte gammal `main.py`, dess embeddings eller `ref_patterns.json`. Det är skälet att migreringsvägen bevaras oberoende av äldre appkällkod. Överskrivna historiska revisioner kan inte återskapas av importen.

Återbyggnadsdetaljer: gamla `retrieve` kombinerade L2-normaliserade OpenAI-vektorer med SQLite FTS5/BM25 genom RRF, med dokumenturval och toppträffar. `get_highlights` bad en modell välja högst tre ordagranna textspann och kontrollerade dem mot sidans text innan klientens DOM-markering. Dessa funktioner återinförs inte av rensningen.

`ref_patterns.json` var parserkonfiguration, inte dokument-/modelloriginal. Den innehöll version, dokumentnummermönster, `ref_types` med namn/regex/fångstgrupp/prioritet/exempel, elementprefix och en tom lista undertryckningsregler. Den gamla API-läsaren använde bara `FORKLARING_SE`, `SE`, `ENL`, `DOC_NUMBER_FULL`, `DOC_SUFFIX_CODE` och `STANDARD` för ritnings-/standardhänvisningar. Övriga regler gällde bland annat element, dörrar, ytskikt, produkter, färg, sprinkler, rum, rör, system, armering och stål; ingen annan konsument hittades i repot.

Datumverktygets sex händelsetaggar var Beslut, Deadline, Start, Utredning, Anbud och Övrigt. Det renderade PDF-sidor och bad visionmodellen lämna dokumentdatum samt `{tag, name, date, page}`; normalisering deduplicerade namn/datum. `embed` skrev en PDF-kopia med `/FFU_ImportantDates`, `/FFU_DocumentDate`, `/FFU_DateCount` och `/FFU_TaggedBy`, utan att ändra originalets CreationDate. `/timeline` läste kopiorna och deduplicerade händelser över dokument. Exakt gammal implementation kan läsas utan återställning i arbetskopian med exempelvis `git show 6774ec8:bim-main/backend/embed_date_metadata.py`.

## Ändrade filer i D-119

De 19 raderade appfilerna finns i backendjournalen ovan och den filvisa frontendjournalen. Utöver dem ändrades:

| Grupp | Filer och ändring |
| --- | --- |
| Start/bygg | `bim-main/compose.yaml`: API-hälsa på 8000. `bim-main/frontend/vite.config.js`: oanvänd gammal `/api`-rewrite bort. `bim-main/backend/requirements-workspace.txt`: endast inledande kommentar uppdaterad, paketlistan oförändrad. |
| Befintliga browserprov | `frontend/tests/e2e/evidence-live.spec.ts`, `issue-chat-live.spec.ts`: öppna källgrupper säkert före klick, även efter reload. Inga nya tester eller appfunktioner. |
| Nya granskningar | `docs/repo-audit.md`, `backend-audit.md`, `frontend-audit.md`: flöden, säkerhetsfynd, kandidater och återbyggnadsjournal. |
| Uppdaterade guider | Rotens `README.md`, `IMPLEMENTATION_PLAN.md`; `docs/README.md`, `architecture.md`, `backend.md`, `frontend.md`, `data-and-api.md`, `dependencies.md`, `development.md`, `gotchas.md`, `decisions.md`, `traceability.md`, `verification.md`. |
| Historiska referenser | `docs/bim-rag-analysis.md` och den redan påbörjade `bim-query-graphrag-plan.md`: äldre kod anges som historik och länkar till raderingsjournalen. Planerna införs inte genom rensningen. |

Under arbetet tillkom en separat, parallell mappflytt enligt D-120. Dess 33 flyttar av aktiv frontendkod är **inte raderad gammal appkod**. De bevarades och senaste strukturen fick typkontroll, 74 enhetstester, bygge och sex isolerade browserprov i D-119:s slutkontroll. Befintlig env-/Langfuse-/D-118-diff bevarades; den tidigare borttagningen av `.env.workspace.example` tillhör D-117. [Exakta prov, avbrott, omprov och bevarandekontroller](verification.md#d-119--repogranskning-och-en-appversion).

## Gränser för bevis

Statiska importsökningar och konfiguration visar vald kodväg. Testresultat, containerbygge, lokal processstart och kvarvarande risker hör till [verifieringen](verification.md). D-118:s GraphRAG-etapper och andra planfiler är inte införda genom rensningen. Denna karta ger inget produktionsgodkännande för extern AI, S3, Railway eller kunddata.
