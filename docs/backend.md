# Backend: versionsbunden arbetsyta

[D-118:s förundersökning](bim-query-graphrag-plan.md) reproducerar ett språk-/routingstopp: en okänd antalfras ger beräkningsförtydligande före AI-anropet, även med bifogad bild. Bättre frågeplan och BIM-graf är föreslagna etapper, inte aktuella funktioner.

[Langfuse, D-115](langfuse.md): RequestTrace och geometriska workerjobb exporterar valfria metadata, modell, faktisk tokenförbrukning och tider. SDK/exportfel isoleras från svarsvägen. API-/workeravslut tömmer kön; operatörs-CLI hanterar anslutningskontroll och granskade kvalitetspoäng.

D-114 tillför frysta modell-/PDF-bilder i chatten; se [aktuellt bildkontrakt](visual-chat.md). Äldre beskrivningar av text-only-chatten nedan gäller flödet utan bifogad bild.

För källbelägg och återstående BIM-RAG, se [analysen](bim-rag-analysis.md). D-066–D-068 implementerar B0–B1 i [byggplanen](bim-rag-analysis.md#byggplan-för-objekt-anteckningar-och-utveckling): anteckningsrevisioner, generationsbundna modellkällor och gemensam objekt-/anteckningssökning. D-083 tillför en produktinventering från IFC, typade egenskaper/enheter/relationer och beräkningar över valt underlag. Hela IFC-schemat, tidsjämförelse och hybridrankning täcks inte av D-083.

Aktuell implementation är [workspace.main:app](../bim-main/backend/workspace/main.py). Den äldre FFU-appens routes, LlamaParse, embeddings och datumfunktioner är dokumenterad historik i [backendinventeringen](backend-audit.md) och [raderingsjournalen](repo-audit.md#raderingsjournal-äldre-backend). Workspace importerar inte legacy-appen, öppnar inte dess databas automatiskt och använder inte dess index. Den gamla hybrid-, referens-, highlight- och tidslinjefunktionen har ingen full workspace-motsvarighet.

[Data och API](data-and-api.md) äger HTTP-kontrakten. [Utveckling](development.md) äger start, miljö och drift. [Implementationsplanen](../IMPLEMENTATION_PLAN.md) innehåller även sådant som fortfarande återstår; dess tidigare rekommendationer är inte alla implementerade.

## Moduler och faktisk funktion

| Modul | Ansvar |
| --- | --- |
| [db.py](../bim-main/backend/workspace/db.py) | SQLAlchemy-schema version 2, explicit uppgradering från 1, PostgreSQL/SQLite och transaktioner. |
| [schemas.py](../bim-main/backend/workspace/schemas.py) | Strikta Pydantic-indata, finita tal och typade koordinater. |
| [service.py](../bim-main/backend/workspace/service.py) | Versionssekvenser, scope, idempotens, optimistisk uppdatering, lokal sökning och mått. |
| [search.py](../bim-main/backend/workspace/search.py) | Gemensam sökning för träfflista/chatt; frys filgenerationer och anteckningsrevisioner före ranking eller strukturerad fråga. |
| [model_index.py](../bim-main/backend/workspace/model_index.py) | IFC-produktinventering, typade egenskaper, verifierad enhetsomräkning och relationer; märkt reservväg för äldre manifest. |
| [structured_search.py](../bim-main/backend/workspace/structured_search.py) | Typ-/vånings-/egenskaps-/relationsfilter samt antal och summor före källistans limit. |
| [index_models.py](../bim-main/backend/workspace/index_models.py) | Uttrycklig semantisk indexering av befintliga IFC-versioner till nya generationer med bevarad mesh. |
| [history.py](../bim-main/backend/workspace/history.py) | Oföränderliga problem-/annotationssnapshotar, tombstones och historiska bilagelänkar. |
| [model_generations.py](../bim-main/backend/workspace/model_generations.py) | Exakt modellgeneration, bevarat manifest och generationsbunden artefaktöppning. |
| [worker.py](../bim-main/backend/workspace/worker.py) | Beständig databasbaserad jobbkö, lease, PDF-indexering och analys/publicering. |
| [processing.py](../bim-main/backend/workspace/processing.py) | PDF- och IFC-bearbetning i tidsbegränsad separat process. |
| [model_conversion.py](../bim-main/backend/workspace/model_conversion.py) | Verklig IFC-geometri via IfcOpenShell till `mesh-json`, samt uttrycklig demogeometri. |
| [intelligence.py](../bim-main/backend/workspace/intelligence.py) | Källbundna rapportförslag och korrigerbar schematisk modell från ritning. |
| [blobstore.py](../bim-main/backend/workspace/blobstore.py) | Oföränderliga lagringsnycklar, SHA-256-kontroll och valfri S3-lagring. |
| [maintenance.py](../bim-main/backend/workspace/maintenance.py) | Konsekvent databasögonblicksbild, backup och återställning till tomt mål. |
| [chat_recovery.py](../bim-main/backend/workspace/chat_recovery.py) | D-105: återhämtning av övergivna svar, giltighetskontroll och förnyelse av strömmens lease. |
| [legacy_import.py](../bim-main/backend/workspace/legacy_import.py) | Uttrycklig read-only-inventering och kopiering av tillgängliga legacy-original. |

Runtimeberoenden är versionslåsta i [requirements-workspace.txt](../bim-main/backend/requirements-workspace.txt) och den valfria observability-filen. Den gamla opinnade kravfilen beskrivs i [raderingsjournalen](repo-audit.md#raderingsjournal-äldre-backend).

## Start, schema och lagring

FastAPI-livscykeln skapar en separat workspace-databas. `DATABASE_URL` väljer PostgreSQL eller SQLite. Utan variabeln används `workspace.db` under `PERSIST_DIR/workspace`; utan `PERSIST_DIR` blir roten `backend/.workspace-data/workspace`. Inga gamla PDF:er eller `ffu.db` kopieras vid start.

`Database.migrate()` skapar nytt schema 2 och avvisar befintligt schema 1 före någon tabelländring. `Database.upgrade()`/`python -m workspace.maintenance upgrade` uppgraderar uttryckligen 1→2 med skrivande processer stoppade; se [utveckling](development.md#uppgradering-till-schema-2). Ingen generell ALTER-/Alembic-kedja finns. Befintliga anteckningsheads får baslinje med känt revisionsnummer och separat registreringstid; förlorade mellanrevisioner uppfinns inte. Kända aktuella modellmanifest binds till sin generation; generationlös legacy-modell får en ny märkt baslinje. Första tabellskapandet ska slutföras i API:t före parallell workerstart. Ingen byggnad/demodata skapas automatiskt; testseed kräver `seed_demo=True`. D-060/D-066.

Originalfilen strömmas i bitar till en ny UUID-baserad lagringsnyckel. Standardgränsen är 100 MiB per fil. Namn används för presentation, aldrig för att ersätta en tidigare fil. Versionspost och köjobb skapas i samma databastransaktion. En misslyckad ny version ersätter inte föregående färdiga version.

Med `WORKSPACE_S3_BUCKET` publiceras blobbar i S3; API och worker kan då ha olika lokala cachemappar. Uppladdning använder villkoret `IfNoneMatch='*'`. En befintlig nyckel får bara återanvändas om lagrad SHA-256 stämmer. Hämtade original, modellartefakter och bilagor kontrolleras mot sina lagrade hashvärden. Ingen live-S3-installation har verifierats; lagringsadaptern har testats med en minnesadapter.

Misslyckad databascommit efter en redan lyckad blobpublicering kan lämna en oanvänd blob. Automatisk garbage collection och lagringslivscykel finns inte. Radering/arkivering av domänobjekt skriver inte om historiska original.

## PDF och indexgenerationer

Flödet är uppladdning → oföränderlig filversion → `pdf-index`-jobb → verklig sidvis PyMuPDF-extraktion → sidmetadata och chunks → ny indexgeneration → atomisk publicering.

Varje verklig PDF-sida får egen metadata, även en tom eller skannad sida. Text delas i fönster om högst 1 400 tecken med steg 1 200. Tom text ger `textStatus: no-text`. D-090 OCR-tolkar textsaknade sidor lokalt. `textSource` skiljer native text från OCR, och extraktionsmetadata sparas i `Generation.config.pages`; [beteende, gränser och drift](ocr.md).

En ny bearbetning skapar nya generationer och chunk-ID:n. Tidigare generationer och chunks raderas inte. Historiska chattkällor fortsätter peka på den generation och de filbyte som valdes när svaret startade. Rapportanalys sparar också sitt generationsscope när jobbet köläggs.

Dokumentets aktuella version flyttas endast framåt i versionssekvens efter lyckad bearbetning. Ett långsamt V2-jobb som avslutas efter V3 gör inte V2 aktuell. Omindexering av samma version använder `active_job_id`; ett äldre bearbetningsjobb kan bevaras som historisk generation utan att ersätta den senare publicerade generationen.

## Jobb, lease och publicering

Kön är implementerad i `workspace_jobs`. **Procrastinate används inte.** API och separat `python -m workspace.worker` delar samma kö. Lokal startupworker kan uttryckligen aktiveras; utvecklingsendpointen `process-pending` kräver separat flagga.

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

Workspace använder lokal lexikal ranking och D-083:s strukturerade modellfrågor. Embeddings, BM25/FTS och hybridrankning ingår inte. Vanlig modellsökning matchar typade objektfält, egenskaper och relationsmål från det generationsbundna indexet; PDF och anteckningar använder fortsatt ordmatchning. Högst sex källutdrag väljs som standard. Modellöversikt begränsas till 2 400 tecken och objektutdrag till 1 800; PDF-utdrag har sin befintliga gräns. Generell svensk språkförståelse ingår inte.

**Strukturerat IFC-index, D-083:** `manifest.semanticIndex` schema 1 innehåller alla `IfcProduct`, även produkter utan representation eller lyckad triangulering. Renderingslistan `manifest.objects` och mesh-artefakten innehåller fortsatt enbart renderbara objekt; semantiken dupliceras inte i geometriartefakten. `coverage:ifc-products` anger produktinventering, medan `propertyCoverage:supported-ifc-properties` anger avgränsat egenskapsstöd. `inventoryComplete` och varningar redovisar identitets-/extraktionsproblem. Detta är inte ett fullständigt IFC-schema eller ett bevis på korrekt modellinnehåll.

Indexet bevarar skalärtyper, Pset-/Qto-sökvägar, ärvda typegenskaper med förekomstens värde som överordnat samt containment-, aggregate-, typ-, grupp-/system- och materialrelationer. Identiska upprepade egenskaper förenas; motstridiga värden på samma sökväg bevaras som tvetydiga. Enhet hämtas från egenskapen eller dess deklarerade projektenhet. Kända multiplikativa SI-/konverteringsenheter får separat SI-värde; saknad, okänd, härledd eller offsetbaserad enhet ger ingen gissad omräkning. Ett numeriskt värde utan enhet blir inte dimensionlöst. IFC:s uttryckliga count-/ratio-typer kan däremot ha enheten `1`.

`structuredQuery` i sök-/chattrequest kan filtrera objektklass, exakt vånings-ID, typade egenskaper och relationsmål. Antal och summor beräknas över alla matchande indexobjekt i det frysta urvalet före källistans limit. Identiteten är filversion + indexgeneration + objekt-ID; samma GUID i olika discipliner slås inte ihop till ett byggnadsantal. Summering kräver exakt egenskapssökväg och kompatibla SI-värden. Saknade, okända eller tvetydiga värden och ofullständig täckning redovisas, inte som verifierade totaler. Enkla svenska antalfrågor och summor med exakt sökväg kan tolkas lokalt; okända avgränsningar ger ett förtydligande. Beräkningsresultat, fråga och täckning sparas med meddelandet och besvaras lokalt utan AI-beräkning.

Äldre generationer får read-only-adaptern `coverage:manifest-only` och okända egenskapsenheter. `python -m workspace.index_models` inventerar utan ändring; `--apply` extraherar originalets semantik och publicerar en ny generation med samma hashkontrollerade mesh. Originalhash, pågående jobb och aktuell generation kontrolleras; en konkurrerande publicering ersätts inte. Gamla generationer och deras citationer bevaras. Nya importer får indexet automatiskt; importens tidigare krav på användbar mesh består. [Kontrakt och drift](data-and-api.md), [utveckling](development.md), [verifiering](verification.md).

`search.freeze_scope` kopierar exakt filgeneration, modellmanifest, chunkinnehåll och anteckningsrevisioner före `rank_frozen`. Nuvarande problem-/anteckningstext och PDF-kommentarer söks med egna `entityRevision`-källor; bilageinnehåll indexeras inte. `includeNotes` väljer anteckningar. `noteScope:linked` kräver uttrycklig koppling till valt underlag; `project` inkluderar även Ej placerade i byggnaden. Explicit `versionIds:[]` ger inga källor. `objectRef` validerar modellversion/generation/objekt inom filurvalet och begränsar anteckningarna till verkliga objektlänkar. Dokumenttext vid objektsökning kräver underlagslänk och ska fortfarande ingå i valt filscope. D-083:s beräkningar använder samma frysta urval och breddar det inte.

D-070 filtrerar vanliga svenska frågeord före ordmatchning. Gemener `du` ska inte träffa den tekniska egenskapen `DU`; uttryckligt versalt `DU` kan fortfarande sökas. Sju uttryckliga rörformer lägger till `IfcPipeSegment`/`IfcPipeFitting` som söktermer utan att ta bort de svenska orden. Scope, frysta källor, ordpoäng och högst sex träffar består. Detta är en avgränsad lexikal rättning, inte generell språk-/IFC-förståelse; [körbevis](verification.md#d-070--svenska-rörfrågor-22-oktober-2026).

Modellkällor och nya modellplatser binder `indexGenerationId`; manifest/artefakt kan öppnas med `generationId`. Oföränderliga manifest sparas i `Generation.config.manifest`, medan `Version.manifest` är aktuell projektion. Reindexfel eller pågående reindex tar inte bort en tidigare färdig generation från standardurvalet. Objektutdrag kan sakna navigeringspunkt; modelldata utan punkt är ingen verifierad problemplats. Legacy-modellkälla utan generation visas som sparat utdrag/original med okänd konverteringsgeneration.

[Den källbelagda BIM-RAG-analysen](bim-rag-analysis.md) är en tidigare analys. D-083 utökar D-059:s modellmetadata med separat IFC-extraktion och strukturerade beräkningar; hybridindex och fullständiga IFC-relationer återstår. Äldre generationer utan nytt index ser fortfarande endast konverterade manifestobjekt. Våningsantal gäller respektive modells registrerade IFC-våningar och summeras inte till ett deduplicerat byggnadstal över discipliner.

`WORKSPACE_AI_MODE=sources` är standard. Chatten lämnar då tydligt märkta lokala källutdrag, eller anger att underlaget inte räcker. Ett sådant svar är inte AI-genererat. API-nyckel ensam aktiverar inte molnanrop.

I uttryckligt `openai`-läge skickar chatten frågan, tidigare användarfrågor och denna frågas frysta källutdrag till OpenAI. Tidigare assistentsvar återanvänds inte i prompten: de kan innehålla text utanför nytt scope och deras källnummer gäller ett annat svar. Full historik finns kvar i databasen/UI. Rapportanalys skickar avgränsade textutdrag; ritningsanalys skickar en renderad bild av vald sida. Modellnamn kommer från serverkonfigurationen. Live-anrop, kontobehörighet, kostnad och kvalitet hos externa modeller har inte verifierats av den lokala testsuiten.

Chattvägen skickar ingen modellvy, skärmbild eller geometri och utför ingen kollisionsanalys. D-069 tar bort det lokala startscriptets hårdkodade `sources`; [konfiguration och omstart](development.md#konfiguration) styr aktivering, med separat [körstatus](verification.md#d-069--ai-läge-från-konfiguration-22-oktober-2026).

Servern lagrar meddelanden, status, request-ID, versionsscope, generationer och citationer. Historik och vald problemrevision fryses vid requeststart. Vald problemkontext innehåller användarens titel, beskrivning, status, plats och källreferenser, tydligt skilda från verifierad analys. Utelämnad versionslista väljer alla aktuella färdiga dokument-/modellrevisioner i byggnadens oarkiverade projektinnehåll, även med valt problem. Explicit lista vinner; `[]` ger inga källor. Bilagors text läses inte automatiskt in. Requestskapandet serialiseras per konversation för säkra samtidiga återförsök. Dokument- och modelltext behandlas som underlag, aldrig som applikationsinstruktioner. Stoppa svar sparar `interrupted`; sena skrivningar får inte återöppna ett terminalt meddelande. Ett redan färdigt svar förblir `completed`. Vid nätfrånkoppling kan upptäckt och stängning av ett pågående externt anrop dröja till nästa streamsteg; HTTP-abort bevisar inte omedelbart stopp hos leverantören.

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

Rapportanalys skapar beständiga problemförslag med källsida och initialt okänd plats. Standardläget söker efter brist-/riskord och märks `local-keyword-review`. Valfritt OpenAI-läge kräver att varje föreslaget citat kan beläggas i källutdraget. Användaren kan korrigera, placera, avvisa eller godkänna. Godkännande serialiseras och kan återförsökas utan dubbla problem.

Modell från ritning är ett **avgränsat genomförbarhetsprov**: en kalibrerad sida, synliga segment och angiven höjd. Standardläget spårar verkliga PDF-vektorlinjer och märks `pdf-vector-trace`, utan AI-anspråk. Valfritt bildbaserat AI-läge ger segmenthypoteser som måste granskas. Varken läge rekonstruerar dolda installationer eller garanterar att en ritningslinje är en vägg.

Modellförslag har en dold, arkiverad förhandsvisningsmodell. Geometriredigering skapar en ny oföränderlig meshversion; källa, sidmått, skala och proveniens får inte skrivas om. Godkännande visar modellen i arbetsytan. Tidigare förhandsvisningar och original finns kvar. Ett förslag är inte en verifierad relationshandling eller fullständig BIM-rekonstruktion.

## Import, backup och verifiering

Legacy-importens standard är read-only-inventering. Endast `--apply` kopierar till ny lagring och köar färsk extraktion. Gamla embeddings eller påhittad revisionshistorik importeras inte. Källfilens hash kontrolleras efter kopiering; förändrat original under kopiering avvisas. En mapping binder källdatabasens identitet, äldre dokument-ID och filhash till ny version. Import av samma kombination hoppas över. Ett senare ändrat original får i nuläget ett nytt Document, inte automatisk sammanslagning med tidigare import.

Backup läser en transaktionellt konsekvent databasögonblicksbild och alla schemadefinierade blobreferenser. Original och artefakter kontrolleras mot lagrade hashvärden. Restore kräver tom rot och tom måldatabas, rätt tabelluppsättning, exakt uppsättning refererade filer och giltiga checksummer före datainläsning. Restore startar inte automatiskt worker; beständiga jobb och deras lease följer med och återhämtas av kön vid senare körning.

Fokuserade tester finns för [versioner/API/racefall](../bim-main/backend/tests/test_workspace.py), [IFC](../bim-main/backend/tests/test_model_conversion.py), [AI-validering](../bim-main/backend/tests/test_intelligence.py), [backup/lager](../bim-main/backend/tests/test_maintenance.py) och [legacy-import](../bim-main/backend/tests/test_legacy_import.py). Syntetiska tester mot SQLite och lokal PostgreSQL är genomförda. De bevisar inte live-AI, live-S3, produktionsdrift eller kundmodellernas kvalitet.

`SITE_PASSWORD` är en gemensam installationsgrind. Ingen användaridentitet, organisationsisolering eller RBAC finns. Alla inloggade delar åtkomst till installationens byggnader. Servern kontrollerar relationer mellan byggnad, version, källa och problem; det ska inte beskrivas som individuell behörighetskontroll.

## Native PDF-runtime

`pdf_engine.py` stänger av oanvänd layoutinference och ONNX-telemetri. PDF-/IFC-barnprocessen skriver och fsync:ar sitt resultat efter stängda filer och avslutas uttryckligen; förälderns timeout och generationspublicering gäller fortfarande. Detta undviker en observerad ONNX shutdown-loop efter redan färdig PDF-extraktion; D-048 och verifieringsprotokollet beskriver felet.

## Verkliga sökfall, D-076

`chat_evidence.issue_statuses` filtrerar igenkända ärendelistor före antal/limit. `search._query_terms` normaliserar avgränsade svenska dörr-/fönster-/rums-/väggord till IFC-typer samt rörformer till `rör`. Generiska IfcFlowSegment omklassas inte. Detta utökar lexikal sökning; det inför ingen generell språkförståelse eller helmodellberäkning.

PDF-sökningen behåller frysta textblocks hela innehåll, även de sista 200 överlappstecknen. En träff ger också lägre rankad kontext från samma fysiska sida, så en rubrikträff kan följas av sin fortsatta anmärkning. Varje källa behåller eget chunk-ID, revision, generation och sida; andra sidor tillkommer inte utan egen träff. Samma totala limit gäller, så långa sidor/rapporter kan fortfarande vara ofullständigt representerade. Vanliga `finns`/`många` filtreras som frågeord. [Verkliga bevis och begränsningar](real-buildings-verification.md).

## Sidbundna planritningar, D-084

plan_pages.py validerar byggnad, dokument, färdig PDF-version, verklig sida och registrerade våningar före skrivning. Dokumentlås serialiserar ändringar även på SQLite. Entity(kind=planPage) är aktuell head; history bevarar snapshotar. Borttagning behåller inaktiv head och revisionsnummer. service.document_json exponerar planPages; schema 2 och befintlig backup/restore återanvänds. Plansidesmetadata blir inte automatiskt chattkälla. [Kontrakt](data-and-api.md#säker-sidkoppling-för-planritningar-d-084).

## Modellanalys och strikt parser, D-091/D-092

`ifc_parser.open_ifc` används av konvertering och geometrisk analys. Källhash och parserprovenance följer manifest/rapport. NUL-skadad STEP ger ett explicit korruptionsfel; partiella modeller accepteras inte som reparation. Dental får separata källbelagda disciplinexporter med egna revisioner.

`model-analysis` använder befintlig jobbkö, frysta generationer och tidsbegränsad barnprocess. `model_analysis_jobs` validerar källor och publicerar rapport/granskningsförslag under claim-lås; avbrutna resultat publiceras inte. Ingen direkt ändring av sparade problem. [Metod, täckning, rörmätning och källkedja](model-analysis.md).


## Rapportanalysens täckningskvitto, D-103

`intelligence.analyze_report` returnerar validerade förslag samt faktisk skickad teckenlängd per källblock. Efter D-106 måste alla delar lyckas; citat valideras i respektive dels faktiska segment. Identiska citat/titlar/beskrivningar på samma revisions-/generationsbundna sida dedupliceras, medan olika fynd bevaras. Citat kontrolleras mot skickat prefix, och ett ofullständigt leverantörssvar avvisas. `worker.process_analysis` läser jobbets frysta generationers sidmetadata och text; `report_coverage` bygger sid-/blockräknare och begränsningar. Kvittot sparas atomiskt med förslagen även när fyndlistan är tom. Lokal nyckelordssökning läser alla block även när fyndlistans gräns nåtts och redovisar bortfall av matchningar separat.

D-106 ersätter totalgränsen med automatisk delning av all indexerad text. Högst tre anrop pågår samtidigt per jobb; varje del innehåller upp till 40 segment om 1 800 tecken. Långa block delas med 200 teckens överlapp. Fler anrop innebär högre kostnad och längre total tid för stora rapporter. Generationsmetadata saknas för vissa äldre index; de får okänd extraktionstäckning. [Fullt kontrakt](data-and-api.md#rapportanalysens-täckning-d-103).
