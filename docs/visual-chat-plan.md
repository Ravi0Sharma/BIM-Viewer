# Visuell BIM-chatt och utvecklarspårning

Historisk plan. Aktuell avgränsad implementation: [visuell chatt, D-114](visual-chat.md) och [Langfuse, D-115](langfuse.md). Planens ursprungliga provstatus nedan bevaras.

**D-111 · 23 oktober 2026 · ursprunglig plan. D-114 genomför avgränsade delar enligt [aktuell implementation](visual-chat.md).** Källa: användarens exempel på överlastat Byggblick-svar och begäran om mätning, verklig ritnings-/modellförståelse samt flera utredare, inklusive `Desktop/bygg`. Tre subagenter granskade frontend, backend och referensprojekt. Denna leverans ändrar dokumentation; befintligt appbeteende består.

## Slutsats

Bygg vidare på befintlig visare, IFC-index och analysjobb. Första sammanhängande leveransen bör ge **kort svar + aktuell vybild/sida + verifierbara modelluppgifter + utvecklarspårning**. Enbart kortare prompt eller fler sökträffar löser inte bildglappet.

Rekommendation: Langfuse för spårning och utvärdering. LangSmith är ett alternativ. LangGraph är ett ramverk för tillståndsberoende agentflöden; det behövs inte för att börja mäta eller skicka en bild. Plattformvalet är föreslaget; inget konto, paket eller ny extern dataexport har aktiverats.

## Nuvarande beteende och rotorsak

| Belägg i arbetskopian | Konsekvens |
| --- | --- |
| [ChatPanel.tsx](../bim-main/frontend/src/workspace/components/ChatPanel.tsx), `MessageEvidence`, rad 29–48: flera varningar och generell ofullständighetstext före svaret. Tekniska detaljer finns även i stängd `details`. | Användarens exempel blandar gränssnittstext med AI-svar. Det kräver både UI- och svarspolicyändring. |
| [main.py](../bim-main/backend/workspace/app/main.py), chatt, rad 715–718 och 784–792: högst sex sökträffar i vanliga svar, endast text skickas. Systemprompten säger uttryckligen att ingen 3D-bild finns. | AI:n kan inte granska vyn användaren tittar på. Antalet källkort anger inte analysens omfattning. |
| [schemas.py](../bim-main/backend/workspace/core/schemas.py), `MessageInput`, och [api.ts](../bim-main/frontend/src/workspace/api.ts), `streamMessage`. | Bild, kamera och aktuell PDF-sida saknas i chattkontraktet. |
| [ChatPanel.tsx](../bim-main/frontend/src/workspace/components/ChatPanel.tsx), rad 71–77: markerat objekt blir `objectRef`. | Ett tidigare objektval kan begränsa sökningen även vid bred fråga. Exakt orsak till de sex fönstren kräver originalfråga och sparat `searchScope`; den är inte fastställd av citatet. |
| [structured_search.py](../bim-main/backend/workspace/retrieval/structured.py), `execute`/`infer_query`, och [chat_evidence.py](../bim-main/backend/workspace/retrieval/answers.py), `calculation_answer`. | Typade filter och antal/summor över hela valt index finns redan. Språkstyrningen är avgränsad, inte generell verktygsplanering. |
| [model_analysis_jobs.py](../bim-main/backend/workspace/analysis/model_jobs.py), [model_analysis.py](../bim-main/backend/workspace/models/analysis.py). | Beständiga jobb för geometriska skärningar och rörkontroll finns. Chatten startar dem inte. |
| [ModelViewport.tsx](../bim-main/frontend/src/workspace/viewports/ModelViewport.tsx), rad 426–441, och [App.tsx](../bim-main/frontend/src/workspace/App.tsx), rad 152. | PNG, kamera, filter och generation fryses redan för problemplacering. Bilden går inte till chatten. |
| [intelligence.py](../bim-main/backend/workspace/analysis/drawing.py), `drawing_definition`, rad 176–214. | PDF-bild skickas redan i ett separat ritning-till-modell-prov. Det är inte generell ritningschatt. |
| [main.py](../bim-main/backend/workspace/app/main.py), `checked_tokens`. | Leverantörstext buffras för källnummerkontroll före visning. Tid till leverantörens första token skiljer sig från användarens väntetid. Tokenförbrukning/kostnad sparas inte i detta flöde. |

