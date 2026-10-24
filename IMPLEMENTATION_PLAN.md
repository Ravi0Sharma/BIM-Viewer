> **Implementationsstatus 2026-10-22:** Ny workspace-pilot är byggd med PDF/IFC, beständig versionslagring/jobb/chatt/problem, ritverktyg, mätning, jämförelse och granskningsbara förslag. Planen nedan bevarar planeringsunderlaget. Den äldre appkoden som planen jämför med raderades genom [D-119](docs/repo-audit.md); ”befintlig” och ”nu” i migrationsavsnittet avser planeringsdatumet. Faktiska avvikelser: egen DB-kö i stället för Procrastinate, IfcOpenShell → mesh-JSON i stället för xeoIFC, lexikal första sökning och avgränsat schematiskt ritningsprov. [Beslut D-040–D-047](docs/decisions.md), [aktuell kravstatus](docs/traceability.md) och [körd verifiering](docs/verification.md) styr vad som faktiskt är levererat. Kundmodellskvalitet, liveAI/S3, containerdrift och full produktionshärdning är inte verifierade.

# Implementationsplan för BIM arbetsyta och backend

Planeringsdatum: 22 oktober 2026.

Bygg vidare på befintlig React och FastAPI. Frontenden ska vara en enkel arbetsyta med dokument och modell till vänster och beständig chatt till höger. Backend ska äga dokumentversioner, modellkonvertering, sökning, sparade problem och AI-jobb. Teknikvalet ska bedömas efter arbetet för hela kedjan, inklusive licenser och drift.

Första leveransen ska låta användaren öppna ett problem, se dess plats och läsa exakt det underlag som bedömningen bygger på. Kraven finns i [req.md](req.md). Den bifogade skissen styr arbetsytans utseende; [DESIGN.md](DESIGN.md) beskriver en äldre landningssidereferens.

## Leveranser och avgränsning

| Leverans | Innehåll |
| --- | --- |
| Första fungerande helflödet | Byggnad, PDF-versioner, indexeringsstatus, sparad dokumentchatt, klickbara källor och problem placerade på ritning. |
| Kärnpilot | Även flera BIM-modeller, våningar och discipliner, förstapersonsvy, problempins, bilagor och återställning av sparad modellvy. |
| Utökad pilot | Även PDF-kommentarer, ritverktyg, kalibrering, längd, area, omkrets, objekträkning, revisionsöverlagring och granskning av problem som AI föreslår från rapporter. |
| Separat genomförbarhetsprov | Skapa en modell från ritningar. Provets resultat avgör format, kvalitetsnivå och fortsatt arbetskalkyl. |

Kalkylen utgår från en privat installation för ett team med gemensam projektåtkomst, desktop som huvudplattform och representativa underlag som kan användas vid utveckling. Mobil får anpassad navigation; full mobil redigering och gångnavigation ingår inte i första piloten. Separata kundorganisationer, avancerade behörighetsroller, samtidig samredigering och komplett offlinearbete behöver egna etapper.

## Teknikval för hela kedjan

| Del | Rekommenderat val | Skäl och konsekvens |
| --- | --- | --- |
| Frontend | Behåll React, TypeScript och Vite. | Befintlig dokumentchatt och PDF-visning kan utvecklas vidare. |
| Arbetsyta | En WorkspaceProvider med reducer och små komponenter. | Flikar, urval och visningstillstånd behöver en gemensam källa; en större stateplattform behövs inte från början. |
| PDF | Behåll react-pdf och PDF.js, komplettera med ett separat lager för annotationer. | Originalfilen förblir oförändrad. Samla sidtransformer för rendering och pekarinteraktion på ett ställe. |
| Modellvisare | Xeokit SDK som förstahandskandidat bakom ModelAdapter. | Eget React-gränssnitt enligt skissen. Lås motor efter prov av importer, koordinater, funktioner och licenskostnad. |
| API | Behåll FastAPI som en applikation med separata moduler. | Samma kodbas för dokument, modeller, problem och chatt; ingen uppdelning i flera domäntjänster. |
| Databas | PostgreSQL för den delade piloten, med versionshanterade migrationer. | Samma databas för appdata och beständiga jobb. Befintlig SQLite används som migrationskälla och blir inte en andra databas i drift. |
| Bakgrundsjobb | En workerprocess med PostgreSQL-baserad kö, preliminärt Procrastinate. | En etablerad kö för Python undviker en egen lås- och retryimplementation och ytterligare köserver. |
| Filer | BlobStore med lokal disk i utveckling och ett S3-kompatibelt objektlager i drift. | API och worker får samma tillgång till original och artefakter utan att dela containerdisk. |
| AI och sökning | Behåll befintlig integrationskod där den passar; flytta till egna moduler. | Modellnamn, indexgeneration och parserkonfiguration blir konfiguration och sparad metadata. |

