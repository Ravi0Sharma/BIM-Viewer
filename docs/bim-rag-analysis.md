# BIM-RAG med OpenAI: källbelagd analys

Datum: 22 oktober 2026. Status: **analys och preliminära rekommendationer**, inte beställd implementation eller godkända acceptanstester. Utgår från [kraven](../req.md), [implementationsplanen](../IMPLEMENTATION_PLAN.md#sökning-och-ai) och koden som lästes denna dag. Beslutsspår: **D-038** i [beslutsloggen](decisions.md).

Senare ändring samma dag: D-059 inför lexikal sökning i konverterade modellmanifest, typade modellcitationer och val av aktiv flik/öppna flikar/hela projektinnehållet. K02/K06 nedan beskriver läget före den ändringen; aktuell funktion finns i [backendguiden](backend.md#sökning-och-chatt). Hybridindex, separat fullständig IFC-semantik och A/B-variant B är fortsatt inte levererade av denna grundkoppling.

Ny planeringsgranskning samma dag: användaren prioriterar **BIM-objekt, anteckningar och hur informationen utvecklats**, tillsammans med PDF-ritningar och viktiga filer. [Byggplanen nedan](#byggplan-för-objekt-anteckningar-och-utveckling) preciserar detta med reviewer, planner och builder. D-061–D-063 är förslag; ingen sökfunktion implementeras genom denna uppdatering.

**Senare implementation samma dag:** B0–B1 är genomförda enligt D-066–D-068. Schema 2 bevarar problem-/annotationsrevisioner och modellgenerationer; gemensam sökning ger lexikala dokument-/modell-/anteckningskällor med objekturval och skrivskyddad källöppning. [Backend](backend.md), [API](data-and-api.md) och [körbevis](verification.md#d-066d-068--b0b1-22-oktober-2026) beskriver aktuellt beteende. Full IFC-semantik, revisionsdiff, OCR/bilageindex och hybrid återstår i B2–B5. Historiska K-påståenden nedan anger läget före respektive implementation.

Syftet är att kunna pröva varje påstående mot dess källa och våra krav. **A** = observation i artikeln; **F** = officiellt dokumenterat faktum; **K** = observerad lokal kod; **P** = vår rekommendation. Kod har lästs, inte körverifierats. Länkar med `#L` anger rad vid granskningen; funktionsnamnen är stöd om filerna ändras.

## Bedömning

**P01 — Börja med hybrid-RAG för dokument och IFC-objekt, med källor bundna till exakta versioner.** Det utvecklar planens befintliga sökinriktning och adresserar dokumentchatt, versionskällor och platskoppling i kraven. En generell LLM-genererad graf är ett senare möjligt tillägg. Detta är vår föreslagna prioritering, inte en uppmätt kvalitetsförbättring. Underlag: [planens sökning och AI](../IMPLEMENTATION_PLAN.md#sökning-och-ai), [krav §2–4](../req.md) och K02–K06 nedan.

## Vad artikeln faktiskt visar

Granskad källa: Ion Stefanaches [Local Multimodal GraphRAG …][article]. Observationerna gäller främst artikelns visade `app.py`-varianter; exemplen har inte körts här.

| ID | Påstående och källbelägg | Relevans för oss |
| --- | --- | --- |
| A01 | Exemplet använder en BIM-standard i PDF, LlamaParse, textembeddings och `PropertyGraphIndex`. Se `pipeline_total_local_ingestion` i [artikeln][article]. | Idéunderlag för dokumentfrågor; inget belägg för IFC-sökning. |
| A02 | Sidtext får metadata för fil, sida och bildprefix. Figurer hämtas med `get_images`; frågeresultat kopplas till bildfiler via sidmetadata. Se [artikeln][article], samma pipeline och `hybrid_local_graph_query`. | Återanvänd principen om spårbara figurer. Bildkoppling i detta exempel bevisar inte bildvektorsökning. |
| A03 | `DynamicLLMPathExtractor` extraherar relationer ur dokumenttext. Se [artikeln][article]. | Kräver egen kontroll av relationernas källstöd. |
| A04 | Kodexemplen kräver `LLAMA_CLOUD_API_KEY` och skickar PDF till LlamaParse. Se [artikeln][article]. | Upplägget är inte helt lokalt, trots lokala språk- och embeddingmodeller. |
| A05 | HF-varianten sparar parserresultat i `cache_document.json` och återläser det. Se [artikeln][article]. | Cacheprincip användbar; vår cache måste även särskilja filversion och parserkonfiguration. |

## Officiella fakta som styr upplägget

| ID | Påstående | Källa |
| --- | --- | --- |
| F01 | OpenAI:s embeddings-API tar text och returnerar vektorer. `text-embedding-3-small` ger normalt 1536 dimensioner; `text-embedding-3-large` normalt 3072. Parametern `dimensions` kan minska dimensionen. | [OpenAI Docs: How to get embeddings][embeddings]. |
| F02 | OpenAI:s exempel för semantisk textsökning bäddar in frågan med samma modell som dokumenten och rangordnar med cosinuslikhet. | [OpenAI Docs: Text search using embeddings][text-search]. |
| F03 | IfcOpenShell visar hur egenskaper/kvantiteter, typ och rumslig behållare läses från IFC, bland annat med `get_psets`, `get_type` och `get_container`. | [IfcOpenShell: Code examples][ifc-examples]. |
| F04 | IfcOpenShell har hjälpfunktioner för system, portar och anslutna element, bland annat `get_element_systems`, `get_ports` och `get_connected_to`. | [IfcOpenShell: util.system][ifc-system]. |

**Avgränsning:** F03–F04 visar bibliotekets möjligheter. De bevisar inte att våra IFC-filer innehåller kompletta system, rum eller anslutningar. Sådan kvalitet måste kontrolleras enligt [T05](traceability.md#föreslagen-verifiering). F01–F02 beskriver textsökning; de är inte belägg för geometrisk förståelse eller korrekt felplacering.

## Nuvarande implementation och konkreta gap

Detta är en historisk kodinventering från före D-059/D-083/D-119. Den äldre dokumentbackendens kod har raderats ur arbetskopian och kan läsas i Git vid `6774ec8`; aktiv app är `workspace` enligt [repokartan](repo-audit.md). K02–K06 nedan beskriver dåtidens workspace och har ändrats av senare beslut; använd [backendguiden](backend.md) för aktuellt beteende. Faktisk extern drift har inte kontrollerats.

| ID | Observerad kod | Slutsats för nästa ändring |
| --- | --- | --- |
| K01 | Äldre `embed_batch` anropar OpenAI; `retrieve` kombinerar vektorer och BM25 med RRF. [historiska funktioner](repo-audit.md#raderingsjournal-äldre-backend). | Återanvänd principen. Importera inte hela den äldre appmodulen för att få sökhjälpare; dess dåvarande lagringsinitiering kan kopiera seedfiler och öppnar databas vid import. |
| K02 | Workspace `retrieve` räknar ordträffar, väljer aktuella dokumentversioner om inget urval skickas och validerar versionernas byggnad. Modeller utesluts. [service.py: retrieve](../bim-main/backend/workspace/retrieval/search.py). | Vektorsökning och modellobjektsökning saknas i denna sökväg. |
| K03 | Workspace `Chunk` har text, sida, version och generation men inget embeddingfält. `Generation` har ett konfigurationsfält. [db.py: Generation/Chunk](../bim-main/backend/workspace/core/db.py#L71). | Embeddinglagring och validerad modell-/dimensionsidentitet behöver tillkomma. |
| K04 | IFC-konvertering läser bland annat GlobalId, namn, typ, våningskoppling och egenskaper till modellartefakten. Modellgrenen publicerar däremot `pages, chunks = [], []`. [model_conversion.py: convert_model](../bim-main/backend/workspace/models/conversion.py), [worker.py: process_version](../bim-main/backend/workspace/cli/worker.py#L113). | Viewerdata finns som grund, men inga sökbara IFC-objektposter skapas av importjobbet. Konverteraren hoppar även över produkter utan representation; sökextraktion bör därför utgå från IFC-semantik separat. |
| K05 | Chattflödet anropar `D.retrieve` före OpenAI. Det sparar citations, versions-/generationsurval och meddelanden. `WORKSPACE_AI_MODE=openai` styr svarsgenerering. [main.py: stream_message](../bim-main/backend/workspace/app/main.py#L540). | OpenAI-läge aktiverar inte embeddings. Bevara befintlig versionsbindning när sökningen utökas. |
| K06 | `Source` kräver dokument, version och sida. `validate_sources` kräver en dokumentversion, medan `validate_location` kan kontrollera modellversion och objekt. [schemas.py: Source](../bim-main/backend/workspace/core/schemas.py#L33), [service.py: validate_sources/validate_location](../bim-main/backend/workspace/core/references.py). | Modellplats och modellkälla är olika kontrakt. En särskild modellcitation behövs; hitta inte på PDF-sidor för IFC-objekt. |
| K07 | PDF-extraktionen använder sidans textlager och markerar sidor utan text som `no-text`. Ingen OCR-körning finns i funktionen. [worker.py: extract_pdf](../bim-main/backend/workspace/cli/worker.py#L78). | Skannade ritningar kan inte få sökbar text enbart genom detta flöde. |
| K08 | `analyze_report` har valfri OpenAI-analys med kontroll att föreslagna citat finns i källutdrag. Den begränsar indata till upp till 40 utdrag om högst 1800 tecken vardera. `process_analysis` skapar granskningsförslag med `placementStatus: unplaced`. [intelligence.py: analyze_report](../bim-main/backend/workspace/analysis/report.py), [worker.py: process_analysis](../bim-main/backend/workspace/cli/worker.py#L170). | Rapportanalys finns i kod. Full täckning av långa rapporter och automatisk platskoppling är inte belagda. |
| K09 | `drawing_definition` skapar ett schematiskt segmentförslag via valfri visionanalys eller lokalt vektorspår. Skala och höjd används för en preliminär modellförhandsvisning. [intelligence.py: drawing_definition](../bim-main/backend/workspace/analysis/drawing.py). | Modellförslag finns i kod. Det är ett annat flöde än embeddings; kvalitet mot verklig byggnad är inte verifierad här. |

Inventeringen kompletterar och delvis ersätter den äldre nulägesbeskrivningen för dessa områden. Den är ingen fullständig granskning av frontend, drift eller samtliga krav.

## Föreslagen datakedja

**P02 — Tre typer av underlag behöver olika behandling.** Förslaget bygger på K02–K09, F01–F04 och [kravens käll-/platskrav](../req.md).

| Underlag | Innehåll att göra sökbart | Identitet och data att behålla separat |
| --- | --- | --- |
| PDF/rapport | Textavsnitt, tabell med rubriker, enskild observation. Föreslaget första prov: 400–800 token per avsnitt, cirka 10–15 % överlappning där sammanhang kräver det. Överskrid inte sidgräns utan uttryckliga källspann. | `buildingId`, `documentId`, `versionId`, `indexGenerationId`, `chunkId`, fysisk sida, utdrag; källområde när det faktiskt extraherats. |
| IFC | En deterministisk text per objekt med namn, IFC-typ och tillgängliga egenskaper/våning/system. Stora egenskapsmängder kan delas under samma objektidentitet. | `modelVersionId`, `indexGenerationId`, `globalId`, originalegenskaper med enheter samt belagda relationskanter. Geometri förblir i modellartefakten. |
| Skannad ritning/figur | OCR-text och vid behov en separat bildtolkning. En bildbeskrivning kan textbäddas men ska märkas som tolkning. | Originalbild eller utsnitt, version, fysisk sida, område och extraktionsmetod. Behåll koppling tillbaka till originalet. |

Chunkstorlekarna är **provparametrar**, inte källbelagda optimum. Utvärdera dem på våra svenska frågor, tabeller och ritningar enligt E01–E06 nedan. Saknade IFC-egenskaper ska förbli saknade; en språkmodell ska inte fylla i dem som fakta.

Exempel på föreslagen IFC-söktext, **syntetiskt och inte hämtat ur en projektfil**:

```text
Objekt: Spillvattenledning SV-12
IFC-typ: IfcPipeSegment
Våning: Plan 2
System: Spillvatten
Material: PVC
Nominell diameter: 110 mm
```

**P03 — Börja med `text-embedding-3-small` och 1536 dimensioner som jämförelsebas.** Skälet är F01 och att modellen redan är standard i [äldre integrationen](repo-audit.md#raderingsjournal-äldre-backend). Ingen svensk BIM-kvalitet eller kostnadsbesparing är uppmätt. Bädda in fråga och innehåll med samma modell/inställningar enligt F02. Bind varje indexgeneration till modell, dimension, extraktions-/chunkningsversion och innehållshash; byt inte vektorrum i befintliga generationer. Detta utvecklar planens [versions- och generationsprincip](../IMPLEMENTATION_PLAN.md#datamodell-och-identiteter).

**P04 — Sök inom tillåten byggnad och frysta versioner före ranking.** Kombinera semantiska träffar med ord-/kodmatchning, exakta egenskapsfilter och därefter relevanta relationer. Föreslaget frågeflöde:

```text
Fråga + servervaliderat versionsurval
  → dokumentträffar + IFC-objektträffar + exakta filter
  → förena rankningar och hämta belagda relationer
  → OpenAI formulerar svar med typade källor
  → källklick öppnar dokumentrevision/sida eller modellrevision/objekt
```

Detta är vår design utifrån [planens sökning](../IMPLEMENTATION_PLAN.md#sökning-och-ai), K01–K06 och F02–F04. Frågor som ”vilka rör har diameter över 100 mm?” ska använda strukturerade värden/enheter. Antal ska räknas över hela det valda underlaget, inte över toppträffarna. Anslutningar ska komma från relationsdata; geometrisk närhet ensam blir inte en belagd anslutning.

**P05 — Läs IFC-relationer direkt där de finns; prova LLM-extraherade dokumentrelationer separat.** F03–F04 ger en väg till modellrelationer utan fri texttolkning. Saknade system-/portdata ska redovisas, inte gissas. En relationstabell i befintlig databas är föreslagen första lösning. Separat grafdatabas, LlamaIndex och lokala GPU-modeller är inte beslutade beroenden. Detsamma gäller pgvector: [planen](../IMPLEMENTATION_PLAN.md#sökning-och-ai) anger införande först efter behovsmätning.

**P06 — Typa källor och håll AI-förslag granskningsbara.** Föreslagna källtyper: `documentChunk`, `modelObject` och vid behov `pageRegion`. Modellkällan ska bära modellversion, objekt-ID och extraktionsgeneration; dokumentkällan behåller sida och chunk/generation. Backendvalidering, SSE, lagrad historik, frontendtyper och öppna-källa-flödet måste ändras tillsammans enligt K05–K06. Rapportobservation, möjlig objektmatchning och godkänd placering ska vara skilda poster/statusar. Underlag: [planens rapportanalys](../IMPLEMENTATION_PLAN.md#sökning-och-ai) och [plats-/källkrav](../req.md).

## Koppling till krav och implementationsplan

### UX-prioriteringar för huvudflödet

Följande tillägg kommer från användarens instruktion den 22 oktober 2026, dokumenterad i [D-039](decisions.md#ux-prioriteringar-22-oktober-2026). De är högt prioriterade UX-inriktningar, inte påståenden hämtade ur GraphRAG-artikeln. Ingen UI-ändring genomförs här.

| ID | Princip | Prioritet | Konkret innebörd och källkoppling |
| --- | --- | --- | --- |
| P07 | **Visa modellen först, detaljer vid behov.** | **Hög** | Låt användaren välja objekt eller problem innan fler objektspecifika inställningar visas. Modellen är huvudvy när modellunderlag finns; grundläggande navigation, val av underlag och högerchatt förblir tillgängliga. Passar huvudflödet i [kravens syfte och §1–4](../req.md) och planens [arbetsyta/modellkedja](../IMPLEMENTATION_PLAN.md#genomförande-och-grov-arbetskalkyl). Saknas modell visas en tydlig väg till ritning eller uppladdning. |
| P08 | **Tydlig koppling mellan objekt och information.** | **Hög** | Ett klick bör förklara objekt, plats, problem och underlag. Visa vad som valts, dess belagda plats, kopplade problem och versionsbundna källor i samma sammanhang. Saknad koppling visas uttryckligen. Bygger på [kravens syfte och §4](../req.md), [plats-/versionskontrakten](../IMPLEMENTATION_PLAN.md#datamodell-och-identiteter) och P06:s typade källor. |

**Befintlig grund, inte full verifiering:** [App.tsx](../bim-main/frontend/src/workspace/App.tsx) börjar med modellflik och kopplar valt problem till informationskort/återgång. [ModelViewport.tsx](../bim-main/frontend/src/workspace/viewports/ModelViewport.tsx) visar objektinformation först efter objektval. [IssueInspector i IssuePanel.tsx](../bim-main/frontend/src/workspace/components/IssuePanel.tsx) visar problem, platsstatus och underlag. Att ett objektklick också samlar rätt problem och källor i ett sammanhängande informationsflöde behöver verifieras; separata kort bevisar inte hela P08.

**Beroenden:** Vald modellversion/objektidentitet, problemets platsankare och versionsbundna källor måste avse samma val. Vid nytt val eller revisionsbyte får tidigare objekts information inte ligga kvar som aktuell. Utgå från planens [urvals- och generationsregler](../IMPLEMENTATION_PLAN.md#ansvar-mellan-frontend-och-backend).

**Föreslagen verifiering T16, ej körd:** Öppna byggnad med modell och välj först objekt A, sedan problem B. Kontrollera att detaljer visas efter val, förklarar rätt objekt/plats/problem/underlag och att källklick öppnar rätt revision. Upprepa med saknad koppling och modellbyte; ingen gammal information får presenteras som aktuell. Kontrollera även byggnad utan modell och att navigation, underlagsval och chatt går att nå före objektval. Kravkoppling: P1–P3, R1.3 och R4.1–R4.3; se [kravspårningen](traceability.md#föreslaget-ux-prov-t16).

### Kravmatris för RAG

Krav-ID kommer från [kravspårningen](traceability.md). Här bedöms RAG-bidraget; inget krav markeras färdigt.

| Krav | Vad analysen föreslår | Befintlig grund / kvar att verifiera | Planens koppling |
| --- | --- | --- | --- |
| R1.1–R1.3 | Scope för byggnad, revision, våning och disciplin, P02/P04. | K02/K04/K05. Faktiskt urval och samläsning av flera disciplinfiler måste provas. | Etapp 1–3; D-013/D-025. |
| R1.4 | Sökbara ledningsobjekt och belagda systemrelationer, P02/P05. | K04/F04. Förekomst, geometri och kopplingar i riktiga VS/VA-filer måste granskas. RAG skapar inte saknad modellgeometri. | Etapp 0/3; T05. |
| R2.1 | Hybrid sökning i dokument och objekt, P03/P04; OCR/bildtolkning vid behov, P02. | K02/K07. Svenska frågor, skannade sidor och tabeller behöver jämförelsetest. | Etapp 1–3; D-028/T02/T03. |
| R2.2–R2.3, P3 | Bevara exakta versioner/generationer, utöka med modellcitationer, P03/P06. | K03/K05/K06. Återöppna A:s källa efter B och omindexering; inget tyst revisionsbyte. | Etapp 1–2; D-015/T01/T02/T11. |
| R2.4–R2.5 | Återanvänd granskningsförslag; lägg belagd platsmatchning separat, P06. | K08/K09. Långrapporttäckning, felplacering och modellförslagets kvalitet är inte verifierade. Embeddings löser inte modellgenerering. | Etapp 7 samt separat modellprov; D-029/D-030/T13/T14. |
| P1–P2, R3.2–R3.4, R4.1–R4.3 | Koppla en vald källa till sparat problem/plats, P06. | K06/K08 visar delar av servergrunden. Rendering, kamera, bilagor och återöppning kräver egna flödestester. | Etapp 2/4; T06/T07. |
| R3.1 | Ingen direkt RAG-leverans. | Förstapersonsnavigation kräver modellvisare och interaktionstest. | Etapp 3; T05/T06. |
| R5.1–R5.5, R6.1–R6.3 | Ingen direkt RAG-leverans. Versionsidentiteter kan återanvändas. | Ritverktyg, mätning och revisionsinpassning behöver geometriska kontrakt och egna tester. | Etapp 5–6; T08–T10. |

Etappnummer, D-ID och ursprungliga acceptansfall hänvisar till [planen](../IMPLEMENTATION_PLAN.md#genomförande-och-grov-arbetskalkyl) och [beslutsloggen](decisions.md). Tabellen är en avgränsad komplettering till den äldre kravmatrisen, inte en fullständig ny leveransrevision.

## Föreslagen arbetsordning och beroenden

1. **Lås jämförelseunderlag.** Representativa PDF:er och IFC:er, två revisioner, minst två byggnader och ett frågefacit. Krävs för T02/T03/T05 och E01–E06.
2. **Utöka workspace-indexet.** Embeddinglagring, generationskonfiguration och hybrid dokumentretrieval. Bevara K05:s lagrade källor. API och worker ska läsa samma indexkonfiguration; nyckeln hålls på servern. Bygger på P03/P04 och [utvecklingsguidens nyckelhantering](development.md#lokal-start).
3. **Indexera IFC-semantik.** Objektposter och belagda relationer från original-IFC, separat från triangulering. Därefter modellcitationer genom hela klient-/serverkedjan, P02/P05/P06.
4. **Utöka dokumentförståelsen där testfallen kräver det.** OCR, tabellbevarande och källbundna figurutsnitt. Välj lokal extraktion eller extern parser efter kvalitetstest. OpenAI-nyckel ensam aktiverar inte artikelns LlamaParse; se A04/K07.
5. **Pröva rapportplacering och eventuell grafutökning.** Bygg på granskningsflödet K08, med ”Ej placerad” vid osäker koppling. Mät om dokumentrelationer förbättrar svar innan fler grafberoenden införs, P05/P06.

Detta är ett förslag utan nytt tids-/prisestimat. Inga nya paket eller tjänster införs i denna dokumentationsändring. Externa anrop, lagringsbehov och faktisk kvalitet ska mätas innan ett större teknikval låses; se [planens kostnadsposter](../IMPLEMENTATION_PLAN.md#kostnader-som-ska-in-i-beslutet).

## Verifiering att besluta och köra

Samtliga E-fall är **föreslagna, ej körda**. De utvecklar T02/T03/T05/T13/T14 och det nya T15 i [kravspårningen](traceability.md#föreslagen-verifiering).

| ID | Prov | Bevis som behövs |
| --- | --- | --- |
| E01 | Svenska omskrivningar, facktermer och exakta tekniska koder. | Jämför nuvarande ordmatchning, embeddings och hybrid mot samma facit. Redovisa Recall@k, källstöd och feltyper; välj k och gränsvärden före körning. |
| E02 | A → B → omindexering → öppna A:s gamla svar. | Samma originalbyte, fysisk sida eller exakt modellrevision/objekt återöppnas. Testa också tomma/skannade sidor. |
| E03 | Samma filnamn/GUID i olika byggnader och modellversioner. | Inga träffar eller direkta källöppningar utanför tillåtet scope. |
| E04 | Diameterfilter, antal och anslutna ledningar. | Jämför med strukturerat facit över hela valt scope. Ofullständig topologi ska redovisas som ofullständig. |
| E05 | Rapport med flera möjliga rum/objekt och fler än 40 utdrag. | Mät täckning och felmatchningar. Ingen säker koppling ger ”Ej placerad”; granskaren kan korrigera och återöppna. |
| E06 | Skannad ritning, tabell och figur; separat modellförslag. | Kontrollera OCR-/tolkningsfel och exakta källområden. Modellförslag bedöms separat från sökresultat, enligt T14. Logga tid, token/anrop och lagring per version. |

## Byggplan för objekt, anteckningar och utveckling

Status: **B0–B1 implementerade; B2–B5 planerade, 22 oktober 2026**. Kompletterar P01–P08 och ersätter den tidigare arbetsordningen ovan. Användarens precisering spåras som RAG1–RAG4 och T17 i [kravspårningen](traceability.md#objekt-anteckningar-och-utveckling-enligt-d-061d-063). B0–B1:s faktiska datakontrakt ägs av [API-guiden](data-and-api.md); tabellerna nedan bevarar planens återstående mål.

### Inventering efter D-059, före B0–B1

| ID | Kodbelägg | Följd för planen |
| --- | --- | --- |
| K10 | [service.retrieve och _model_results](../bim-main/backend/workspace/retrieval/lexical.py) söker PDF-chunks och konverterade manifest, högst sex utdrag. | Full IFC-semantik, anteckningssökning, bilagetext och tidsfrågor saknas i retrieval. Vald problemkontext i `main.stream_message` är separat, inte sökning i alla problem. |
| K11 | [Entity och Database.migrate](../bim-main/backend/workspace/core/db.py), [service.mutate](../bim-main/backend/workspace/core/entities.py) och `main.delete_issue/delete_annotation/remove_attachment` lagrar senaste tillstånd eller tar bort posten. | `entityRevision` är samtidighetsskydd, ingen revisionsjournal. Inför oföränderliga snapshots innan anteckningar blir citerbara. |
| K12 | [schemas.Source](../bim-main/backend/workspace/core/schemas.py) och `service.validate_sources` kräver PDF-sida/dokument, medan chattens modellkälla saknar generations-ID. [worker.process_version](../bim-main/backend/workspace/cli/worker.py) ersätter versionens aktuella manifest. | Typade källor behöver fungera även i sparade problem. Exakt modellfilversion räcker inte för att frysa en viss omkonverterings metadata/artefakt. |
| K13 | [maintenance.restore och _referenced_blobs](../bim-main/backend/workspace/cli/maintenance.py) kräver exakt tabellmängd och samlar endast uttryckliga befintliga blobreferenser. | Nytt schema behöver explicit migration och prov med gamla backuper. Historiska modell-/OCR-artefakter och bortkopplade bilagor behöver bevarade referenser. |
| K14 | `main.upload_document` tillåter PDF; uppladdade bilagor kan innehålla andra filer men indexeras inte. [API](../bim-main/backend/workspace/app/main.py). | Visa format- och extraktionsstatus. Uppladdad fil betyder inte sökbart innehåll. |
| K15 | [Datakitets luckor](../bim-data/docs/data-gaps.md) saknar verifierade kronologiska revisionspar och matchade PDF/BIM för huvudprojekten. | Syntetiska ändringsprov kan verifiera mekaniken. Verklig historik och dokument↔objektmatchning förblir obeprövade tills samhörande original finns. |

### Mål och sökbeteende

**P09 — BIM-objektet blir navet.** Återanvänd chatten och objektvyn. Objektval kan föreslå **Sök om objektet** med synligt, borttagbart urval. Frys byggnad, modellregister, exakt modellrevision och objekt-ID när frågan startar. Valt objekt begränsar sökningen endast när användaren valt det urvalet; aktiv flik ensam pekar inte ut ett objekt. Bevara D-059:s manuella val, tomma urval och frysta utkast.

Servern fryser dessutom fil-/semantikgenerationer och de anteckningsrevisioner som ingår **före ranking**. Sen indexpublicering eller anteckningsändring får inte ändra underlaget mitt i samma fråga. Objektval får en egen UI-kanal genom viewporttyper → `ModelViewport` → `WorkspaceTabHost` → `App` → `ChatPanel`; återanvänd inte callbacken för en geometriskt verifierad problemplats. Nytt objekt-/byggnads-/revisionsval rensar aktuellt förslag men ändrar inte ett fryst frågeutkast.

| Fråga | Sökväg och bevis |
| --- | --- |
| ”Vad vet vi om pump P-12?” | Exakt kod-/objektmatchning, tillgängliga egenskaper, kopplade anteckningar och belagda dokumentlänkar. Visa vilken revision varje uppgift gäller. |
| ”Vilka öppna anteckningar gäller ventilation på plan 2?” | Strukturerat filter över aktuella anteckningssnapshotar och uttryckliga objekt-/plankopplingar. Okänd plats/våning redovisas separat. |
| ”Vad ändrades mellan R1 och R2?” | Explicit revisionspar inom samma modell-/dokumentsläkt; deterministisk jämförelse med källor till båda sidor. Omindexering av samma original är ingen byggnadsändring. |
| ”Varför ändrades diametern?” | Förändringen kan visas från värdena. Orsaken kräver uttryckligt stöd i exempelvis en daterad anteckning eller rapport; annars okänd. |
| ”Hur många rör över 100 mm finns?” | Strukturerade värden och enheter över hela valt scope; spara filter, täckning, resultatuppsättning och revisioner som beräkningsbevis. Sex toppträffar kan inte bevisa ett totalantal. |
| ”Vad står på ritningen eller i rapporten?” | Dokumenttext, senare OCR där text saknas, alltid med exakt filversion och fysisk sida. PDF utan objektlänk kan fortfarande sökas i valt projektscope. |

Håll två urval synliga: **underlag** enligt D-059 och **kopplade poster** såsom aktuella anteckningar. Exakt objektsökning tar endast uttryckligt länkade poster; projektsökning kan även visa Ej placerade. Äldre objektankare flyttas inte till aktuell modell. Historik och jämförelse väljs uttryckligen, inte genom att alla gamla revisioner blandas med aktuella fakta. Installationens gemensamma åtkomst och byggnadsvalidering gäller; individuell RBAC införs inte av planen.

**P10 — Sökning är en gemensam backendfunktion före svarsgenerering.** Föreslaget `POST /buildings/{id}/search` får typat urval (`versionIds`, valfri objektref, poster, tidsläge/revisionspar och tillåtna filter). Returnera fryst scope, träffar med källreferenser, täckning och extraktionsstatus. Samma funktion används av chatten och en läsbar träfflista; resultat kan granskas utan AI. Tidsfrågor och mängdfrågor går genom validerade operationer, inte fri SQL från en språkmodell. Ny route är ett förslag, inte ett befintligt API.

### Minsta data och källkontrakt

Alla namn nedan är föreslagna logiska kontrakt. Exakt tabellindelning låses i första byggpaketet. Använd befintlig databas, BlobStore och jobbkö.

| Post | Identitet och innehåll | Relation/regel |
| --- | --- | --- |
| `ModelObjectSnapshot` | `buildingId, documentId, modelVersionId, semanticGenerationId, globalId`, originalegenskaper, normaliserade värden/enheter, täckning och semantisk hash. | Läs IFC-semantik oberoende av triangulering. Objekt utan visningsgeometri får sökträff utan uppfunnen punkt. GlobalId ensamt identifierar inte objekt över byggnader/modeller. |
| `ObjectRelation` / `EvidenceLink` | Exakta ändpunkter, relationstyp, källa, metod och eventuell granskningsstatus. | IFC-relation, användarbekräftad länk och föreslagen textmatchning hålls isär. Filnamn, närhet och liknande namn bevisar ingen koppling. |
| `EntityRevision` | `buildingId, entityId, kind, revision, snapshot, operation, recordedAt`, valfri belagd `effectiveAt` och aktör. Unik `(entityId, revision)`. | Problem/modellanteckning, PDF-kommentar och bilagekoppling bevaras vid skapa/ändra/ta bort. Snapshoten binder exakt dåvarande uppsättning käll-/bilagelänkar och immutabla fil-/kopplingsrevisioner. Bilageändring höjer även problemets revision och skapar ny snapshot i samma transaktion. Idempotent retry ger ingen dubbel händelse. Aktör okänd tills användaridentitet finns. |
| `SearchUnit` / `SearchGeneration` | Typad oföränderlig källref, text, hash, parserkonfiguration och valfri embeddingidentitet. | Filbundna generationer kan återanvända `Generation`; anteckningar får egen revision och ska inte behöva en påhittad filversion. Sökindex är en härledd projektion, inte originalhistorik. |
| `SearchEvidence` | Fryst scope, exakta källrefs och vid beräkning/jämförelse operation, revisionspar, filter, täckning och resultat/hash. | Sparade svar öppnar samma underlag även efter redigering, borttagning eller ny indexering. Historiska artefakter får uttryckliga backupreferenser. |

Utöka källunionen för `documentChunk`, `modelObject`, `entityRevision`, `changeSet` och vid behov `attachmentContent/pageRegion`. Dokument behåller verklig sida; objekt bär semantikgeneration och eventuell separat geometri-/artefaktref. Anteckningskälla öppnar en låst sparad revision med väg till aktuell post. En ändringskälla öppnar båda jämförda revisionerna. Bibehåll läsning av D-059:s gamla dokument-/modellcitationer. Äldre modellkälla utan generation visar sparat utdrag/exakt original och att tidigare konverteringsgeneration är okänd; ny artefakt får inte presenteras som den gamla. Hitta inte på historiska generations-ID:n som saknas.

Källschema, validering, sparade problem, `issueContext`, SSE, meddelandehistorik, frontendtyper och källklick måste ändras tillsammans. En objektref utan geometri kan visas som information och ge meddelandet att objektet saknar visningsgeometri. Den är ingen ny verifierad problemplats.

### Historik och dokumentformat

**P11 — Bevara kända förändringar framåt; märk luckor bakåt.** Vid migration skapas en baslinje av befintlig aktuell anteckningsrevision med `recordedAt` för migreringen och ursprungligt skapandedatum separat. Ett revisionsnummer större än 1 bevisar inte att de äldre texterna finns. Bevara snapshots och tombstone vid borttagning; vanlig sökning visar aktuella poster, historikläge kan visa tidigare. Ny journal ska även omfatta bilageändringar och godkännande av problemförslag.

Jämför uttryckligen vald A/B inom samma `Document.id`/modellsläkt. `Version.sequence` är uppladdningsordning, inte automatiskt datum för verklig ändring. Matcha objekt med unik GUID inom den deklarerade släkten; ändrad/återanvänd/oklar identitet kräver granskad mappning. Visa tillkommet/borttaget endast om båda extraktionernas täckning tillåter slutsatsen. Saknat extraktionsresultat är okänt. Skilj egenskapsändring, dokumenttextändring och anteckningshändelse från fysisk ändring i byggnaden. Geometriska differenser kräver eget koordinat-/toleransprov.

Första formatstödet: IFC-semantik, PDF-text samt befintliga problem- och kommentartexter. Nästa dokumentpaket läser PDF-bilagor och OCR-behandlar utvalda textsaknade ritningssidor med metod, sida och källområde bevarade. OCR-fel och bildtolkning visas som osäker extraktion; OCR bevisar inte ritningens geometri. DOCX, kalkylblad och fristående bilder får egna adaptrar först efter inventering av viktiga filer och definierad källlokator, exempelvis rubrik/stycke eller blad/cell. Fram till dess visas filmetadata och **Innehåll ej indexerat**.

### Byggpaket och agentansvar

| Paket | Minsta leverans och integrationspunkter | Beroende och godkännande |
| --- | --- | --- |
| B0: kontrakt och bevarande | Reviewer fryser D-059-baslinje och granskat facit. Planner låser scope/källunion och migrationsstrategi. Builder inför explicit schemauppgradering, anteckningssnapshotar/journal samt generationsbundet modellmanifest/artefakt med backupreferenser: `db.py`, `service.py`, worker, berörda create/patch/delete/accept-routes, `maintenance.py`. | Före sökbara anteckningar. Befintlig databas och gammal backup kan uppgraderas i separat mål utan tappade historiska filkällor. 409/retry ger inga felaktiga händelser. |
| B1: objekt och anteckningar hela vägen | Återanvänd D-059:s manifestretrieval med fryst generation; lägg till generationsmedvetet manifest-/artefakt-API, oföränderliga antecknings-/kommentarkällor, objektlänkar och gemensam sökfunktion: `schemas.py`, `service.py`, `main.py`, frontend `types.ts`, `api.ts`, `chatContext.ts`, `ChatPanel.tsx`, `App.tsx`, `IssuePanel.tsx` samt separat objektcallback genom viewporttyper/`ModelViewport`/`WorkspaceTabHost` och källöppning. | B0. Sök fram en unik anteckning om valt objekt, öppna rätt revision/generation, ändra/radera och återöppna gammalt svar. Explicit tomt och främmande scope respekteras. |
| B2: fullare BIM-sökning | Separat IFC-semantikextraktion och publicering via `processing.py`/worker; indexera även objekt utan mesh, tillgängliga typ-/system-/våningsrelationer och normaliserade enheter. Lägg till validerade filter och beräkningar. | B0-kontrakt; kan byggas parallellt med B1 efter kontraktslåsning. Kvantiteter stämmer mot granskat facit; täckning och okända enheter syns. Gamla viewerartefakter förblir användbara. |
| B3: utveckling över tid | Tidslinje från B0:s journal och deterministisk jämförelse av explicita revisionspar. Nytt läs-API för historik/jämförelse och källöppning till båda sidor; ingen automatisk flytt av ankare. | B1/B2. Kontrollerade A/B-prov visar gamla/nya värden, status och källa; ”varför” avstår när orsak saknas. Verkligt revisionspar är separat datakrav. |
| B4: ritningar och viktiga filer | PDF-bilagor till sökprojektionen, OCR-prov och formatmatris med faktisk status, generationsbundna artefakter och backupreferenser. Utöka andra format först efter inventering. | B0/B1; kan köras parallellt med B2. Källklick öppnar rätt sida/utsnitt; felad extraktion blir inte tomt lyckat index. |
| B5: hybrid och jämförelse | Lägg text-/vektorrankning bakom samma scoped sökfunktion, med explicit generationskonfiguration och uppmätt resursbudget. Anpassa befintlig hybridprincip utan import av legacy-appen. | Stabilt källkontrakt och granskat utvecklingsfacit. Jämför mot fryst D-059, inte den äldre PDF-only-appen. Välj eventuell större indexlösning först efter mätning. |

Builder äger ett avgränsat paket; reviewer granskar bevis och felvägar före nästa paket. Planner uppdaterar kontrakt/beroenden när granskningen kräver det. B2 kan börja efter B0. B4:s separata extraktionsprov kan också börja efter B0, men sök-/UI-integrationen kräver B1; därefter kan B2/B4 byggas parallellt. En integratör äger delade schema-, service- och frontendtyper. Planen innehåller inget nytt tids-/prisestimat eller val av extern tjänst.

### Acceptans T17 och kvalitet T15

Acceptansmål för hela B0–B5. B0/B1:s delprov till N01/N02/N03/N06/N07/N08 är körda enligt [verifieringen](verification.md#d-066d-068--b0b1-22-oktober-2026); N04, full N05, OCR och övriga B2–B5-delar är fortsatt föreslagna:

1. **N01 Objekt och notering:** unik text finns endast i en objektanteckning. Sökningen hittar den med rätt objekt och anteckningsrevision; Ej placerad ingår bara i valt projektscope. Prova objektlistans val och metadataobjekt utan geometrisk problemplats.
2. **N02 Historiskt svar:** sök → redigera status/text → ändra bilaga → radera → omindexera samma PDF-/IFC-filversion → reload. Gammalt svar öppnar frysta snapshots, dåvarande bilageuppsättning och generationsbundna byte; aktuell sökning visar inga borttagna poster. Äldre modellkälla utan generation märks som sådan. Avbruten transaktion, 409 och retry lämnar journalen korrekt.
3. **N03 Scope och källtyper:** samma namn/GUID i annan byggnad, modell och revision; tomt eget urval; gammal källa; modellkälla i sparat problem. Direkt-ID och källklick valideras. Versionsbyte ändrar inte pågående fråga.
4. **N04 Revisionsjämförelse:** kontrollerad A/B med ändrat egenskapsvärde, borttaget/tillkommet objekt, ändrad GUID, ofullständig extraktion och saknat orsaksunderlag. Resultatet skiljer belagd förändring från okänt och markerar historisk baslinje.
5. **N05 BIM-täckning:** objekt utan representation hittas utan falsk punkt. Numeriskt filter/antal beräknas över hela scope; blandade enheter normaliseras och discipliner summeras inte utan beslutad identitet.
6. **N06 Dokument:** PDF-text, textsaknad ritning, OCR-fel, PDF-bilaga och okänt format visar rätt status. Faktiskt sid-/utsnittsklick och frånvaro av påhittad dokument↔modellkoppling kontrolleras.
7. **N07 Migration och restore:** kopia av befintligt schema/äldre backup uppgraderas till nytt mål; nya backuper återställer journal, bilagebyte, gamla semantik-/OCR-generationer och källöppning. Driftdata används inte som testmål.
8. **N08 Publicering:** workerretry, sen publicering och misslyckad extraktion bevarar föregående sökgeneration. Ändra anteckning/index mellan scopefrysning och ranking; frågan använder ursprungliga generationer/revisioner. En anteckningsändring syns för nya frågor antingen direkt transaktionellt eller med tydlig väntestatus; gammalt index får inte återuppliva raderat innehåll i aktuell sökning.

T15 använder [A/B-protokollet](../bim-data/docs/ab-test.md): frys dagens A, separera facit från sökkällor och håll Duplex-holdout orörd. Befintliga 338 frågor mäter inte anteckningshistorik; lägg ett separat märkt scenario-set för N01–N08. Mät källprecision, korrekt avstående, täckning, Recall@k samt p50/p95 och resurser. Lås trösklar före resultatgranskning; inga kvalitetsvinster eller verkliga tidsförlopp är ännu uppmätta.

## Granskningsstatus

Källorna och angivna kodfunktioner har lästs. Vid den ursprungliga leveransen omfattade kontrollen sju Markdown-filer och 154 lokala länkar, rubrikankare och radreferenser. Analysens länkar och införda korsreferenser passerade; en befintlig länk från gotchas-guiden till den saknade filen `verification.md` rapporterades separat. Påstående-ID var unika. De 15 granskade krav-, plan- och kodfilerna var oförändrade mot kontrollens hashbaslinje. UX-tillägget P07/P08 granskas separat med dokumentlänkar och kravkoppling; T16 är föreslaget och har inte körts.

Inga projektfiler har skickats till AI, inga import-/omindexeringsjobb har körts och inga kvalitetsresultat eller driftsatta funktioner påstås verifierade. Vid senare kodändring ska K-påståenden och motsvarande kravspårning granskas igen.

Planeringsuppdateringen D-061–D-063 granskades separat av reviewer, planner och builder. Slutreview fann inga blockerande planfel efter precisering av generationsfrysning före ranking, historiska bilageuppsättningar, separat objektval och B4:s beroende. 343 lokala länkar/ankare/källradreferenser i de 11 ändrade dokumenten kontrollerades utan fel; nya K-/P-/D-/RAG-/N-definitioner var unika. SHA-256 för 36 källfiler i backend/workspace och frontend/src/workspace var oförändrad mot baslinjen före dokumentändringen. Två isolerade kodprov bekräftade utebliven böjningsträff för `vägg`/`väggen` och att modellkälla avvisas av problems PDF-källschema. Fulla backend-/frontend-/browsertester, T15/T17, verkliga revisionsjämförelser och externa tjänsteanrop kördes inte. Detta verifierar dokumentationen och nulägesluckorna, inte de planerade funktionerna.

[article]: https://medium.com/@ion.stefanache0/local-multimodal-graphrag-under-ubuntu-24-04-lts-using-my-modest-hobby-gpu-nvidia-rtx-4060-8gb-vram-9eb664a29c26
[embeddings]: https://developers.openai.com/api/docs/guides/embeddings#how-to-get-embeddings
[text-search]: https://developers.openai.com/api/docs/guides/embeddings#text-search-using-embeddings
[ifc-examples]: https://docs.ifcopenshell.org/ifcopenshell-python/code_examples.html#get-the-properties-of-a-wall-type
[ifc-system]: https://docs.ifcopenshell.org/autoapi/ifcopenshell/util/system/index.html#ifcopenshell.util.system.get_element_systems