Radnummer är läsbelägg från denna arbetskopia; funktionsnamnen anger stabilare ingångar. Ingen reproduktion av användarens exakta tidigare AI-anrop har gjorts.

## Renare användarflöde

1. Visa svaret först, med relevanta källhänvisningar. Lägg källkort och detaljer under kompakta **Källor**/**Underlag**.
2. Visa endast en kort begränsning som påverkar frågans svar, exempelvis ”VS-modellen ingår inte i urvalet”. Avbrott, fel och saknad nödvändig bild måste fortfarande synas direkt. Ett partiellt resultat får aldrig presenteras som komplett.
3. Vid skrivfältet: borttagbar **Aktuell vy**-miniatyr eller **Ritning · sida N**, samt tydligt objekt-/filurval. Byggnadsöversikten ska inte automatiskt skicka en dold gammal viewport.
4. Tekniska körsteg, generations-ID, token, söktider och repetitionsloggar visas i utvecklarverktyget. Källor och begriplig omfattning finns kvar för användaren.
5. Skilj visuella observationer, sparade användaruppgifter och beräknade fynd. Exempel på svar efter en lyckad bildanalys: ”I den här vyn ser ledningen ut att gå genom väggen. Geometrikontroll behövs för att avgöra om objekten skär varandra.” Detta är exempeltext, inte ett observerat fynd.

D-081:s frysta underlag och avbrottsstatus bevaras. Dess placering av rutinvarningar före varje svar föreslås ersatt. [chat-context.spec.ts](../bim-main/frontend/tests/e2e/chat-context.spec.ts), testet kring rad 352, kräver dagens varningar och måste uppdateras tillsammans med implementationen. Dölj inte hela evidenskomponenten med CSS.

## Bild och strukturerade verktyg tillsammans

```mermaid
flowchart LR
  Q[Fråga och synligt urval] --> F[Frys underlag]
  V[Modellvy eller PDF-sida] --> F
  F --> P[Välj nödvändiga verktyg]
  P --> I[Bildtolkning]
  P --> S[IFC-fråga eller ärendelista]
  P --> G[Befintligt geometriskt analysjobb]
  I --> A[Svar med källor och relevant omfattning]
  S --> A
  G --> A
  F -. request-ID .-> T[Utvecklarspårning och utvärdering]
  A -. resultat .-> T
```

### Föreslaget bildkontrakt

- `viewContext`: typ `model` eller `drawing`, byggnad, capture-ID, tidpunkt, bildhash/format/storlek och fryst artefaktreferens.
- Modell: faktiskt renderade versioner/generationer, kamera inklusive projektion, snittplan, våningsfilter, dolda objekt och eventuellt valt objekts exakta identitet. Använd renderad scen, inte önskad eller fortfarande laddande modellista.
- Ritning: exakt filversion, indexgeneration där relevant, fysisk sida, rotation och utsnitt i sidkoordinater. Rasterisering återanvänder PDF-motorn; OCR/text kompletterar bilden. Små symboler kräver riktat utsnitt eller högre upplösning, inte löfte om läsbarhet från en enda miniatyr.
- Skapa ny capture vid Skicka och frys scenmetadata från samma tillstånd. Återanvänd inte senaste `pickedCapture`, som hör till ett äldre klick. Capture skapar inget problemankare och kräver inte ytval.
- Användare ser vad som bifogas. Aktuell-vy-bilden tas vid Skicka; en redan bifogad fryst bild märks som sådan. Kamera-/flik-/byggnadsbyte under capture avvisar ett blandat resultat. Kontrollera före varje capture att synlig scen och chattens filurval är förenliga, även om användaren inte nyss ändrat urvalet. Annars måste bilden avvisas eller användaren välja ett förenligt urval; metadatafilter tar inte bort extra modellpixlar.
- Spara bilden i befintligt bloblager; meddelandet refererar den. Servern validerar fil-/generationsbehörighet, bildformat, byte-/pixeltak och identiteter. Klientbild märks som capture, inte som serververifierad fullständig modellrepresentation. Modellens text och bild är data, aldrig instruktioner.
- Historik och identisk request återspelar samma artefakt. Nytt försök bevarar bildreferensen om användaren inte uttryckligen väljer ny vy; dagens D-105-retry gör ny sökning, vilket ska förbli spårbart. För bildbunden sökning behövs en exakt generationsmappning per modell: metadata och verktyg använder bildens generation, eller märks som en uttrycklig jämförelse. Dagens `freeze_scope` väljer normalt aktuell generation och löser inte detta för flera modeller. Gamla meddelanden utan bild förblir textbaserade.
- Canvasbild innehåller inte automatiskt DOM-markörer/kort. Lägg till valda anteckningar som separata revisionskällor; gissa inte att de syns i PNG:n. Skicka ingen tom canvas eller gammal bild efter capturefel.

Utöka både meddelandets input och den typade `EvidenceSource`-unionen för bild-/analyskällor, med historisk öppning och källnummerkontroll. Dagens `no-support`-gren stoppar AI när textkällor saknas; en giltig bildkälla måste kunna användas även utan textträff. Bildreferenser ska ingå i requestens idempotenshash samt backup/restore, utan att stora base64-fält sprids i historik-/listpayloads. [maintenance.py](../bim-main/backend/workspace/cli/maintenance.py), `_referenced_blobs`, inventerar ännu inte meddelandebilder och måste utökas och hashprovas.

### Föreslagna verktyg och avgränsningar

| Fråga | Primärt underlag/verktyg | Kontroll |
| --- | --- | --- |
| ”Vad ser du här?” | Aktuell vy/sida + valt objekt + text/metadata | Beskriv synliga delar. Dolda objekt eller hela byggnaden härleds inte från bilden. |
| ”Hur många rör finns?” | Typad fråga över avsett IFC-index | Räkna före källimit; deklarera filurval, generationer, enheter och eventuell dubbelräkning. |
| ”Vilka rapporterade problem finns?” | Befintlig strukturerad ärendelista | Skilj sparade uppgifter från oberoende fysisk kontroll. |
| ”Kolliderar dessa rör?” | Geometriskt jobb på exakta revisioner med tillagt objektscope eller verifierad täckning för det valda paret | Visa mätt skärning/tolerans och täckning. Projekteringsfel kräver mer än geometrisk överlappning. |
| ”Är fallet rätt?” | Port-/geometridata + känt systemkrav/flödesriktning | Nuvarande absoluta lutning bevisar inte korrekt fall. Saknade förutsättningar ska framgå. |

Skilj **visuellt urval** från **beräkningsurval**. Markerat objekt kan vara kontext utan att automatiskt begränsa en uttrycklig helmodellfråga. Manuellt filurval och explicit tomt urval ska alltid respekteras. Om nödvändig disciplin saknas: erbjud ett begripligt urvalsbyte; utvidga inte tyst.

Börja med befintliga deterministiska frågevägar och en begränsad, schemavaliderad verktygsväljare. Ingen fri Python/SQL-generering krävs. Lång geometrikontroll går via befintlig worker med jobb-ID, progress, cancel och återhämtning. Samma request får inte skapa dubbla jobb. Föreslagna fynd använder befintlig granskning; analys skapar inte automatiskt godkända problem.

Nuvarande HTTP-schema exponerar inte motorns interna `all/clash/pipe`-val eller ett valt objektpar. Gör detta uttryckligt och validerat om chatten ska välja kontroll/objekt. Ett befintligt helmodelljobb kan missa just paret genom geometri-/fyndtak och får då inte besvara det som kontrollerat. Befintliga tak är 20 modeller, 20 000 geometriska objekt, 2 000 000 trianglar och 100 fynd; stora urval behöver avgränsning eller en separat plan för uppdelning. Bevara [analysens täckningsredovisning](model-analysis.md), även vid noll fynd.

Flera agenter användes för denna utvecklingsgranskning. Det innebär inte att varje slutanvändarfråga behöver flera LLM-agenter. Utöka först när mätningar visar ett konkret behov.

## Mätning för utvecklaren

[Langfuse](https://langfuse.com/docs/observability/overview) kan spåra modell- och övriga anrop, token, kostnad och tid. Dess [utvärdering](https://langfuse.com/docs/evaluation/overview) stödjer dataset, experiment och bedömningar. [LangSmith](https://docs.langchain.com/langsmith/observability) är ett fungerande alternativ oberoende av LangGraph. [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) blir relevant om egna återupptagbara, grenade agentflöden behövs utöver dagens beständiga jobb.

Föreslagen första integration: ett serverbundet trace per request med delsteg `capture`, `scope`, `retrieval`, `tool`, `generation`, `citation-validation`, `persist`. Capture-tid kan rapporteras av klienten men ska märkas som klientmått. Propagera korrelations-ID till workerjobb och skilj nytt försök från cacheåterspelning. Ett trace ska även finnas för svar utan LLM, avbrott och lokala reservsvar.

| Mätområde | Spara och jämför |
| --- | --- |
| Kvalitet | Facitkorrekthet, rätt objekt/sida/revision, källstöd för påståenden, korrekt avstående och andel lösta uppgifter. Källnummerkontroll räcker inte. |
| Underlag | Vald väg/verktyg, relevanta objekt, bild faktiskt skickad, revisions-/generations-ID, hash, sök- och analysomfattning samt luckor. |
| Tid | Tid till första användarsynliga svar, total tid p50/p95, separat capture/sökning/jobbkö/analys/generering/validering. Leverantörens första token är ett separat mått. |
| Resurser | Faktisk tokenförbrukning där leverantören rapporterar den, anrop/försök, bildstorlek, modellkonfiguration och beräknad kostnad med prisversion. Saknad usage är okänd, aldrig noll. |
| Effektivitet | Kostnad och tid per korrekt löst uppgift, manuella rättelser, fallbacks, fel/timeout, avbrutna jobb och feedback. Snabbt felaktigt svar är inte en förbättring. |

Spårning ska vara valfri och får inte stoppa chatten vid exportfel. Logga först ID, status och mått; råa bilder, källtexter och promptar kräver vald lagrings-/åtkomstpolicy. Exportera aldrig API-nycklar eller autentiseringsheaders. Fulla källartefakter ägs av appens historik, inte enbart tracingtjänsten. Inget nytt utvecklar-API ska exponeras bakom enbart frontendens dolda knapp; nuvarande gemensamma projektinloggning är ingen utvecklarroll.

## Lärdomar från Desktop/bygg och Dalux

Lokala referenser nedan är externa läsbelägg, inga runtimeberoenden för detta repo:

- `../bygg/rebuilds/dalux/web/scene.mjs:75` exporterar WebGL-bild. `../bygg/rebuilds/dalux/src/selection-task.mjs:56–88` fryser val före capture och kopplar bild till modellrevision, UniqueID, kamera, FOV och plats.
- `../bygg/rebuilds/dalux-bim-viewer/web/renderer.mjs:98` och `src/viewer.mjs:44` förenar GPU-ID-pass med geometrisk träffkontroll. En bildidentifierad punkt är inte ensam en exakt BIM-position.
- Samma återbygges `web/index.html:71` lägger teknisk status i stängd detaljpanel. Dess README anger syntetiska data, saknad IFC-import och ingen originalparitet.
- Deta-återbyggets `src/services.mjs:215` visar korrelation, kö och kvittens, men är lokal simulering och innehåller råloggning. Kopiera inte råloggar för kundunderlag.

Ingen färdig bildprompt-/LLM-kedja påvisades i de granskade återbyggena. Original-Dalux kördes inte. Dalux officiella [kontrollguide](https://support.dalux.com/hc/en-us/articles/9738978248604-How-to-perform-checks-in-Model-validation) och [regelguide](https://support.dalux.com/hc/en-us/articles/13878615636380-Model-validation-for-BIM-coordinators) beskriver kollision/avstånd/egenskaper med granskning i modellvyn. Det stödjer återbruk av geometriverktyg; det är inget belägg för generell AI-vision.

## Byggordning och godkännande

| Paket | Leverans | Godkännande före nästa steg |
| --- | --- | --- |
| V0 | Frys aktuell baslinje, lägg request-spårning och kompakt evidens-UI | Samma källor/urval, synliga relevanta fel, ingen varningsvägg. Tracing avstängd/felande ändrar inte svar. |
| V1 | Aktuell 3D-bild och PDF-sida som fryst chattunderlag, sparad bildkälla och bildkapabel svarsväg | Verklig WebGL-/PDF-bild når providerinput; historik och hashprovad backup/restore öppnar samma underlag. Matchande generationer och filurval, ingen gammal capture eller fabricerad modellplats. |
| V2 | Typad IFC-/ärendesökning och befintliga geometriska jobb åtkomliga från frågan | Bred fråga använder korrekt deklarerat urval, antal påverkas inte av sex källkort; jobb kan följas och avbrytas. |
| V3 | Jämför varianter med facit och verkliga modeller/ritningar | Korrekthet/källstöd förbättras utan regressionsfel; tid, token och kostnad redovisas med osäkerhet. |

V0–V1 är första användbara vertikala leveransen. Enbart V0 uppfyller inte kravet att se ritningen/modellen. Paketens status är planerad, inga tids- eller kvalitetsvinster är uppmätta.

Föreslagna acceptansfall, kopplade till T02/T03/T05/T06/T07/T11/T13/T17:

1. Samma fråga med två olika kameravyer ger rätt fryst bild per fråga. Kamerarörelse efter Skicka ändrar inte tidigare evidens.
2. Flik-/byggnadsbyte, sen capture, misslyckad modelladdning och dold arbetsyta blandar aldrig bild, modellgeneration eller request.
3. PDF-sida, rotation och utsnitt stämmer; en symbol som saknas i OCR kräver riktig bild. Låg läsbarhet ger rätt begränsning.
4. Omladdning, retry, omindexering och identisk request bevarar rätt historiska artefakt och skapar inte dubbla analysjobb.
5. Fler än sex rör, saknad VS-disciplin, flera generationer, ett markerat fönster och explicit tomt scope ger rätt avgränsning/antal eller tydligt hinder.
6. Visuell överlappning kontra verklig kroppsskärning, avsiktlig genomföring, partiell geometri och saknad flödesriktning ger skilda slutsatser.
7. Normalt svar har ingen generell varningsvägg; relevant saknat underlag och avbruten generering syns även när detaljer är stängda. Kontrollera desktop/390 px och tangentbord.
8. Trace visar hela frågekedjan och faktiskt skickade artefakt-ID. Usage-bortfall, providerfel, timeout, retry och exporterfel klassificeras rätt utan hemligheter i loggar.
9. ”Hur många våningar finns och ser du problem med rören?” ger separata källbundna delresultat. En lyckad inventering döljer inte misslyckad bild-/geometrikontroll; valt rörpar måste faktiskt ingå i kontrollen.

Återanvänd [A/B-protokollets](../bim-data/docs/ab-test.md) separata frågor/facit och projektbaserade holdout. Dess A avser historiska D-059; frys dagens kod/prompt/index som **ny baslinje**, inte samma A. De 338 frågorna är inte 338 verifierade facit. Endast granskade referenser får räknas som korrekthetsfacit; de 69 Duplex-frågorna ska inte användas för promptjustering. Lägg ett separat granskat bild-/geometriset, eftersom befintlig frågelista inte verifierar visuell förståelse. Jämför UI, vision och verktygsval stegvis så att vinster kan hänföras till ändringen.

## Verifiering av denna granskning

Kod och källor lästa, tre oberoende delgranskningar genomförda. Befintliga `test_structured_search.py`, `test_issue_chat.py` och `test_intelligence.py`: **63 passerade**, åtta varningar, 5,52 sekunder; isolerad SQLite/syntetiskt underlag, inga externa AI-anrop. Detta styrker befintliga återbrukade beteenden, inte den föreslagna visionlösningen. Full logg: `/private/tmp/bim-chat-investigation-tests.log`.

Dokumentationskontroll redovisas i [verifieringsprotokollet](verification.md#d-111--visuell-chatt-och-utvecklarspårning). Ny multimodal kod, Langfuse-integration, liveAI, browserprov, benchmark och ny A/B-körning ingår inte i denna planeringsleverans.
