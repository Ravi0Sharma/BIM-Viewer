# Chattens funktioner i dag

## LlamaIndex för chatt, D-162

Vanlig AI-RAG har nu en genomförd, avgränsad frågeplanerare och riktiga LlamaIndex-retrievers för text, IFC-objekt och explicita grafgrannar. Ett plananrop ger ursprungsfrågan plus högst tre expansioner och högst fyra katalogvaliderade strukturerade frågor. Normaliserade poäng summeras mellan kanaler/frågor; ingen RRF eller embeddingmodell används. Underlaget fryses först och planeringen kör efter DB-commit. Kända kompletta beräkningar och explicit `structuredQuery` behöver ingen planerare.

Nya vanliga klientfrågor skickar `focusRef` och söker vidare inom hela valt underlag. Äldre `objectRef` och sökning utan AI är fortsatt strikta. Kontexten rymmer normalt högst 80 källor inom 16 000 token, med konfigurerbar evidensbudget och undantag från antalsgränsen för låsta verktygsbelägg. Arbetsgränser, budgetbortfall och OCR-/indexluckor redovisas; rankningen gör ingen fullständighetsgaranti. Replay och cancel behåller sparad identitet och terminalskydd. Planeringens token redovisas separat från slutgenereringens kostnad.

Ingen LlamaParse, separat grafdatabas eller ny sök-/granskningsväg utan AI införs. D-118:s bredare mål är inte helt genomförda. [Kanoniskt kontrakt och gränser](../graphdatabase.md#llamaindex-för-chatt-d-162), [verifiering](verification.md#d-162--llamaindex-för-chatt).

## IFC-relationsgraf, D-161

Vald vägg → ”Hur många fönster har väggen?”/”Hur många dörrar har väggen?” → serverns explicita IFC-kedja → distinkt antal och versionsbundna bevis. `retrieval.graph` kör även typade API-planer med 1–4 steg i stödda relationsfamiljer. Saknad/ofullständig graf ger okänt totalantal och fortsatt RAG. Blandat grafantal och annan inventering avstår från den senare beräkningen tills ett separat modellurval ges. Grafresultat stöds inte som sparad objektgranskning. [Kontrakt](data-and-api.md#ifc-relationsgraf-d-161), [körbevis](verification.md#d-161--ifc-relationsgraf).

## Chatt utan screenshot, D-153

Automatisk modell-/PDF-capture, förhandsbild och bildrad är borttagna ur klienten. Tidigare beskrivningar av den kedjan nedan är historik. Ny fråga använder text och objekt-/filurval; gammal bildcitation/retry stöds fortsatt. [Detaljer och gränser](visual-chat.md#chatt-utan-screenshot-d-153).

Kartan beskriver nuvarande kod med historiska delbeslut nedan. D-162 genomför avgränsad AI-frågeplanering och bredare sökning inom valt underlag; fullständig BIM-förståelse återstår. Se även [funktioner att tänka över](../FUNKTIONER_ATT_TANKA_PA.md), [D-118 och fortsättningen](../graphdatabase.md) och [visuell chatt](visual-chat.md).

## Vanlig chatt

[`ChatPanel.tsx`](../bim-main/frontend/src/workspace/components/ChatPanel.tsx) sköter chattrutan: fråga och utkast, konversation, underlagsurval, valt objekt/problem, eventuell bild, svar, källor och fel. När man börjar skriva fryses revisions- och filterval för utkastet. Flikbyte ändrar alltså inte frågans underlag.

- `changeScope`, `toggleContext`, `removeContext` väljer aktuell flik, öppna flikar, projektets underlag eller ett eget urval. Ett uttryckligt tomt urval förblir tomt.
- `send` och `sendMessage` fryser urvalet och skickar frågan. Svaret kommer stegvis via SSE.
- `stop` avbryter läsningen och ber även servern stoppa meddelandet beständigt.
- `runSearch` visar källor och eventuell modellberäkning utan att skapa ett vanligt AI-svar.
- `chooseConversation` och `newConversation` växlar eller skapar konversation. Samma komponent visar svar i Markdown, källkort, frågeförslag, fel och återförsök.
- `MessageEvidence` visar underlagsurval, täckning, index-/OCR-luckor och träffar. Servern sparar konversationer och meddelanden. UI:t har inte funktioner för att redigera eller radera konversationer.

[`api.ts`](../bim-main/frontend/src/workspace/api.ts) sköter HTTP/SSE: `createConversation`, `getMessages`, `streamMessage`, `cancelMessage`, `search` och bildkontextens create/get/image-URL. `streamMessage` avkodar textströmmen, skickar kompletta händelser till callbacken och kräver en avslutande `done`-händelse.

Hjälpfunktionerna delar upp urvalslogiken: [`chatContext.ts`](../bim-main/frontend/src/workspace/utils/chatContext.ts) räknar fram och märker filurval; [`chatRetry.ts`](../bim-main/frontend/src/workspace/utils/chatRetry.ts) återställer fråga, urval och bild inför ett nytt försök; [`visualContext.ts`](../bim-main/frontend/src/workspace/utils/visualContext.ts) väljer om ett tidigare klickat objekt ska avgränsa frågan och kontrollerar att bild och urval passar ihop.

[`App.tsx`](../bim-main/frontend/src/workspace/App.tsx) kopplar panelerna, tar en bild från den aktiva visaren och öppnar källor på rätt PDF-sida, modellrevision, objekt eller sparad bild. Panelerna har samtidigt egen UI-logik.

## Valt modellobjekt i chatten, D-128

Historiskt objektkontrakt: D-162 byter nya vanliga klientmeddelanden till `focusRef`; sökning utan AI och äldre requests behåller `objectRef` enligt nedan.

Klick i 3D-modellen eller på ett objekt i [`ModelObjectBrowser`](../bim-main/frontend/src/workspace/viewports/ModelObjectBrowser.tsx) skickar vald modellversion, objekt-ID och `indexGenerationId` via `App` till `ChatPanel`. När modellversionen ingår i chattens filurval läggs referensen till som `objectRef`; användaren kan ta bort den i kontext-raden. `objectRefForQuestion` behåller den för frågor om det valda objektet och släpper den för vissa kompletta antal-/summefrågor. Detta är en exakt referens till indexerat objekt, inte hela 3D-geometrin. [3D-granskningsanteckning](../GRANSKA_3D_LADDNING.md#valt-modellobjekt-som-chattkontext-d-128), [D-075-kontrakt](frontend.md#chatt-och-exakta-källor).

## Vad servern gör med frågan

[`workspace.api.chat.stream_message`](../bim-main/backend/workspace/api/chat.py) är HTTP-adapter till [`chat.workflow.stream_message`](../bim-main/backend/workspace/chat/workflow.py), som fryser underlaget, söker, sparar meddelanden och skickar svarshändelser. Ett återspelat request-ID kan ge det sparade svaret utan ett nytt AI-anrop. [D-131:s ägarkarta](backend.md#ansvarsfördelning-d-131) visar hela organisationen.

| Kod | Nuvarande uppgift |
|---|---|
| [`search.py`](../bim-main/backend/workspace/retrieval/search.py) | Söker i fryst PDF-text, IFC-/modellmetadata och sparade anteckningar/problem. Urvalet binds till revision/generation. |
| [`retrieval/planner.py`](../bim-main/backend/workspace/retrieval/planner.py) | Planerar avgränsade sökutökningar/strukturerade frågor och validerar dem mot fryst katalog. |
| [`retrieval/context.py`](../bim-main/backend/workspace/retrieval/context.py) | LlamaIndex-retrievers för text/objekt/graf, normaliserad poängfusion och synliga arbetsgränser. |
| [`chat/context.py`](../bim-main/backend/workspace/chat/context.py) | Kör planen, förenar bevis och budgeterar faktiskt skickad evidens utan att bryta låsta källnummer. |
| [`retrieval/structured.py`](../bim-main/backend/workspace/retrieval/structured.py) | Tolkar en begränsad uppsättning svenska antal- och egenskapsfrågor och räknar på IFC-indexet. |
| [`chat/tools.py`](../bim-main/backend/workspace/chat/tools.py) | Kombinerar stödda IFC-frågor, våningsuppslag och uttrycklig geometrikontroll med en eventuell återstående textfråga. |
| [`retrieval/answers.py`](../bim-main/backend/workspace/retrieval/answers.py), [`notes.py`](../bim-main/backend/workspace/retrieval/notes.py) | Formar modell-/ärendesvar och äger anteckningsurval/källor. |
| [`chat/evidence.py`](../bim-main/backend/workspace/chat/evidence.py) | Kontrollerar källnummer och ger lokalt reservsvar. |
| [`chat/recovery.py`](../bim-main/backend/workspace/chat/recovery.py) | Hanterar övergivna strömmar och hindrar sena svar från att återöppna avslutade meddelanden. |
| [`observability.py`](../bim-main/backend/workspace/core/observability.py) | Mäter sökning, verktyg, AI-anrop, källkontroll, tid och token. Langfuse-export är valfri. |

Efter D-137 är AI alltid aktiv, men varje fråga behöver inte nå språkmodellen. Kända beräkningar, kompletta verktygssvar och problemfrågor kan besvaras direkt. Efter [D-152](backend.md#rag-vid-obesvarad-modellfråga-d-152) går okända antalfrågor och andra implicita beräkningar utan värde vidare till sökning och AI, även med tomma träffar. D-162 lägger till den avgränsade planeraren i denna RAG-del efter första DB-commit. Tidigare assistentsvar skickas inte in som fakta eftersom deras källor kan komma från ett annat urval.

[D-139](backend.md#chattrouting-d-139) bevarar kvarvarande text-/bildfrågor när en annan explicit delfråga är ett okänt antal. Verktygssvar fogas till en gång även vid tomma källor. Dagens gräns på fyra explicita frågedelar består.

## Möjlig chattkoppling till modellvåning, D-127

Chatten kan räkna registrerade IFC-våningar per fryst modellgeneration och `structuredQuery.levelId` kan begränsa objekt inom en modellkälla. Modellvyns valda `levels:`-lista skickas däremot inte automatiskt som chattfilter. En framtida koppling bör föra över den uttryckliga identiteten modellversion + `indexGenerationId` + IFC-vånings-ID per vald våning; namn eller höjd ska inte användas för att gissa en matchning. Detta är en idé för utredning, inte en införd funktion. [Bakgrund och gränser](../GRANSKA_3D_LADDNING.md#våningsidentitet-och-möjlig-chattkoppling-d-127), [beslut](decisions.md#generationsbundet-våningsurval-som-möjlig-chattkontext).

## Bild från vyn

Chatten kan bifoga en fryst bild av aktiv 3D-vy eller aktuell PDF-sida. Bilden tas när frågan skickas och sparas med modellrevision/kamera/filter eller PDF-sida. Användaren kan ta bort den. Byggnadsöversikten bifogar inte någon dold modellvy. [`VisualEvidenceDialog.tsx`](../bim-main/frontend/src/workspace/components/VisualEvidenceDialog.tsx) visar sparad bild och ursprung.

Bildtolkning kräver nyckel och en bildkapabel modell; något AI-lägesval finns inte efter D-137. Att en bildkälla finns bevisar inte att AI:n analyserade den. Bilden i sig bevisar inte kollision, exakt lutning eller korrekt problemposition.

## Separata analysfunktioner

De här funktionerna startar som egna granskningsjobb; de körs inte för varje vanlig fråga.

| Funktion | Vad den gör |
|---|---|
| **Rapportanalys** | `ReviewDialog` startar granskning av indexerad PDF-text. `ReportAnalysisResults.tsx` visar jobb, täckning, utelämnade delar och fynd. Backend använder bland annat `analysis.jobs.process_analysis`, `analysis.report.analyze_report` och `analysis.coverage.py`. Strukturerad AI ger källvaliderade fynd. D-137 tar bort lokal ordmatchning som ersättning. |
| **IFC-modellanalys** | `ModelAnalysisResults.tsx` visar resultat från `models.analysis.analyze_models` och `analysis.model_jobs.py`: bland annat geometriska överlappningar/osäkra ytträffar, rörmått och anslutningsavvikelser när underlag finns. Ett fynd är inte i sig bevis för ett projekteringsfel. |
| **Ritning → modell** | Finns som begränsat genomförbarhetsprov. Det tar en kalibrerad PDF-sida och våningshöjd. `analysis.drawing.drawing_definition` använder efter D-137 alltid bildtolkning, med högst 150 segment. `build_drawing_preview` gör segmenten till schematiska 3D-väggar. Dolda installationer återskapas inte. |
| **Granska modellförslag** | `ModelProposal.tsx` visar och låter användaren korrigera titel, beskrivning, plats och väggsegment/höjd/bredd, se plan/3D-förhandsvisning och godkänna eller avvisa. Det är förslagets granskningsvy, inte chattens svarsfunktion. |

## Lazy loading

`LazyViewport.tsx` använder React `lazy` och `Suspense` för att ladda **visarkod** först när visaren behövs. App laddar `WorkspaceTabHost` dynamiskt; den modulen tar in modell-, PDF- och jämförelsevisarna. `ModelProposal` laddar också `ModelViewport` först när 3D-förhandsvisningen öppnas. En väntvy visas under kodladdningen. Felgränsen ger lokal återstart och skyddar resten av arbetsytan.

Det är separat från **modellens data och geometri**: `viewports/modelLoading.ts` hanterar modelljobb, prioritering, staging och cache; `loadWork.ts` delar arbete i små pass och `meshStream.ts` läser objekt stegvis. `ReportAnalysisResults.tsx` laddar också stora analysdetaljer först när de öppnas. Lazy loading är alltså en prestandateknik, inte AI-förståelse.

## Andra delar nära chatten

- `BuildingOverview.tsx` visar byggnadens filer/revisioner och registerfilter.
- `LibraryPanel.tsx` visar underlag, disciplinmodeller, problem och jobb.
- `IssuePanel.tsx` visar och hanterar problem, källor, plats och bilagor.
- `EvidenceDialog.tsx` öppnar historisk anteckning eller sparad modellkälla.
- `PlanPageEditor.tsx` kopplar PDF-sidan till en våning.
- `CompareViewport.tsx` visar två PDF-revisioner ovanpå varandra. Den kan justera transparens, förskjutning, rotation och skala, räkna inpassning från två referenspunkter och spara den mellan revisionerna.
- `Dialogs.tsx` innehåller modala dialoger ovanpå arbetsytan; chattrutan är `ChatPanel`.

Kvar som plan är stöd bortom D-162:s validerade frågeschema, fler relationsfamiljer och fullständig ritning-till-BIM. Dagens planerare och grafretrieval har uttryckliga arbets- och evidensgränser.