[Procrastinate](https://github.com/procrastinate-org/procrastinate) är en PostgreSQL-baserad uppgiftskö för Python med stöd för återförsök. Kontrollera versionskompatibilitet i första teknikprovet och lås beroendena för den valda miljön.

```mermaid
flowchart LR
  U[React arbetsyta] --> A[FastAPI]
  U --> V[PDF.js och modellvisare]
  A --> D[(PostgreSQL)]
  A --> F[(Original och artefakter)]
  A --> Q[Beständig jobbkö]
  Q --> W[Worker]
  W --> D
  W --> F
  W --> C[Vald modellkonverterare]
  W --> P[Textutvinning och AI]
  A --> S[Chatt och sökning]
```

Samma backendrepo körs som API och worker med olika startkommandon. Modellkonvertering körs som underprocess med den runtime som vald konverterare kräver. Separata workerresurser ska hindra en tung IFC-import från att blockera chatten.

## Val av modellmotor och konvertering

Prova xeokit först. Använd SDK:t i vår ModelViewport och använd det färdiga BIMViewer-projektet som funktionsreferens. BIMViewer bygger själv innehåll i sina DOM-behållare; direkt SDK-integration bedöms ge bättre kontroll över vår React-layout. Xeokit erbjuder flera modeller, objektval, våningsstruktur och BCF-vyer. Se [BIMViewer](https://github.com/xeokit/xeokit-bim-viewer) och [integrationskoden](https://github.com/xeokit/xeokit-bim-viewer/blob/master/src/BIMViewer.js).

Konverteringen hör till backendkedjan. För xeokit provas xeoIFC CLI till XKT och metadata. Den officiella dokumentationen beskriver Linux-stöd, direkt XKT-export, GUID:er, objektstruktur och separata licensvillkor för produktion. Det är en kandidat som ska verifieras med våra filer och vår containerarkitektur. [xeoIFC CLI](https://github.com/xeofoundry/xeoIFC/blob/main/converter/README.md).

Den äldre vägen via GLB, metadata och xeokit-convert är reservväg om den valda konverteraren kräver det. xeokit-converts dokumentation märker dess direkta IFC-import som alpha och anger begränsningar för property sets. Den vägen ska därför inte vara ett obeprövat antagande i kalkylen. [xeokit-convert](https://github.com/xeokit/xeokit-convert).

Xeokit-repot anger AGPL-3.0 och kommersiella licensalternativ. Budgetera viewer-SDK och eventuell konverterarlicens separat; anta inte att en licens täcker båda. [Xeokit licensinformation](https://github.com/xeokit/xeokit-bim-viewer#licensing--commercial-use).

That Open Components och Fragments är alternativet om xeokitkedjan inte passar ekonomi, kvalitet eller distribution. Fragments har en IFC-importör och anger MIT-licens; serverkonvertering behöver också en verifierad runtime. Kontrollera den faktiskt använda beroendekedjan vid val. Se [Fragments](https://github.com/ThatOpen/engine_fragment), [importexempel](https://github.com/ThatOpen/engine_fragment/blob/main/packages/fragments/src/Importers/IfcImporter/example.ts) och [Components licens](https://github.com/ThatOpen/engine_components/blob/main/LICENSE.md).

Första teknikprovet ska ge ett motorbeslut, en fungerande konverteringskedja och uppmätta driftbehov. Bygg därefter endast en motorintegration. ModelAdapter är ett litet gränssnitt för laddning, urval, synlighet, kamera och pins; det är inte ett krav på att hålla två motorer i drift.

Godkänn ett spår först när arkitektur, ventilation och VS/VA ligger rätt tillsammans, förväntade våningar och objektmetadata finns, ett problem kan sparas och återöppnas på samma plats och en trasig import lämnar föregående färdiga modell användbar. Mät konverteringstid, toppminne, artefaktstorlek, laddning och objektval på målmaskinen. Sätt storleksgränser utifrån mätningen.

## Återanvändning från byggprojekten

Portera små rena regler och testhjälpare från de nya implementationerna i `../bygg/rebuilds`. Anpassa dem till våra TypeScript-typer och serverkontrakt. Deras syntetiska modeller och lokala tjänsteadaptrar ger exempel på klientbeteenden; de ersätter inte provet med riktig IFC-import och vår backend. Analyskartorna i `../bygg/analysis` används för förklaringar och källspårning.

| Underlag | Konkret användning i vårt projekt | Etapp |
| --- | --- | --- |
| Dalux [selection-task.mjs](../bygg/rebuilds/dalux/src/selection-task.mjs), `registrationSnapshot` och `assignLocation`, samt [scene.mjs](../bygg/rebuilds/dalux/web/scene.mjs), `captureJPEG`. | En liten helper fryser problemplats, modellrevisioner, kamera och filter före asynkront arbete. Verifiera att eventuell platsbild kommer från samma vy i vald SDK. | 2 och 4. |
| Dalux [documents.mjs](../bygg/rebuilds/dalux/src/documents.mjs), `attachRevision`, och [outbox-engine.mjs](../bygg/rebuilds/dalux/src/outbox-engine.mjs), `enqueue` och `process`. | Skilj befintlig dokumentreferens från ny filbilaga. Frys inskickat innehåll och visa sparad först efter beständig serverkvittens. Backend får egen idempotens för tappade HTTP-svar. | 1, 2 och 4. |
| Deta [shell.mjs](../bygg/rebuilds/deta/src/shell.mjs), `guarded`, `reportDirty` och `cleanRevision`, samt [app.mjs](../bygg/rebuilds/deta/web/app.mjs), `beforeReplace`. | Gemensamt skydd mot att förlora osparat arbete och kvittens av exakt den arbetsrevision som skickades. Behåll senare redigeringar och deras ångrahistorik. | 2 och 5. |
| Viewer [lifecycle.mjs](../bygg/rebuilds/dalux-bim-viewer/src/lifecycle.mjs), `beginImport` och `completeImport`, samt [documents.mjs](../bygg/rebuilds/dalux-bim-viewer/src/documents.mjs), `DocumentSession`. | Förbered och validera ny källa innan den blir aktiv. Separera laddningsgeneration, tillgängliga artefakter och fungerande renderare. Sen completion får inte återuppliva en lämnad vy. | 2 och 3. |
| Viewer [selection.mjs](../bygg/rebuilds/dalux-bim-viewer/src/selection.mjs) och [web/app.mjs](../bygg/rebuilds/dalux-bim-viewer/web/app.mjs), `connectModelControls` och storleksobservation. | Lås beteendet för ytträff, snitt, döljning, klick kontra drag, navigationsfokus och ändrad panelstorlek. Använd SDK:ns rendering och picking. | 0, 3 och 4. |
| Dalux [state-codec.mjs](../bygg/rebuilds/dalux/src/state-codec.mjs), `assertPersistable`. | Överför principen att ogiltiga koordinater avvisas före sparstatus. Våra schemas validerar finita tal och dimensioner; binärdata går genom fillagringen. | 1–6. |
| Deta [revision.test.mjs](../bygg/rebuilds/deta/test/revision.test.mjs), `deferred`, och [platform.mjs](../bygg/rebuilds/deta/src/platform.mjs), `FakeClock`, samt gemensamt [granskningsprotokoll](../bygg/rebuilds/REVIEW-PROTOCOL.md). | Små styrbara testhjälpare för sena svar och timeout. Koppla varje kritiskt krav till ett faktiskt resultat i vår app. | Första batchen och löpande. |

Den egna RGB-renderaren, raycastern, Electron-/Androidvärdarna, filtokenregistret och klientens lokala outbox stannar som referenser. Vår app använder vald modellmotor, FastAPI och serverlagring. Deta bakar dessutom markeringar i PDF vid vanlig Save; vårt annotationslager ska förbli separat och redigerbart. Referenstester anpassas till projektets egna låsta testberoenden och får inga hårdkodade sökvägar till byggmappen.

## Ansvar mellan frontend och backend

| Frontend | Backend |
| --- | --- |
| Flikar, panelbredder, zoom och aktuell kamera. | Byggnader, våningar, discipliner och register. |
| Rendera PDF och modell, välja objekt och flytta markörer. | Oföränderliga versioner, originalfiler, metadata och viewerartefakter. |
| Omedelbar förhandsvisning när användaren ritar eller mäter. | Validera och spara annotationer, kalibrering och slutliga mått. |
| Visa problemkort, bilagor och sparstatus. | Spara problem, platsankare, kameravy, bilagor och källor. |
| Visa svar, källor och jobbstatus. | Söka i rätt underlag, spara chatt och källbindningar samt köra tunga jobb. |
| Granska, flytta, godkänna och avvisa förslag. | Spara AI-förslag och skapa godkända objekt atomiskt. |

UI-sparningar använder API:t. Lokal lagring används för panelinställningar och återställbara utkast; den blir inte en parallell projektdatabas. Visa Sparar, Sparad eller Kunde inte spara och behåll utkastet vid fel. Uppdateringar av samma objekt använder en ändringsrevision så att en gammal sparning ger 409 i stället för att skriva över senare arbete.

En gemensam Spara/Kassera/Avbryt-regel används när flikstängning, dokumentersättning eller byggnadsbyte annars skulle kasta ett osparat problem, en annotation eller ett mått. Byte till en bevarad flik behöver ingen dialog. Sparfel eller en ny ändring under väntan håller utkastet kvar. Webbläsarens stängningsvarning är en reserv; egen asynkron sparning sker medan arbetsytan fortfarande är öppen.

En sparning fångar objekt-ID, versionId, serverns ändringsrevision, lokal draftRevision och payload. Kvittensen bekräftar just den kopian. Ny edit, undo eller redo under väntan får inte raderas eller felaktigt markeras som sparad. Vanlig Save tömmer inte annotationslagret eller senare ångrahistorik.

ModelAdapter får en laddningsgeneration och ett kontrollerat byte av aktiv källa. Misslyckad eller avbruten laddning behåller föregående fungerande vy. Lyckat byte av byggnad eller modellrevision rensar gammalt objekturval, snitt och objektspecifika filter. Återställning av kamera kräver matchande modellrevisioner och koordinatram, även om byggnads-ID är samma.

Dolda eller bortklippta ytor ska inte kunna väljas genom canvasklick. Objektidentitet och plats måste komma från samma faktiska ytträff. Nytt urval tömmer gammal objektmetadata; en känd punkt kan sparas utan GUID om objektkopplingen saknas. Ett nytt 2D-ankare bär inte kvar föregående 3D-objekt. Bakgrundsklick behåller urval; Rensa val tar bort det uttryckligen.

Dragning, panorering och avbrutna pekargester skapar inga nya problempins. Modellens tangentbordsnavigation gäller endast när modellvyn har navigationsfokus; textinmatning i chatten ska aldrig flytta kameran. Viewport följer behållarens storlek när chattbredd eller paneler ändras. Förlorad grafikkontext ger ett avgränsat modellfel och återhämtningsväg medan dokument och chatt fortsätter fungera.

## Datamodell och identiteter

| Objekt | Viktiga fält och relationer |
| --- | --- |
| Project, Building, Level | Interna ID:n, namn, tillhörighet och våningshöjd när den är känd. |
| Document | Stabil dokumentidentitet inom byggnaden, typ, disciplin och valfri våningskoppling. |
| DocumentVersion | Eget ID, dokument-ID, revisionsbeteckning, filhash, lagringsnyckel, skapandetid, filstatus och indexstatus. |
| DocumentPage | Version, sidnummer, sidmått, CropBox och rotation. |
| IndexGeneration, Chunk | Dokumentversion, parser/chunker/embeddingkonfiguration, sida, text och vektor. |
| Model, ModelVersion | Stabil modell, disciplin, originalfil, revision, konverteringsversion, enhet, koordinattransform och artefaktmanifest. |
| Issue, IssueLocation, Attachment, IssueSource | Beskrivning, status, typat platsankare, sparad vy, bilagor och versionsbundna källor. |
| Annotation, Calibration, Measurement | Dokumentversion, sida, geometri, kalibreringsrevision och validerat resultat. |
| RevisionAlignment | Två bestämda dokumentversioner och sidor samt transform mellan deras sidrymder. |
| Conversation, Message, Citation | Byggnad, meddelandestatus, fryst källscope och exakta versionsbundna hänvisningar. |
| Job, Proposal | Jobbtyp, indata, status, försök, resultat och granskningsstatus. |

Filnamn är visningstext. Ny uppladdning väljer antingen ett nytt dokument eller en ny version av ett befintligt dokument. Original och färdiga artefakter ändras aldrig på plats. En ny bearbetning skapar en ny generation; filhash, motorversion och konfiguration identifierar återanvändbara resultat inom rätt åtkomstscope.

Fyra identiteter har olika uppgifter: versionId/indexGenerationId anger underlaget, entityRevision styr serveruppdatering, draftRevision räknar lokala redigeringar och viewEpoch/requestId identifierar en viss laddning eller interaktion. A → B → A måste få en ny laddningsidentitet även om versions-ID åter är A. Två klick på samma källa får olika request-ID, så ett sent highlightresultat inte ersätter det senaste.

En citation innehåller minst documentId, versionId, indexGenerationId, page, chunkId och excerpt. Ett svar från revision A fortsätter öppna A efter att B har blivit aktuell. Backend bestämmer tillåtna dokumentversioner och indexgenerationer när svaret startar och sparar dem med svaret. Ett senare versionsbyte ändrar inte pågående eller historiska svar. Omindexering skapar nya chunks; generationer och chunks som historiska svar hänvisar till bevaras.

PDF-geometri lagras i en dokumenterad sidrymd i PDF-punkter. Lås sidnumrering, origo, axelriktning, CropBox, UserUnit och hantering av rotation i schemas innan ritverktyg byggs. API-sidor är 1-baserade. PDF.js viewporttransform används vid visning och inverteras vid pekarinteraktion; sidans enhet och boxoffset hanteras i samma koordinatadapter. Kalibreringen hör till exakt sida och version. Backend räknar slutlig längd, area och omkrets från geometrin och sparar vilken kalibreringsrevision som användes. Ny kalibrering markerar tidigare mått för omräkning; ingen historisk ändring sker tyst.

Modellankare använder modelVersionId, IFC GlobalId när det finns och en lokal punkt i modellens koordinatsystem. Modellens transform ger byggnadens gemensamma koordinater. Kontraktet anger matrisriktning modelToBuilding, enhet, axlar och gemensamt origo; enhetsomräkning och eventuell stor georeferensoffset får inte tillämpas två gånger. Sparad kamera, projektion och snitt använder en uttrycklig koordinatram. Spara också vilka modellrevisioner och filter som behövs för vyn; en BCF-vy ensam identifierar inte alla laddade modeller.

Koppling mellan en PDF-sida och en modell kräver egen inpassning. Om den saknas visas problemet i den vy där positionen faktiskt är känd. Vid ny modellrevision kan samma GUID användas som kandidat för överföring, men en gammal problemplats flyttas inte automatiskt.

När användaren registrerar ett problem fryses plats och vy före första asynkrona steg. En eventuell platsbild ska motsvara den frysta vyn även om kameran sedan flyttas. Bildfel bevarar utkastet med synligt fel. API:t validerar att punkter, kameror, kalibreringar och matriser har rätt dimensioner och finita värden före commit.

Bilagor är antingen documentVersionReference eller uploadedBlob. En befintlig PDF-revision länkas direkt. Samma revisionsreferens läggs inte till två gånger; två avsiktligt valda revisioner av samma dokument får båda finnas. En ny fil behöver en färdig blobbindning och egen uppladdningsstatus innan den visas som sparad bilaga.

Vanlig problemregistrering använder ett stabilt createRequestId för ett fryst inskickat innehåll. Backend sparar unik nyckel inom projektet och returnerar samma problem vid återförsök efter tappad kvittens. Samma nyckel med annat innehåll avvisas. Detta skydd ligger på servern och kräver ingen separat klientkö.

## Import och beständiga jobb

PDF-flöde: uppladdning → oföränderlig originalfil → versionspost och jobb → sidkontroll och textutvinning → chunks och embeddings → validering → sökbar indexgeneration.

Modellflöde: uppladdning → oföränderlig IFC-version → konverteringsjobb → XKT eller valt viewerformat → metadata och koordinatkontroll → publicerat manifest → modellversion klar för visning.

En fil kan vara tillgänglig för visning innan den är sökbar. UI visar därför filstatus och indexstatus separat. Ny aktuell sökversion aktiveras först när bearbetningen lyckats. Publiceringen använder versionsordning och villkorad atomisk uppdatering: ett långsamt V2-jobb får inte ersätta V3 som aktuell när V3 redan är klar. Samma skydd gäller modellmanifest och omindexering. Historiska versioner kan bearbetas utan att bli aktuella. Vid fel finns föregående färdiga version kvar.

Jobb har queued, running, succeeded, failed och cancelled samt steg, försök och felkod. Jobben får tids- och minnesgränser och kontrollerade återförsök. Publicering av resultat är idempotent och avbrutna jobb får aldrig märka halvfärdiga artefakter som färdiga. Skapandet av versionspost och köläggningen ska vara transaktionellt samordnade.

Procrastinate äger köläggning, körförsök och återförsök. Appens Job är en API-projektion med domän-ID, köjobb-ID, bearbetningssteg och artefaktgeneration. En adapter översätter körstatus; bygg inte en andra oberoende retrykö. Vid workeromstart stäms avbrutna körningar av mot kön och publicerade generationer så att running inte blir permanent utan aktiv körning.

HTTP-uppladdningen returnerar 202 med versionId och jobId. Jobbstatus pollas till att börja med; befintlig SSE behålls för chattsvar. Originalfiler strömmas till lagring med storleksgräns. Modellkonverteraren får en egen containerkonfiguration för vald binär eller Node/WASM-runtime; dagens Python-image ska inte antas innehålla den.

## Föreslagna API kontrakt

Alla vägar ligger under /api. Byggnads- och projekttillhörighet valideras på servern även när klienten skickar ett direkt versions- eller objekt-ID.

| Kontrakt | Innehåll |
| --- | --- |
| GET /buildings/{id}/workspace | Register, våningar, discipliner och tillgängliga versioner. |
| POST /buildings/{id}/documents | Nytt dokument med första filversion; returnerar jobb. |
| POST /documents/{id}/versions | Ny filversion; gammal version bevaras. |
| GET /documents/{id}/versions | Versionshistorik och bearbetningsstatus. |
| GET /document-versions/{id}/file | Exakta filbyte eller tidsbegränsad URL efter åtkomstkontroll. |
| GET /document-versions/{id}/pages | Sidmetadata för visare och koordinater. |
| GET och POST /document-versions/{id}/pages/{page}/annotations | Hämta och skapa kommentar eller markering. Uppdatering och borttagning använder objekt-ID och ändringsrevision. |
| PUT .../calibration och POST .../measurements | Kalibrering och slutligt beräknade mått. |
| POST och GET /revision-alignments | Spara och hämta inpassning via baseVersionId, basePage, overlayVersionId och overlayPage. Transformen mappar överlagringens sidrymd till basens sidrymd. |
| POST /buildings/{id}/models och POST /models/{id}/versions | Modellimport med samma jobbprincip som dokument. |
| GET /model-versions/{id}/manifest | Artefakter, formatversion, objektmetadata, enheter och transform. |
| GET och POST /buildings/{id}/issues | Problem med plats, vy, bilagor och källor. PATCH /issues/{id} kräver ändringsrevision. |
| POST /issues/{id}/attachments | Ladda upp och koppla bilaga med tydlig filstatus. |
| POST /buildings/{id}/conversations | Skapa en sparad konversation. |
| POST /conversations/{id}/messages/stream | Validerad fråga och revisionsscope, sparade meddelanden och SSE-svar. |
| GET /conversations/{id}/messages | Återöppna historik och sparade källor. |
| POST /messages/{id}/cancel | Idempotent stoppbegäran. Servern avgör om svaret redan är klart eller avbryts. |
| GET /jobs/{id} och POST /jobs/{id}/retry | Jobbstatus och kontrollerat återförsök. |
| POST /buildings/{id}/analysis-jobs | Starta analys av angivna versioner. |
| GET /analysis-jobs/{id}/proposals och PATCH /proposals/{id} | Återöppna förslag och spara korrigeringar med ändringsrevision. |
| POST /proposals/{id}/accept och /reject | Godkänn exakt den sparade förslagsrevisionen eller avvisa den. Inaktuell revision ger 409. |

Definiera svar och indata i Pydantic/OpenAPI och generera TypeScript-typer för klienten. SSE behåller citations, token, error och done och varje händelse binds till conversationId, messageId och requestId. Servern sparar historiken; klienten skickar inte längre hela historiken som enda källa. Ett avbrutet svar får tydlig interrupted-status och kan läsas efter omladdning. En gammal stream får inte uppdatera en annan konversation eller det senast synliga assistentsvaret.

Dokumentbyte stoppar inte chatten. Stoppa svar skickar en serverbegäran; avbruten HTTP-läsning ensam bevisar inte att serverarbete eller AI-anrop har stannat. En terminal status får inte återöppnas av sena token. Ett svar som hann bli klart före stoppbegäran förblir completed. Deta ger här inspiration till avbrutna operationer och generationsskydd, inte en befintlig chattimplementation.

Paketera PDF.js-worker och nödvändiga stödresurser med frontendens egna låsta beroenden, i samma version som PDF-biblioteket. Anpassa mönstret från [Viewer PDF-integration](../bygg/rebuilds/dalux-bim-viewer/web/app.mjs) och [gemensam tooling](../bygg/rebuilds/tooling/README.md). Undvik att koppla den nya appen till referensprojektets vendor-katalog eller maskinspecifika sökvägar.

## Sökning och AI

### Nästa byggbatch: BIM, anteckningar och utveckling

Användarens precisering den 22 oktober 2026 prioriterar objekt, anteckningar och belagda förändringar samt PDF-ritningar/viktiga filer. **B0–B1 är implementerade enligt D-066–D-068; B2–B5 är fortsatt planerade.** [Byggplanen B0–B5](docs/bim-rag-analysis.md#byggplan-för-objekt-anteckningar-och-utveckling) styr sökutbyggnaden före den äldre generella etappkalkylen nedan. Aktuella körbevis finns i [verifieringen](docs/verification.md#d-066d-068--b0b1-22-oktober-2026).

1. **B0, implementerat:** schema 2 med explicit uppgradering, anteckningsjournal, bevarade modellgenerationer och kompatibel backup/restore. Historik bevaras innan anteckningar blir citerbara.
2. **B1, implementerat:** objektbunden lexikal sökning i modellmetadata och anteckningssnapshotar, typade källor även i sparade problem samt gemensam sökfunktion för chatt/träfflista. Ingen full IFC-semantik eller hybrid utlovas av detta steg.
3. **B2:** läs IFC-semantik separat från mesh; egenskaper/enheter/relationer och beräkningar över hela scope, även objekt utan geometri.
4. **B3:** tidslinje och deterministisk jämförelse av explicit revisionspar; saknad äldre historik och obelagd orsak visas som okända.
5. **B4:** PDF-bilagor, OCR-prov och tydlig format-/extraktionsstatus. Andra format kräver egna adaptrar.
6. **B5:** hybridrankning och jämförelse mot fryst D-059. Inga kvalitetsvinster antas före mätning.

B2 och B4:s extraktionsprov kan börja efter B0:s kontraktslåsning. B4:s sök-/UI-integration kräver B1; därefter kan B2/B4 byggas parallellt. Delade kontrakt har en integratör. Reviewer granskar varje paket mot T17/N01–N08 och T15. Den tidigare persondagskalkylen är inte ett nytt estimat för detta tillägg. Relations-/datakontrakt och godkännandekriterier ägs av [byggplanen](docs/bim-rag-analysis.md#minsta-data-och-källkontrakt), med [kravspårning](docs/traceability.md#objekt-anteckningar-och-utveckling-enligt-d-061d-063).

### Tidigare sökinriktning

Behåll principen med kombinerad text- och vektorsökning. Vid flytten från SQLite till PostgreSQL ersätts FTS5-delen med PostgreSQL-textsökning och explicita kodmatchningar. Den är inte identisk med befintlig BM25 och ska därför jämföras med en fast uppsättning svenska frågor och tekniska koder. Vektorer kan först rangordnas i NumPy över ett begränsat, servervaliderat versionsscope. Inför pgvector om mätningarna visar behov; någon separat vektordatabas behövs inte för första leveransen.

Sökning väljer byggnad och versioner före rangordning. Ett svar ska antingen ha källstöd eller tydligt ange att underlaget inte räcker. Sidkopplingen från parsern kontrolleras mot original-PDF så att ett citat inte får ett felaktigt sidnummer.

Dokumenttext behandlas som underlag, inte som instruktioner för applikationen. Servern äger chattens roller och lagrade historik. Befintlig FFU-inriktad prompt anpassas till byggnad, besiktningsunderlag och versionskontext utan att byta AI-API som ett separat delprojekt.

Rapportanalys skapar först förslag med beskrivning och källsida. Placering föreslås bara när det finns en verifierbar koppling till rum, objekt eller inpassad ritning. Annars blir status Ej placerad. Användaren kan flytta, komplettera, avvisa och godkänna. Godkännande av samma förslag två gånger skapar inte dubbla problem.

Modell från ritningar får ett separat prov på 3–5 persondagar: ett avgränsat våningsplan, angiven skala, uttryckligt objektscope och en korrigerbar modellförhandsvisning. Provet ska ge exempelresultat, feltyper och fortsatt estimat. Dolda installationer som inte framgår av underlaget får inte presenteras som belagda. Full modellgenerering ingår först när provet har visat en användbar metod och fått en egen kalkyl.

## Genomförande och grov arbetskalkyl

Persondagarna nedan är ett planeringsantagande för en erfaren utvecklare som bygger vidare på befintlig kod. De inkluderar frontend, backend och relevant verifiering. De är inte en fast offert. Licensväntan och tillgång till riktiga underlag påverkar kalendern.

| Etapp | Implementation och verifierbart resultat | Beroende | Persondagar |
| --- | --- | --- | --- |
| 0 Teknikprov | Prova xeokitkedjan och vid behov That Open på samma underlag. Kontrollera licensväg, koordinater, metadata och container. Välj en motor. | Riktiga filer och testmöjlighet. | 3–5 |
| 1 Backendgrund | PostgreSQL, migrationer, oföränderliga filer, projekt/byggnad, versionsmodell, beständig jobbkö och PDF-indexering. Misslyckad ny version bevarar gammal. | Datakontrakten kan tas fram parallellt med 0. | 5–8 |
| 2 Dokumentarbetsyta | Flikar, bibliotek, permanent högerchatt, versionsval, sparad historik och exakta källänkar. Gemensamt skydd för osparat arbete och generationsbundna svar. Ett enkelt problem på PDF kan sparas idempotent och återöppnas. | 1. | 4–7 |
| 3 Modellkedja | IFC-uppladdning, konvertering, manifest, ModelViewport, flera discipliner, våningsfilter, objektval och förstapersonsvy. Validera vybyte, gester, navigationsfokus, panelresize och grafikåterhämtning. | 0 och 1. | 5–9 |
| 4 Problem i modell | Pins, informationskort, typade bilagor, källor och fryst plats/kamera med modellrevisioner. Verifiera eventuell platsbild mot vyn och återöppna efter omstart. | 2 och 3. | 4–7 |
| 5 Ritningsarbete | Separata annotationer, fri ritning, kommentarer, ångra/gör om, kalibrering, längd, area, omkrets och objekträkning. Sparning bevarar senare redigeringar och ångrahistorik. | 2. | 6–10 |
| 6 Revisionsjämförelse | Välj revisionspar, inpassa med referenspunkter, justera transparens och återöppna sparad inpassning. Börja med translation, rotation och enhetlig skala. | 5. | 4–7 |
| 7 AI från rapporter | Beständiga analysjobb och granskningsbara problemförslag med källsida. Korrigering, avvisning och idempotent godkännande. | 4 och relevanta delar av 5. | 4–7 |
| 8 Pilot och drift | Testa kritiska helflöden, jobbavbrott, backup/återställning, filåtkomst, regressioner och driftsättning av API och worker. | 1–7; arbete sker också löpande. | 4–7 |

Kärnflödet genom etapp 0–4 uppskattas till 21–36 persondagar före slutlig pilothärdning. Hela utökade piloten genom etapp 8 uppskattas till 39–67 persondagar, ungefär 8–14 heltidsveckor för en utvecklare före reserv. Avsätt cirka 20 procent reserv: ungefär 47–81 persondagar totalt. Modellgenereringsprovet tillkommer, liksom en eventuell fortsatt implementation efter provet.

UI-skal med exempeldata kan göras parallellt med backendgrunden. PDF-verktyg kan utvecklas parallellt med modellkedjan när versions- och koordinatkontrakten är låsta. Parallellt arbete minskar kalendern men tar inte bort integrationsarbetet.

Referensprojekten ger färdiga beteendeexempel och regressionsfall. Kalkylen sänks först när portning och integration har mätts; godkända tester i byggmappen räknas inte som färdig implementation i BIM-projektet. Tilläggen ovan preciserar främst redan planerade etapper.

## Kostnader som ska in i beslutet

| Kostnad | Hur den tas fram |
| --- | --- |
| Utveckling | Persondagar per etapp gånger överenskommen dagskostnad. |
| Viewer och konverterare | Separata licensbesked eller offerter för vald distribution. |
| API och worker | Mät konverteringstid och toppminne; välj storlek och samtidighet därefter. |
| Databas och filer | Ursprungliga byte, alla bevarade revisioner, artefakter, bilagor och backup. |
| Textutvinning och AI | Sidor, anrop och tokenförbrukning. Logga per jobb och dokumentversion. |
| Överföring och underhåll | Modellnedladdningar, byte vid konverteraruppgradering och regressionstest av nya versioner. |

Månadskostnaden består av API, worker, PostgreSQL, objektlager, eventuell licens, dokumentbearbetning, AI och överföring. Sätt ett budgettak för jobb, filstorlek och samtidighet efter etapp 0. Återanvänd framgångsrika artefakter och index när hash och konfiguration matchar. Bekräftade kronor kan räknas först när dagskostnad, licensväg och mätvärden finns.

## Migration från befintlig kod

Befintlig backend har FastAPI, SQLite, PDF-extraktion, embeddings, FTS5 och strömmande chatt. Befintlig frontend har dokumentlista, PDF-textlager och källmarkering. De delarna ger en grund, men revisionsmodellen måste ändras före bred UI-utbyggnad.

Vid planeringsdatumet skrev `/upload` över filer med samma namn före lyckad indexering. `write_index` tog bort tidigare dokument och chunks. En misslyckad uppladdning kunde därför lämna nya filbyte med gammalt textindex, och äldre källhänvisningar saknade en beständig revision. Se [historisk uppladdning och indexering](docs/repo-audit.md#raderingsjournal-äldre-backend).

Genomför migrationen i denna ordning:

1. Säkerhetskopiera ffu.db och tillhörande filer. Skapa fasta exempel för nuvarande chatt och källnavigering.
2. Inför separata moduler, schemas och migrationer utan att skriva om alla befintliga funktioner samtidigt.
3. Importera befintliga dokument till ett uttryckligt projekt och en byggnad. Ge varje tillgänglig fil en första importerad version och innehållshash. Hitta inte på historiska revisionsdatum.
4. Säkerställ att sidtext och index hör till de byte som faktiskt importerats. Om sambandet inte kan styrkas görs ny extraktion och indexering; bara bevisat matchande data återanvänds.
5. Behåll en mappning från gamla dokument-ID:n till importerade versioner under övergången. Återskapa inte äldre överskrivna filer från antaganden.
6. Genomför slutlig import och API-byte under ett kort skrivstopp för gamla uppladdnings- och indexeringsvägar. Koppla klienten till de nya kontrakten och behåll den gamla installationen läsbar för återställning. Verifiera upload, sökning, källor och felvägar innan de gamla skrivvägarna avvecklas.

Lämplig kodindelning är backendmoduler för documents, models, issues, annotations, chat och jobs samt gemensam lagring och databasåtkomst. Frontenden delas i workspace, documents, models, issues och chat. Behåll komponenterna Chat, CitedMarkdown och PDF-hjälpfunktionerna där deras kontrakt fortfarande passar. Ändra samtidigt ViewerTarget, fliknycklar, PDF-filkälla, React-nycklar och text-/rendercachar från enbart documentId till versionId och vid behov page och indexGenerationId. A:s cachade text eller fil får inte återanvändas som B.

## Acceptansfall för leverans

| Flöde | Krav på resultat |
| --- | --- |
| Ny PDF-revision | Ett svar från A öppnar fortfarande A efter uppladdning av B. Misslyckad B-indexering ändrar inte A:s fil eller index. |
| Scope | Samma filnamn i två byggnader blandar inte filer, chunks eller citations. Direkt åtkomst till ID:n följer installationens behörighetsmodell. |
| Sidkällor | Parserns sidkoppling stämmer mot original-PDF, inklusive tomma och skannade sidor. |
| Arbetsyta | Byte mellan PDF och modell bevarar chatten och flikarnas visningstillstånd. Sena laddningssvar byter inte tillbaka aktiv källa. |
| Osparat arbete | Avbryt vid flikstängning eller byggnadsbyte behåller innehåll och vy. Sparfel och ny edit under väntan kastar inte utkastet. A → B → A skyddas mot den första A-laddningens sena svar. |
| Modellimport | Discipliner ligger rätt tillsammans; förväntade GUID:er, våningar, ledningar och egenskaper finns. |
| Modellinteraktion | Dölj eller snitta främre objektet och välj sedan rätt bakomliggande yta. Drag och pointercancel skapar ingen pin. Texten wasd och piltangenter i chatten lämnar kameran stilla. |
| Panelstorlek och grafik | Verkliga klick fungerar vid DPR 1, 1,5 och 2, ändrad chattbredd och återvisad modellflik. Grafikförlust påverkar inte dokument/chatt; nytt objektval fungerar efter återhämtning. |
| Sparat problem | Efter omladdning återkommer rätt revision, punkt, kamera, filter, källor och bilagor. |
| Registrering och bilagor | Kamerarörelse under capture ändrar inte fryst platsbild eller ankare. Tappad kvittens och retry skapar ett problem. Dublettreferens avvisas medan A och B kan bifogas separat. |
| PDF-geometri | Markeringar ligger kvar efter zoom, rotation och återöppning. Känd längd, area och omkrets blir rätt; okalibrerad sida ger inte ett påhittat verkligt mått. |
| Revisioner | Rätt A/B-par och transform återöppnas. Sammanfallande referenspunkter avvisas. Markeringar flyttas inte automatiskt mellan revisioner. |
| Samtidig sparning | Gammal ändringsrevision ger 409. Sen kvittens gör inte ett nytt utkast osynligt eller felaktigt sparat. |
| Sparning och undo | Pausa svaret, gör en ny markering och undo/redo och släpp svaret. Senare arbetsversion och redigeringshistorik finns kvar. NaN och Infinity i platsdata ger ingen lyckad sparning. |
| Chattavbrott | Sena token efter stopp eller konversationsbyte hamnar inte i fel meddelande. Serverns terminala status gäller även efter omladdning. |
| Workeravbrott | Omstart och återförsök ger högst ett publicerat resultat per generation och behåller föregående färdiga version. V2 som blir klar efter V3 gör inte V2 aktuell. |
| AI-granskning | Förslag kan korrigeras och avvisas. Osäker plats förblir ej placerad. Godkännande två gånger skapar inte dubbla problem. |
| Drift | Backup kan återställas till läsbara filer, databasposter och källbindningar. |

Automatisera tester för versionsbindningar, scope, jobbpublicering, koordinater och mått. Lägg ett mindre antal webbläsartester runt upload → svar → källa och problem → sparad plats → återöppning. Modellkvalitet och faktisk resursförbrukning verifieras med riktiga representativa filer.

Använd små injicerbara API-/laddningsadaptrar, styrbara Promise-svar och testklocka för racefallen. Webbläsartester får fördröja eller fälla riktiga anrop men verifierar faktiskt renderad PDF, ytträff och avkodad platsbild. Lägg ett observationsgränssnitt med kopierat verkligt tillstånd i testläge. Gränssnittet ersätter inte kontroller av synligt UI, lagrade objekt och återöppning.

Konkreta testförebilder är Dalux [reviewer-web.e2e.mjs](../bygg/rebuilds/dalux/test/reviewer-web.e2e.mjs) för verklig bild och sparrace, Viewer [reviewer-web.e2e.mjs](../bygg/rebuilds/dalux-bim-viewer/test/reviewer-web.e2e.mjs) för ytträff, DPR och omvänd laddningsordning, Viewer [web.e2e.mjs](../bygg/rebuilds/dalux-bim-viewer/test/web.e2e.mjs) för grafikåterhämtning och Deta [reviewer-web.e2e.mjs](../bygg/rebuilds/deta/test/reviewer-web.e2e.mjs) för sparning under nya redigeringar. Skapa en liten kravmatris med status, testfall och resultat i vår app; referensernas tidigare testresultat förs inte över som godkänd status.

## Första arbetsbatchen

1. Skapa regressionsfall för ny PDF med samma filnamn, misslyckad indexering och exakt källsida. Inför små deferred-/klockhjälpare för sena svar, tappad sparkvittens och ändrad draftRevision.
2. Kör teknikprovet för modellkedjan och dokumentera valt spår, licensberoenden och mätvärden.
3. Inför PostgreSQL-migrationer, dokumentversioner och oföränderlig fillagring.
4. Flytta PDF-extraktion och indexering till beständiga jobb och gör publiceringen atomisk.
5. Spara chatt och citations med versions-ID och servervaliderat scope.
6. Bygg den nya arbetsytan kring befintlig chatt och PDF-visare. Revisionsnyckla flikar, ViewerTarget, filkälla och cachar, lägg gemensamt skydd för osparat arbete och spara ett första problem på ritning med stabilt createRequestId.

Batchen avslutas när användaren kan ladda upp A, fråga om A, placera ett problem, ladda upp B och sedan återöppna A:s svar och problem på rätt plats efter omladdning. Därefter kopplas den valda modellmotorn till samma problem- och källmodell.
