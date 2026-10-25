# Chattens funktioner i dag

Kartan beskriver nuvarande kod. Föreslagna AI-frågeplaner och bredare BIM-sökning är planer, inte färdiga funktioner. Se även [funktioner att tänka över](../FUNKTIONER_ATT_TANKA_PA.md), [D-118](bim-query-graphrag-plan.md) och [visuell chatt](visual-chat.md).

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

Klick i 3D-modellen eller på ett objekt i [`ModelObjectBrowser`](../bim-main/frontend/src/workspace/viewports/ModelObjectBrowser.tsx) skickar vald modellversion, objekt-ID och `indexGenerationId` via `App` till `ChatPanel`. När modellversionen ingår i chattens filurval läggs referensen till som `objectRef`; användaren kan ta bort den i kontext-raden. `objectRefForQuestion` behåller den för frågor om det valda objektet och släpper den för vissa kompletta antal-/summefrågor. Detta är en exakt referens till indexerat objekt, inte hela 3D-geometrin. [3D-granskningsanteckning](../GRANSKA_3D_LADDNING.md#valt-modellobjekt-som-chattkontext-d-128), [D-075-kontrakt](frontend.md#chatt-och-exakta-källor).

## Vad servern gör med frågan

[`workspace.api.chat.stream_message`](../bim-main/backend/workspace/api/chat.py) är HTTP-adapter till [`chat.workflow.stream_message`](../bim-main/backend/workspace/chat/workflow.py), som fryser underlaget, söker, sparar meddelanden och skickar svarshändelser. Ett återspelat request-ID kan ge det sparade svaret utan ett nytt AI-anrop. [D-131:s ägarkarta](backend.md#ansvarsfördelning-d-131) visar hela organisationen.

| Kod | Nuvarande uppgift |
|---|---|
| [`search.py`](../bim-main/backend/workspace/retrieval/search.py) | Söker i fryst PDF-text, IFC-/modellmetadata och sparade anteckningar/problem. Urvalet binds till revision/generation. |
| [`retrieval/structured.py`](../bim-main/backend/workspace/retrieval/structured.py) | Tolkar en begränsad uppsättning svenska antal- och egenskapsfrågor och räknar på IFC-indexet. |
| [`chat/tools.py`](../bim-main/backend/workspace/chat/tools.py) | Kombinerar stödda IFC-frågor, våningsuppslag och uttrycklig geometrikontroll med en eventuell återstående textfråga. |
| [`retrieval/answers.py`](../bim-main/backend/workspace/retrieval/answers.py), [`notes.py`](../bim-main/backend/workspace/retrieval/notes.py) | Formar modell-/ärendesvar och äger anteckningsurval/källor. |
| [`chat/evidence.py`](../bim-main/backend/workspace/chat/evidence.py) | Kontrollerar källnummer och ger lokalt reservsvar. |
| [`chat/recovery.py`](../bim-main/backend/workspace/chat/recovery.py) | Hanterar övergivna strömmar och hindrar sena svar från att återöppna avslutade meddelanden. |
| [`observability.py`](../bim-main/backend/workspace/core/observability.py) | Mäter sökning, verktyg, AI-anrop, källkontroll, tid och token. Langfuse-export är valfri. |

OpenAI-läge betyder inte att varje fråga når språkmodellen. Kända beräkningar, kompletta verktygssvar och problemfrågor kan besvaras direkt. En okänd antalfråga kan stoppas före AI-steget. D-118 föreslår en typad AI-planerare för frågor som dagens regler inte känner igen; det är inte implementerat. Tidigare assistentsvar skickas inte in som fakta eftersom deras källor kan komma från ett annat urval.

## Möjlig chattkoppling till modellvåning, D-127

Chatten kan räkna registrerade IFC-våningar per fryst modellgeneration och `structuredQuery.levelId` kan begränsa objekt inom en modellkälla. Modellvyns valda `levels:`-lista skickas däremot inte automatiskt som chattfilter. En framtida koppling bör föra över den uttryckliga identiteten modellversion + `indexGenerationId` + IFC-vånings-ID per vald våning; namn eller höjd ska inte användas för att gissa en matchning. Detta är en idé för utredning, inte en införd funktion. [Bakgrund och gränser](../GRANSKA_3D_LADDNING.md#våningsidentitet-och-möjlig-chattkoppling-d-127), [beslut](decisions.md#generationsbundet-våningsurval-som-möjlig-chattkontext).

## Bild från vyn

Chatten kan bifoga en fryst bild av aktiv 3D-vy eller aktuell PDF-sida. Bilden tas när frågan skickas och sparas med modellrevision/kamera/filter eller PDF-sida. Användaren kan ta bort den. Byggnadsöversikten bifogar inte någon dold modellvy. [`VisualEvidenceDialog.tsx`](../bim-main/frontend/src/workspace/components/VisualEvidenceDialog.tsx) visar sparad bild och ursprung.

Bildtolkning kräver OpenAI-läge och en bildkapabel modell. Att en bildkälla finns bevisar inte att AI:n analyserade den. Bilden i sig bevisar inte kollision, exakt lutning eller korrekt problemposition.

## Separata analysfunktioner

De här funktionerna startar som egna granskningsjobb; de körs inte för varje vanlig fråga.

| Funktion | Vad den gör |
|---|---|
| **Rapportanalys** | `ReviewDialog` startar granskning av indexerad PDF-text. `ReportAnalysisResults.tsx` visar jobb, täckning, utelämnade delar och fynd. Backend använder bland annat `analysis.jobs.process_analysis`, `analysis.report.analyze_report` och `analysis.coverage.py`. AI-läge kan ge strukturerade fynd; lokalt läge använder nyckelord. |
| **IFC-modellanalys** | `ModelAnalysisResults.tsx` visar resultat från `models.analysis.analyze_models` och `analysis.model_jobs.py`: bland annat geometriska överlappningar/osäkra ytträffar, rörmått och anslutningsavvikelser när underlag finns. Ett fynd är inte i sig bevis för ett projekteringsfel. |
| **Ritning → modell** | Finns som begränsat genomförbarhetsprov. Det tar en kalibrerad PDF-sida och våningshöjd. `analysis.drawing.drawing_definition` använder bildtolkning eller lokal vektorspårning, med högst 150 segment. `build_drawing_preview` gör segmenten till schematiska 3D-väggar. Dolda installationer återskapas inte. |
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

Kvar som plan är mer flexibel AI-frågeplanering enligt D-118, bredare relationssökning och fullständig ritning-till-BIM. De ska inte blandas ihop med dagens begränsade funktioner.
