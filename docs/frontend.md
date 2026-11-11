# Frontend: BIM-arbetsytan

## LlamaIndex för chatt, D-162

Nya vanliga meddelanden skickar valt modellobjekt som `focusRef`: objektet är ett ankare medan övriga valda modeller, dokument och tillåtna anteckningar finns kvar i sökurvalet. Servern fryser generationerna. UI:t visar fokus och att övrigt valt underlag också söks. Äldre `objectRef` och sökning utan AI behåller strikt objektfilter; retry bevarar det sparade kontraktet. Urvalet breddas aldrig utanför användarens val.

AI-kontexten byggs efter den första servertransaktionen med LlamaIndex, frågeplan och normaliserad poängfusion. Exakta/explicita beräkningar går före. Sex källor är inte längre slutgräns för vanlig AI-RAG: normalt högst 80 inom en evidensbudget på 16 000 token; låsta verktygsbelägg kan vara fler. UI:t visar källbortfall och planerarfel med reservsökning samt befintliga OCR-/indexluckor. Rankade källor är aldrig bevis på komplett inventering.

Källöppning använder sparad version, generation, objekt eller PDF-sida. Cancel/replay behåller serverns terminalskydd och slutliga källista. Knappen för sparad objektgranskning döljs också för `retrievalEngine:llamaindex`: en sammanslagen plan är inget understött medlemskapsurval. Ingen grafvisualisering, screenshot eller ny granskningstyp tillkommer. D-161:s objektavgränsning nedan gäller det äldre strikta kontraktet; nya vanliga klientfrågor använder fokus. [Kanoniskt kontrakt](../graphdatabase.md#llamaindex-för-chatt-d-162), [verifiering](verification.md#d-162--llamaindex-för-chatt).

## IFC-relationsgraf, D-161

Blandad väggrelationsfråga och annan antalfråga behåller objektankaret. Grafantalet räknas; den andra beräkningen avstår och kräver en separat fråga med modellurval. Ingen automatisk scopebreddning eller falsk nolla.

Befintligt objektval och chatt används: välj en vägg, fråga ”Hur många fönster har väggen?” eller ”Hur många dörrar har väggen?”. Resultatet visar befintliga versionsbundna modellkällor; utdragen beskriver IFC-relationskedjan. Okända formuleringar går fortsatt till RAG; äldre generationer behöver uppgraderas innan säkert grafantal kan ges.

Grafresultatens knapp för sparad objektgranskning döljs eftersom det flödet ännu inte stöder grafens kontextnoder. Blandade väggrelationsfrågor behåller valt objekt. Ingen ny grafvisualisering eller screenshot införs. [API och gränser](data-and-api.md#ifc-relationsgraf-d-161).

## Chatt utan screenshot, D-153

App, WorkspaceTabHost och modell-/PDF-visarna registrerar inte längre chattens bildtagning. ChatPanel skickar nya frågor direkt med text och urval; preview, bilagereglage och meddelandets bildrad är borttagna. Gamla bildkällor öppnas fortsatt med VisualEvidenceDialog, och gammal retry bevarar sitt underlag. Ärendets platsbild och modellplan är separata. [Kontrakt och gränser](visual-chat.md#chatt-utan-screenshot-d-153), [prov](verification.md#d-153--chatt-utan-screenshot).

## Sändkö och sparad modellvy, D-147–D-148

Nya problem går via IndexedDB och `IssueOutbox` med fyra synliga tillstånd, automatisk återhämtning och manuell åtgärd. Befintliga problem redigeras direkt. Sparade modellvyer binder även bakgrundsmodellernas generationer; första laddfel och misslyckad uppdatering skiljs åt, och retry bevarar aktiv scen. [Beteende, filansvar och begränsningar](dalux-improvements.md).

## Objektisolering, D-150

Objektkortets **Isolera objekt** döljer övriga objekt och byter till **Visa hela byggnaden**. Nästa klick använder `reset(false)`: visar alla objekt i aktiva modeller och rensar våningsfilter/snitt/objektval. Kamerans position, riktning och zoom bevaras. Bortvalda modellfiler laddas inte. Knappstatus binds till isolerat objekt och aktuell dold mängd; **Visa dolda objekt** återställer även knappstatus. [Beslut](decisions.md#växla-objektisolering), [körstatus](verification.md#d-150--objektisolering).

## Ärendets återkontroll, D-146

`IssuePanel` → `IssueRechecks` visar fyra kontrollstatusar separat från arbetsstatus, orsaken, aktuella modellrevisioner och expanderbar historik med mått och exakta källklick. Knappen köar återkontroll och App:s befintliga jobbpollning uppdaterar arbetsytan. Väntande kontroll spärrar ny start i kortet; serverfel visas där. Kortets state återställs vid ärendebyte. LibraryPanel visar kontrollstatus och ModelAnalysisResults redovisar återkontroller även utan nya förslag. [Regler och gränser](model-analysis.md#återkontroll-mellan-modellrevisioner-d-146), [API](data-and-api.md#ärendets-återkontroller-d-146).

## Gemensamt objekturval, D-145

Skriv exempelvis ”Visa dörrar på plan 2 som saknar brandklass” och välj **Granska urval** i chatten. **Granska svarets objekturval** använder ett befintligt svars frysta modellgenerationer när dessa är kända. `ObjectReviewPanel` visar sammanfattade filter, redigerbara IFC-typer/modellvåningar/egenskapsvillkor, antal och en tabell med 100 rader per sida. Oklar fråga kräver filterval. Ändrade filter är markerade som ej tillämpade tills användaren tillämpar dem; tabell och 3D behåller senast tillämpat resultat.

Radklick öppnar objektets indexegenskaper och fokuserar dess geometri när sådan finns. `WorkspaceTabHost` öppnar granskningens exakta modellgenerationer; `ModelViewport` markerar samma fullständiga medlemsmängd även utanför aktuell tabellsida. Övrig modellgeometri behålls som sammanhang. Sidfoten redovisar markerbara och synliga objekt; snitt/laddning märks. Fokus är inte en verifierad problemplats. Byte av käll-/ärendevy eller bibliotekets modellurval stänger granskningen; stängning tar bort markeringarna.

**Spara granskning** namnger serverns frysta resultat. **Sparade granskningar** i arbetsytans toppfält öppnar det efter omladdning. Filterändring skapar ett nytt resultat; tidigare sparad granskning består. Avbrutna/sena svar får inte ersätta nyare panelinnehåll. Detaljer: [data/API](data-and-api.md#objektgranskningar-d-145), [kontroller](verification.md#d-145--gemensamt-objekturval).

## Mittflikens vyvärd, D-125

`WorkspaceTabHost` är arbetsytans mittfliks växel: den skickar modellfliken till `ModelViewport`, dokumentfliken till `PdfViewport` och jämförelsefliken till `CompareViewport`. Den visar inte hela startsidan och hanterar inte chattpanelen. `getPages` och PDF-annotationer/kalibrering/mått hör endast till dokumentgrenen; jämförelsegrenen hämtar sidmetadata för båda PDF-revisionerna. Modellfliken går inte genom PDF-kod. [Kod](../bim-main/frontend/src/workspace/viewports/WorkspaceTabHost.tsx), [kravspårning](traceability.md#mittflikens-vyvärdsnamn-d-125).

## Projektinnehållspanelens namn, D-124

Panelen visas i gränssnittet som **Project content**. Koden behåller namnet `LibraryPanel`; panelen innehåller Underlag, Problem och Jobb. Appens öppna-/stängkontroller och tillgängliga regionnamn följer den nya benämningen. Detta ändrar ingen panel- eller filhantering. [Beslut](decisions.md#projektinnehållspanelens-namn), [spårning](traceability.md#projektinnehållspanelens-namn-d-124).

## Modelladdning i små pass, D-122

ModelViewport använder nu `modelLoading.ts` för generationsbundna jobb och en begränsad cache; `loadWork.ts` schemalägger strömskanning, geometri, metadata och publiceringsberedning i små pass. Återval av ett pågående bakgrundsjobb höjer prioriteten utan ny hämtning. Dold arbetsyta ändrar prioritet utan att avsluta gångläge. Aktivt urval hålls separat från cache för kamera/snitts bounds, objekt, anteckningar och bildkontext. [Aktuellt kontrakt och synkrona gränser](model-switching.md#aktuellt-beteende-d-122), [körresultat](verification.md#d-122--små-laddningspass-och-prioritet-vid-påslag). D-102:s äldre 12 ms-yield och omedelbara destroy vid bortval är ersatta; dess mätvärden förblir historiska.

## Mappstruktur, D-120

`bim-main/frontend/src/workspace/` är organiserad efter ansvar:

```text
workspace/
├── App.tsx          # Appskal, state och samordning
├── api.ts           # HTTP och SSE
├── types.ts         # Gemensamma kontrakt
├── components/      # Paneler, dialoger och byggnadsöversikt
├── styles/          # Arbetsytans tre separata CSS-filer
├── tests/           # Enhetstester; visartester i tests/viewports/
├── utils/           # Urval, retry, byggnadsinnehåll och bildkontext
└── viewports/       # PDF-/modellvyer med tillhörande geometri och gång
```

App importerar paneler från `components` och hjälpkod från `utils`. Komponenter och visare importerar sin CSS från `styles`; importordning och lazy loading bevaras. Den globala `src/styles.css` laddas fortsatt av `index.html`. Browserprov ligger kvar i `frontend/tests/e2e`, backendprov i `backend/tests`. Flytten ändrar sökvägar, inte komponenternas beteende eller testernas innehåll. [Beslut](decisions.md#workspace-mappar-efter-ansvar), [verifiering](verification.md#d-120--workspace-mappar).

D-114 tillför frysta modell-/PDF-bilder i chatten; se [aktuellt bildkontrakt](visual-chat.md). Äldre beskrivningar av text-only-chatten nedan gäller flödet utan bifogad bild.

## Stora modeller, D-102

Visaren begär ett lätt generationsbundet manifest, grupperar rendergeometri med identiska RTC-ursprung och behåller originalens Float64-positioner för exakt ytträff/gång. Avbryt laddning stoppar nätverk/läsare och förstör staging; tidigare färdig vy behålls. XKT-loader/lyssnare städas. [Implementation, komprimeringsutredning, mätning och gränser](large-models.md). Detta godkänner inte obegränsad modellstorlek eller all mobil hårdvara.

## Återförsök för avbrutna svar, D-105

ChatPanel visar **Försök igen** för avbrutna, misslyckade och ofullständiga svar. Ett omladdat pågående svar får **Avbryt och försök igen**. UI läser serverhistoriken och bekräftar stopp före den nya frågan. Nytt request-ID skapar ett nytt svar; gammal deltext/källor och oskickat utkast bevaras. Sen kvittens efter dialogbyte får inte starta retry i fel dialog.

`chatRetry` återanvänder ursprungsfrågan och kända filrevisioner/objekt/ärende. Ny sökning kan ge andra anteckningar och index; det står vid knappen. `retryInput` bevarar skillnaden mellan uteblivet filurval och explicit tomt urval. Äldre svar där urvalet inte går att rekonstruera säkert visar instruktion att skriva frågan igen och välja underlag. [API](data-and-api.md#avbruten-chatt-och-återförsök-d-105), [verifiering](verification.md#d-105--återställning-och-chattomstart).

## Modellnavigation och våningsurval, D-101

D-101 genomför [D-099:s bedömning](viewer-usability-review.md). Den äldre rapportens beskrivning av dubbla väljare är historik. Bibliotekets vånings-/disciplinfilter gäller underlagslistan; modellernas kryssrutor väljer vilka modeller som laddas. Övre våningsväljaren är borttagen. Dockans **Modellens våningsplan** styr geometri och anteckningar; anteckningspanelen visar urvalet som text och behåller separata status-/disciplinfilter.

[storeys.ts](../bim-main/frontend/src/workspace/viewports/storeys.ts) binder varje modellvåning till modellversion, generation och IFC-vånings-ID. Alternativen visar modellnamn. Efter ett primärt våningsval kan användaren kryssa i flera modellvåningar i **Våningsurval**. Kombinationen sparas som valfri lokal webbläsarinställning, inte som en projektgemensam registermappning. Vid problemplacering fryses urvalet i befintliga `filters.levelId` med prefixet `levels:`. Äldre enskilt IFC-ID tolkas mot problemets ankarmodell. Namn/höjd matchas aldrig automatiskt; en ny generation är en ny identitet. Objekt utan våningsmetadata förblir synliga, men anteckningar utan känd våning ingår bara i Alla.

**Visa hela modellen** rensar våningsfilter, dolda objekt och snitt för laddade modeller. Vid lyckat byte av modelluppsättning bevaras kamera, snittplanets världsläge och fortfarande giltiga dolda objekt/urval; borttagna generationsbundna våningar tas bort ur urvalet. Första laddning anpassar kameran till scenen. Misslyckad staging behåller tidigare fungerande scen. Helskärm omfattar hela viewporten med docka, snitt och utgång. Sidfoten visar faktiskt laddade modellnamn/discipliner; tomt projekt, inga modeller valda, laddning och fel har skilda texter.

**Modellplan** öppnar den återanvända ortografiska planbilden även utanför gångläge. Bilden avser en referensmodell/våning, inte en sammanslagen federerad ritning. Klick/touch eller tangentbordssikte i [WalkMap](../bim-main/frontend/src/workspace/viewports/WalkMap.tsx) ger endast en önskad världspunkt. Bildens tomma marginaler avvisas. ModelViewport söker faktisk synlig stödgeometri, kräver giltig uppåtriktad yta nära planhöjden och öppnar golvbekräftelsen innan gångstart. Misslyckad punkt visar status även när planbilden finns kvar. Planbilden är ingen PDF-inpassning eller problemplats.

[ModelObjectBrowser](../bim-main/frontend/src/workspace/viewports/ModelObjectBrowser.tsx) söker alla laddade objekt på namn, typ och GUID, visar träffantal och 100 resultat per sida. Alla tillgängliga egenskapsgrupper kan öppnas. **Isolera objekt** döljer andra objekt; Visa dolda objekt eller Visa hela modellen återställer. Detta garanterar inte att importen innehåller varje IFC-egenskap.

Relationer: App/LibraryPanel → explicit modellurval → WorkspaceTabHost → ModelViewport/storeys; ModelViewport → planImage/WalkMap → ytvalidering/gång; ModelViewport → ModelObjectBrowser/ModelNotes. Inga nya paket eller tabeller. Nuvarande kod är implementerad; acceptans och faktisk körstatus finns separat i [verifieringen](verification.md). [Kravspårning](traceability.md#modellnavigation-och-våningsurval-d-101).

## Toppfältets vyval, D-095

Logotypen följs av byggnadsväljaren. Den enda Arbetsyta-knappen ligger i Byggnadsvyer, med en dekorativ lodrät avdelare mellan Byggnadsöversikt och Arbetsyta även på mobil. Vald knapp får orange kant (`#f97316`) genom befintligt `aria-pressed`. Toppfältet visar inte längre texten Gemensam projektåtkomst eller dess punktindikator (D-098). App:s `surface` styr fortsatt samma vyer; endast markup och CSS ändras, utan nya paket eller API-beroenden. [Verifiering](verification.md#d-095--toppfältets-vyval).

## Byggnadsöversikt, D-079

Våningsfiltret använder en native select med egen dekorativ pil, 44 px minsta höjd och synlig tangentbordsfokus. **Alla underlag** visar även okopplade filer. Tomtexten om saknade registrerade våningar och förklaringen under filtret har tagits bort (D-110). Registrerade våningar, filantal och jobbknapp finns kvar; filtret gäller fortfarande filregistret, separat från IFC-våningsvalet. [Verifiering](verification.md#d-110--våningsfilter).

Första leveransen av [D-078](building-overview-plan.md) är implementerad. App äger översikt/arbetsyta; BuildingOverview visar metadata, buildingContent härleder grupper/status/urval och LibraryPanel återanvänder reglerna. Arbetsytan döljs men hålls monterad, medan modellens active inkluderar surface. D-082 behåller chatten synlig enligt avsnittet nedan. Öppning binder exakt version/generation. Generisk uppladdning kräver typ; gruppknappar förväljer typ/plan. [Körresultat och gränser](verification.md#d-079--byggnadsöversikt). Förslagsavsnittet nedan är historik.

## Chatt i byggnadsöversikten, D-082

Samma ChatPanel och breddreglage ligger kvar i det gemensamma appskalet när Byggnadsöversikt visas. Endast bibliotek, arbetsflikar och problemformulär döljs i `workspace-workarea`; flikar, kamera och utkast förblir monterade med inaktiv modellinput. Chatthistorik, pågående svar, utkast och befintligt revisions-/objekturval behålls. Översiktens sök- och våningsfilter påverkar inte chattens urval. På mobil ligger chatten under den separat rullbara översikten; sidans minsta bredd är 320 px.

Klick på PDF-/modellkälla som kan visas öppnar arbetsytan med källans exakta revision/generation. Sparade anteckningar och modellkällor utan visningsgeometri öppnar fortsatt EvidenceDialog; dess aktuella ärende öppnar arbetsytan via samma `chooseIssue` och utkastgrind som biblioteket. Ingen extra chatt, modellscen eller nytt chattscope skapas. [Verifiering](verification.md#d-082--chatt-i-byggnadsöversikten).

## Föreslagen byggnadsöversikt, D-078

[Implementationsplanen](building-overview-plan.md) föreslår en synlig Byggnadsöversikt med BIM-filer, registrerade ritningar, övriga underlag och byggnadsplan. Modell förblir startvy. Lokalt shell-state växlar mellan översikt och arbetsyta; befintliga arbetsflikar, problemformulär och chatt hålls monterade men döljs tillsammans. Ingen ny router, tabtyp eller 3D-scen. Biblioteket delar gruppering/status där samma regler behövs.

Detta är **planerat, inte implementerat**. Förkrav: aktivstatus som omfattar översiktsytan och provat inputstopp i dold modellvy, exakta revisionsöppningar, bevarade utkast och byggnadsbundna sena svar. Aktuell arbetskod har aktivstatus för flikbyten; dess närvaro bevisar inte översiktsflödet. Översikten är metadata; dokumenttyp bevisar inte planritning och byggnadsplan är ingen automatisk IFC-våning. [T19](building-overview-plan.md#föreslagen-verifiering-t19) är föreslaget. Befintlig funktion och verifiering beskrivs nedan.

Implementerat 22 oktober 2026 i `bim-main/frontend/src/workspace`. [main.tsx](../bim-main/frontend/src/main.tsx) monterar den aktiva arbetsytan. Den äldre komponentgruppen är borttagen enligt [D-119:s filjournal](frontend-audit.md).

Arbetsytan använder API:t `/api/v1`. Byggnad, dokumentrevisioner, problem, bilagor, jobb och konversationer hämtas från servern. Ingen produktdata eller svarstext hittas på i klienten. Syntetiskt demounderlag skapas endast genom en uttrycklig åtgärd när serverns `devEndpoints` är aktiverat.

## Komponenter och tillstånd

| Fil | Ansvar och livscykel |
| --- | --- |
| [main.tsx](../bim-main/frontend/src/main.tsx) | Kontrollerar `/auth/session`; visar anslutningsfel, inloggning eller arbetsytan. `/auth/login` använder serverns cookie. |
| [App.tsx](../bim-main/frontend/src/workspace/App.tsx) | Byggnadsval, biblioteksbredd/visning, öppna flikar, aktiv vy, problemurval, problemutkast, chattbredd och gemensamt skydd mot att kasta osparat arbete. |
| [types.ts](../bim-main/frontend/src/workspace/types.ts) | Manuellt skrivna TypeScript-kontrakt för den nya servern. UUID-identiteter och camelCase. De genereras inte från OpenAPI. |
| [api.ts](../bim-main/frontend/src/workspace/api.ts) | HTTP, multipart, typade fel och POST-baserad SSE. Alla workspacevägar börjar med `/api/v1` även i produktionsbygget. |
| [LibraryPanel.tsx](../bim-main/frontend/src/workspace/components/LibraryPanel.tsx) | Dokument och revisioner, modeller, synlighetsval, vånings-/disciplinfilter, problemsökning och jobb med avbryt/återförsök. Lokal bearbetningsknapp visas endast med utvecklingskapabilitet. |
| [ChatPanel.tsx](../bim-main/frontend/src/workspace/components/ChatPanel.tsx) | Sparade konversationer, meddelanden, strömning, avbrott, exakt revisionsscope och källklick. Monterad när dokument- och modellflikar växlar. |
| [IssuePanel.tsx](../bim-main/frontend/src/workspace/components/IssuePanel.tsx) | Informationskort, bilagor, versionsbundna källor och problemformulär. Sparning fångar ett utkast och bevarar senare ändringar. |
| [Dialogs.tsx](../bim-main/frontend/src/workspace/components/Dialogs.tsx) | Uppladdning av PDF/IFC och nya PDF-revisioner, analysjobb och granskning av rapport-/modellförslag. Native `dialog` ger modalt fokus och Escape. |
| [ModelProposal.tsx](../bim-main/frontend/src/workspace/components/ModelProposal.tsx) | Schematisk plan, verklig 3D-förhandsvisning, korrigering av väggsegment och våningshöjd före godkännande. |
| [WorkspaceTabHost.tsx](../bim-main/frontend/src/workspace/viewports/WorkspaceTabHost.tsx) | Väljer mittflikens modell-, dokument- eller jämförelsevy. Dokument-/jämförelsegrenarna kopplar PDF-metadata och sparfunktioner till visarna. |

State ligger i små React-komponenter med props och callbacks. Den tidigare föreslagna `WorkspaceProvider`/reducer behövdes inte för denna implementation. Ingen router eller extern stateplattform har tillkommit. Öppna flikar hålls monterade men döljs när de är inaktiva, så PDF-zoom, kamera och verktygstillstånd kan bevaras.

Byggnadsval, biblioteksvisning och chattbredd lagras i `localStorage`. Projektdata och konversationer sparas på servern. Öppna flikar och ett osparat problemutkast återskapas inte efter omladdning; webbläsaren varnar när arbetsytan har osparade ändringar. Filobjekt väntar i minnet tills uppladdningen har kvitterats.

## Chattens underlag och ofullständiga svar, D-081

Chatten förklarar beständigt att den använder sökbara textutdrag, modellmetadata och sparade anteckningar. Den får ingen bild av den öppna 3D-vyn. Källkort visar de faktiskt valda utdragen; svarets underlagsdetalj visar frågans frysta filrevisioner, objekt-/anteckningsurval och kända begränsningar. Nya flikval eller ändrade filtitlar ändrar inte ett sparat svars beskrivning. Äldre svar utan sådan metadata märks som okända i den delen.

Transportstatus och söktäckning visas separat. Avkortade träffar, textsaknade PDF-sidor, enbart konverterad modellmetadata och oindexerade bilagor begränsar underlaget även efter ett normalt avslutat svar. `incomplete` med orsak, stopp och fel märks vid deltexten; `completed` påstår inte att svaret täcker allt. Sök utan AI behåller sin separata detalj för urval och täckning. [Kontrakt](data-and-api.md#chattens-underlag-och-svarsslut-d-081), [körstatus](verification.md#d-081--chattens-underlag-och-ofullständiga-svar).

## Chatt och exakta källor

1. Ett sparat samtal öppnas med `GET /conversations/{id}/messages`. Ett nytt skapas på servern innan första frågan.
2. Frågan får ett nytt `requestId`. Dokument-/modellval fryses till uttryckliga `versionIds` från aktiv flik, öppna flikar, hela projektinnehållet eller eget urval enligt D-059. Ett valt problem kan följa som `issueId`.
3. POST-strömmen läser `citations`, `token`, `error` och terminalt `done`. Parsern hanterar delad UTF-8, CRLF, flera datarader och en sista frame utan tom slutrad. EOF före `done` rapporteras som ofullständigt svar.
4. Aktuell ström har egen controller och identitet. Sena event efter stopp eller samtalsbyte ignoreras. Stop försöker också kvittera serverns `/messages/{id}/cancel`; misslyckad serverkvittens visas.
5. Klick på `[N]` eller ett källkort öppnar exakt `documentId + versionId + page`. En ny interaktion får ett nytt `requestId` även om samma källa klickas igen.
6. Fliknyckel, fil-URL och PDF-visare är versionsbundna. En källa från revision A fortsätter öppna A när revision B blir aktuell.

D-075 ersätter D-072:s separata anteckningskryssruta, ärendeurval och listknapp med en kompakt **Kontext**-rad. Anteckningar inkluderas automatiskt; byggnadens rapporterade problem hittas genom vanliga listfrågor. Lokal hänvisning (t.ex. ”i denna ritning”) begränsar ärenden till underlaget. Verkligt valt objekt följer med automatiskt när dess version ingår; × kan ta bort objektet. Manuellt filurval finns kvar i kontextpopover och begränsar även anteckningar. Det frysta utkastet behåller objekt och revisioner vid nytt val/flikbyte. Se [kontrakt och begränsningar](data-and-api.md#automatisk-chattkontext-d-075).

`records` märks Rapporterade problem. Ogiltiga eller äldre påhittade källnummer visas som text, utan vanlig ankarlänk. AI-textens första token väntar på serverns referenskontroll; källor/stopp finns direkt.

Efter D-137 finns inget AI-lägesprop eller konfigurationsval. Vanlig chatt använder AI; **Källutdrag** beskriver historiska svar eller källskydd när stöd saknas/hänvisningar underkänns. ReviewDialog beskriver alltid AI-granskning, medan historiska rapportkvitton behåller sin sparade metod. Svar och källor sparas av backend; en sidomladdning återläser dem. Sökningen i nya backend är lexikal, inte den gamla appens embeddings/FTS-hybrid.

D-067 tillför **Sök** utan AI via samma backendfunktion som chatten, anteckningssökning och objektkontext. D-075 inkluderar dessa automatiskt efter verkligt objektval i stället för separata reglage. Objektref går via separat callback från modellvyn; den ersätter ingen geometriskt verifierad problemplats. Objekt-/fil-/anteckningsurval fryses med frågeutkastet och rensas enligt vald automatik vid nytt val, utan att en redan skriven fråga tyst ändras. Projektsökning kan inkludera Ej placerade; övriga urval söker uttryckligt länkade anteckningar.

Anteckningskällor öppnar skrivskyddad sparad revision med dåvarande bilagelänkar, även efter ändring/radering. Modellkällor och sparade modellplatser använder exakt generation. En ny scen stage:as före byte, även vid omkonvertering av samma version; hämtfel behåller föregående fungerande geometri. Äldre modellkälla utan generation visas som sparat utdrag/original med okänd generation. Modellpicking/capture sparar faktisk visad generation och gamla geometriska val återanvänds inte vid källklick. Källunionen omfattar även sparade problems underlag. Efter bilageuppladdning läser redigeraren ny problemrevision före nästa sparning.

Arkiverad modellkälla får en tillfällig skrivskyddad visningspost; arkiverad PDF kan öppna exakt källflik direkt. Dessa poster återinförs inte i aktivt projekt-/sökurval. Sent träfflistsvar avbryts vid konversationsbyte, så det inte visas i ett annat samtal.

## Föreslagen valfri chattkontext från aktiv flik

[D-058](decisions.md#valfri-chattkontext-från-aktiv-flik) dokumenterar det tidigare UX-förslaget. Implementationen nedan enligt D-059 ersätter förslaget; dess ursprungliga kodobservationer är historik.

## Chattkontext och projektinnehåll

D-059, med D-075:s kompakta kontextrad, visar dokument-/modellnamn och exakta revisioner som borttagbara brickor ovanför skrivfältet. Väljaren listar alla projektinnehållets dokument och modeller med revisionsstatus, även oöppnade filer och modeller vars geometri inte laddats. Fyra lägen finns:

- **Aktuell flik** är standard: dokumentflikens exakta revision, båda revisionerna i jämförelse eller den samordnade modellvyns faktiskt laddade revisioner.
- **Öppna flikar** förenar och deduplicerar dessa revisioner över alla öppna flikar.
- **Allt projektinnehåll** använder aktuella färdiga dokument- och modellrevisioner i vald arbetsyta oberoende av synlighet/laddning. Saknad aktuell pekare kan i klienten använda senaste färdiga revision; en uttrycklig aktuell pekare ersätts inte tyst.
- **Eget urval** väljer exakta färdiga revisioner. Ofärdigt/misslyckat underlag syns men kan inte väljas.

Första textinmatningen fryser utkastets revisionslista. Flikbyte, nya uppladdningar och uppdatering ändrar då inte frågans urval; ett uttryckligt val i väljaren får ändra det. Även ett nytt klick på **Aktuell flik** uppdaterar ett fryst utkast till aktuell vy. Vid skickning fångas versioner och valt problem före asynkron samtalsskapning. Tomt skrivfält följer åter valt läge. Ny konversation återställer automatiskt läge.

Modellvisaren rapporterar faktiskt inlästa revisioner efter atomiskt lyckad modelländring genom `onLoadedVersionsChange` → `WorkspaceTabHost` → `App`. Misslyckad hämtning behåller både föregående fungerande modell och dess kontextbrickor. Byggnadsbyte, återstart och grafikförlust rensar inläst urval; en callback från föregående byggnad får inte skriva in gamla revisioner.

× lämnar återstående brickor som eget urval; borttagning av sista brickan ger enligt D-076 ett tomt eget urval. Det breddas aldrig och blockerar skickning om ingen problemkontext finns. Sökningen avgränsas av urvalet; det är inte enbart prioritering inom en bredare sökning.

Modellcitation öppnar exakt modellrevision via `App.openSource`, rensar föregående geometriska platsval/bild och återställer synlighet/filter. Ett angivet objekt-ID väljs och fokuseras; en modellöversikt visar hela modellen. Bounds-centrum är en navigationspunkt och blir ingen ny problemplats. Dokumentcitationer behåller versions-/sidöppningen. Modellmetadata är nu lexikalt sökbar enligt [backendguiden](backend.md#sökning-och-chatt); semantisk IFC-sökning återstår. Kopplingar finns i [beroendeguiden](dependencies.md#separat-datakedja-för-utvärdering), verifiering i [protokollet](verification.md#d-059--chattkontext-och-modellsökning-22-oktober-2026).

## PDF, markeringar och mätning

[PdfViewport.tsx](../bim-main/frontend/src/workspace/viewports/PdfViewport.tsx) använder react-pdf/PDF.js, en separat SVG-yta och en lokalt paketerad worker. Visaren har sidbyte, zoom, rotation, frihand, rektangel, kommentar, räkning, platsval samt längd/area/omkrets och kalibrering. Original-PDF ändras inte. Ett käll- eller biblioteksklick som byter sida i en redan öppen revision går genom Spara/Kassera/Avbryt om sidan har ett utkast. Avbryt behåller sida och kommentar; Kassera rensar ofärdig geometri/text vid sidbytet. Ett klick som stannar på samma sida kan uppdatera källmarkeringen utan att tömma utkastet. Detta verifieras i [sidnavigeringstestet](../bim-main/frontend/tests/e2e/draft-navigation.spec.ts).

[PDF-adaptern](../bim-main/frontend/src/workspace/viewports/pdf.ts) översätter mellan PDF.js viewport och backendens oroterade PyMuPDF-sidrymd: fysiska PDF-punkter, origo uppe till vänster, 1-baserade sidor. Serverns `pdfToPage` används när den finns. CropBox, rotation och UserUnit hanteras av adapter/viewport; skärmpixlar lagras inte som projektgeometri.

Annotationer har stabila klient-ID:n för återförsök. Sparning och ångra/gör om använder ett separat lager. Mått skickas till servern, som räknar slutligt värde mot kalibreringsrevisionen. Okalibrerade sidor får inget påhittat verkligt mått. Ändrad kalibrering kan göra tidigare mått inaktuella.

[CompareViewport.tsx](../bim-main/frontend/src/workspace/viewports/CompareViewport.tsx) visar två uttryckliga revisioner och sidor. Opacitet, translation, rotation och enhetlig skala kan ändras. Två motsvarande punktpar kan beräkna inpassningen. Inpassningen sparas med revisionsparet; annotationer flyttas inte mellan revisioner.

## Modell, problem och granskning

[ModelViewport.tsx](../bim-main/frontend/src/workspace/viewports/ModelViewport.tsx) laddas separat från appskalet. Xeokit renderar verkliga mesh-/XKT-manifest. Serverns nuvarande uppladdningsväg accepterar **IFC**, som IfcOpenShell konverterar till `mesh-json`. XKT-loadern är inte en uppladdningsfunktion.

Visaren hanterar flera modeller, kamera, objektval, döljning, snitt, våningsfilter, förstapersons-/gångläge, pins och återställning. Tangentbord gäller när modellens canvas har fokus. Drag/panorering ska inte skapa platsval. Synliga och bortklippta ytor ingår i faktisk SDK-picking; backend-ID:n används för beständig plats.

Modellrevisionerna i ett sparat problem väljs uttryckligen vid återställning. Ett problem bär punkt, valfritt objekt, kamera, filter och synliga revisioner. Ett 2D-ankare återanvänder inte en gammal 3D-objektkoppling. D-101 skiljer byggnadsregistrets filter från modellens versions-/generationsbundna våningsurval; endast användarens uttryckliga kombination sammanför våningar mellan modeller. Ingen automatisk projektgemensam våningsmappning finns.

Knappen **Anteckningar** öppnar D-052:s översikt över sparade problem i exakt laddade modellrevisioner. [ModelNotes.tsx](../bim-main/frontend/src/workspace/viewports/ModelNotes.tsx) visar små, rundade och rullbara bubblor med titel, plan, disciplin, status och mjuk skugga enligt D-054. Numrerade pins kopplas till helt synliga bubblor med tunna, dämpat röda SVG-linjer; dolda eller utanförliggande pins får ingen linje. SVG-lagret monteras med React-portal direkt i modellens stage, bakom den transparenta WebGL-canvasen. Modellens täckande bildpunkter skymmer därmed linjerna; pins, kort och kontroller ligger ovanpå. Detta är skärmkomposition, inte djupberäknade 3D-linjer. Klick på bubbla eller pin använder befintligt problemurval och informationskort.

D-055 flyttar bubblorna åt höger när **Objekt** är öppet, så objektlistan inte täcker anteckningarna. Vid högst 480 px viewportbredd ligger bubblorna längs högerkanten och objektlistan blir smalare med radbrutna etiketter. Objektlistans höjd begränsas så den rullar ovanför anteckningsfiltren. Båda kan vara öppna och klickbara samtidigt. Stängning återställer bubblornas vanliga vänsterposition. `ModelViewport` skickar `objectsOpen` till `ModelNotes`, som då räknar om ledlinjernas ändpunkter även utan kamerarörelse eller storleksändring. Körstatus: [D-055 i protokollet](verification.md#d-055--anteckningar-bredvid-objektlistan-22-oktober-2026).

Översikten följer D-101:s exakta modellvåningsurval och har egna filter för disciplin och status (Öppet/Pågår/Åtgärdat). Plan kommer från det ankrade objektets `levelId`, inte punktens eller andra modellers höjd. Utan känd objektvåning visas anteckningen bara i Alla. Disciplin kommer från den ägande modellen; dolda objekt och ej laddade modellrevisioner ingår inte. **Visa alla** rensar modellvåning och anteckningarnas egna filter, utan att ändra bibliotekets registerfilter. Alla gäller fortfarande laddade modeller. PDF-kommentarer, ritningsproblem och Ej placerade flyttas inte in i denna vy. [Fokuserat browserprov](../bim-main/frontend/tests/e2e/model-notes.spec.ts); äldre körresultat finns i [D-052-protokollet](verification.md#d-052--anteckningsöversikt-22-oktober-2026), aktuell D-101-status redovisas separat.

D-054 gör det valda problemets informationskort smalare med rundade hörn, ljus bakgrund och mjuk skugga. Rubriken **Kommentar**, status uppe till höger, eventuell bildminiatyr och en kompakt **Visa sparad plats** följer användarens nya referens. Källor och bilagor samlas under en enda **Underlag**-rubrik i både kort och formulär. En tom underlagsdel visas inte i kortet. Dokumentklick behåller exakt revision/sida och filer behåller sina befintliga länkar. `sources` och `attachments` är fortfarande skilda datatyper; grupperingen ändrar presentationen, inte lagring, uppladdning eller sparskydd.

Problemformuläret har en stabil `createRequestId`, en lokal utkastrevision och serverns `entityRevision`. Tappad skapandekvittens kan återförsökas utan ett nytt problem. Bilagor får stabila uppladdnings-ID:n. Ett modellklick kan fånga en PNG från samma synkrona kameravy som punktankaret; bilden följer utkastet utan senare omtagning. Nytt platsval ersätter föregående osparade platsbild och behåller manuella bilagor. Serverkvittensen gäller den skickade kopian; senare redigeringar hålls kvar. Konflikt 409 lämnar utkastet synligt. Stängning, byggnadsbyte och ersättning av ett smutsigt utkast använder Spara/Kassera/Avbryt.

Rapportanalys skapar granskningsbara förslag. Ej placerade rapportförslag kan godkännas med tydlig platsstatus. Ritning-till-modell är ett uttryckligt genomförbarhetsprov: exakt en kalibrerad sida och antagen våningshöjd. Väggsegment kan korrigeras och förhandsvisas före godkännande. Resultatet märks som schematiskt; det är inte en verifierad fullständig BIM-rekonstruktion.

## Layout, verifiering och gränser

[styles.css](../bim-main/frontend/src/styles.css) ger en ljus arbetsyta med bibliotek till vänster, flikar i mitten och justerbar högerchatt. Normal text och kontroller ligger huvudsakligen på 12–13 px. Under 960 px fälls biblioteket automatiskt ihop. Under 700 px ligger chatten under visaren; full modellredigering på mobil är inte pilotens huvudflöde.

Genomfört av frontendbyggaren: `npm run typecheck`, `npm run build` och fem fokuserade [API-/SSE-tester](../bim-main/frontend/src/workspace/tests/api.test.ts). En verklig lokal webbläsare visade arbetsytan vid 1440×960 och 390×844 utan sidfel eller horisontellt overflow; demomodell med tio objekt renderades. Rotens och viewportbyggarens ytterligare helflödesresultat redovisas i [utvecklingsguiden](development.md)/[kravspårningen](traceability.md).

Kvarstående gränser: inga live-AI-anrop eller representativa stora IFC-projekt är verifierade av dessa kontroller. Ingen samtidig redigering i realtid, full offlinefunktion eller återställning av osparade filbilagor efter omladdning. Sessionen kontrolleras vid start; senare 401 visas som API-fel, inte automatisk återinloggning. Modellmotorns större separata JS-chunk ger en byggvarning, men appskalet och PDF laddas separat.

## UX-inriktning för fortsatt arbete

Användarens tillägg den 22 oktober 2026 har prioritet **Hög**: visa modellen först och fler objektspecifika detaljer efter objekt-/problemval; ett klick bör förklara objekt, plats, problem och underlag. Se [P07/P08 och kodgrund](bim-rag-analysis.md#ux-prioriteringar-för-huvudflödet), D-039 och [föreslaget T16](traceability.md#föreslaget-ux-prov-t16). Detta är önskat beteende, inte en UI-ändring eller körverifiering. Modellurval, informationskort och källöppning måste dela rätt modell-/objekt-/versionsidentitet och rensa inaktuell information vid valbyte. Inga nya paket behövs för att dokumentera inriktningen.

[LazyViewport.tsx](../bim-main/frontend/src/workspace/components/LazyViewport.tsx) avgränsar laddnings- och renderfel till den aktuella visaren eller modellförhandsvisningen. Bibliotek, chatt och problemformulär ligger kvar. Lokal återstart skapar en ny lazy-instans med samma flik och dokumentrevision. Om visaren hade osparat arbete går återstarten genom samma Spara/Kassera/Avbryt-skydd som flikstängning. Ett permanent saknat byggpaket kan fortfarande kräva en rättad driftsättning. Ett fokuserat [webbläsartest](../bim-main/frontend/tests/e2e/error-boundary.spec.ts) kastar ett verkligt renderfel i visarmodulen och verifierar lokal återstart med bibliotek, chattinmatning och ett osparat problemutkast kvar; testet passerade.

## Gångläge, D-080

[Walk mode-planen](walk-mode-plan.md) genomförs med `orbit → placing → walking`. Klicka **Gå i modellen**, välj uppåtvänd nära horisontell yta och bekräfta att den är golv. En previewmarkör visar träffen. IFC Slab/Covering/Proxy ger inte i sig säker golvklass; vägg, möbel, rumvolym och undersida avvisas. **Starta här** placerar kameran 1,65 m över den exakta triangelträffen med horisontell blick. Ingen modellplats/capture eller nytt chattobjekt skapas av navigation.

D-107 ersätter frågedialogen med en kompakt panel i modellens övre vänstra hörn: **Välj startplats** och **Klicka på ett golv i modellen.** Systemtypsnitt, 14 px rubrik och diskret höjdmetadata ger tydligare hierarki. Modellen har hårkors under platsval. Efter giltig ytträff visas objektets namn, golvbekräftelsen och **Starta här**; knappen förblir inaktiv tills eventuell bekräftelse är gjord. Ogiltiga träffar visar egen status med tydlig färg. Giltigt planklick använder samma valda-yta-panel utan extra varningsliknande meddelande. Stängknapp med namnet Avbryt och Escape använder befintlig kameraåterställning. Panelen har begränsad bredd/höjd och egen rullning i liten viewport. [Dalux-underlag och avgränsning](viewer-usability-review.md#startplatspanel-d-107), [körstatus](verification.md#d-107--startplatspanel).

[useWalkNavigation](../bim-main/frontend/src/workspace/viewports/useWalkNavigation.ts) äger WASD, pilar och blickdrag medan SDK:s kamerakontroll är av. Rörelsen sker i meter i world XZ med normaliserad diagonal, 0,7/1,4 m/s och tak för lång frame. Höjden följer synligt golv och trappsteg enligt [D-094](#trappor-och-golvföljning-d-094). SDK-tangenter/modifierare släpps genom publika keyup-event före överlämning. Fokusförlust, dold sida/flik, window blur, fullskärmsbyte och pointeravbrott stoppar input. App:s aktivstatus når WorkspaceTabHost/ModelViewport även när en flik ligger kvar monterad. Blickdrag har pointer-ID och rörelsehistorik; drag tillbaka till start eller multipek blir ingen problemplats.

[WalkControls](../bim-main/frontend/src/workspace/viewports/WalkControls.tsx) ger gångdocka med Plan, hastighet, Ny startplats och Avsluta. Touch har styrspak och separat canvasdrag för blick, med 44 px knappmål. **Avsluta/Escape** återställer ursprunglig kamera/projektion; Ny startplats → Escape återgår till föregående gångposition med input stoppad. Översikt, objektfokus och käll-/problemkamera lämnar gångläget före sitt kameramål. Lyckat scenbyte/generation och grafikförlust avslutar; misslyckad staging bevarar tidigare scen/position och stoppar rörelsen. Våningsbyte kräver ny placering. Ett befintligt placeringssnitt pausas under gång och återaktiveras vid återgång, så gångvyn inte blir en låg avskärning av väggarna.

[planImage](../bim-main/frontend/src/workspace/viewports/planImage.ts) tar en synkron ortografisk bild av samma laddade referensmodell/våning. Tak och högre plattor/beklädnader höjdfiltreras; riktiga väggtoppar behålls. Det är en modellöversikt, inte ett exakt snitt med nybildade snittytor. Egen projektionsmatris ger gemensam world→pixel-transform. `finally` återställer kamera/projektionsparametrar, canvasmått, synlighet, snitt och snapshotläge även vid fel inne i SDK:s bildtagning. Cachen håller en bild för version/generation/våning/golvhöjd/filter; [WalkMap](../bim-main/frontend/src/workspace/viewports/WalkMap.tsx) uppdaterar pilen i fast skärmstorlek under gång. D-101 lägger till fristående modellplan och ett ytkontrollerat navigationsönskemål via klick/touch eller tangentbord; orbitplanen visar ingen missvisande gångpositionspil. Ingen extra WebGL-visare/geometrikopia eller backendändring.

Karta och docka ligger över canvasen i viewport-rymd. Smal/låg vy öppnar kartan uttryckligen; i låg vy pausas touchytorna medan kartan ligger över modellen. Gången följer golv, trappor och ramper men kan passera genom väggar; detta visas i gånghjälpen. PDF→modell-inpassning och generell kroppskollision/gravitation återstår. [Verifieringen](verification.md#d-080--gångläge) skiljer körda delprov från återstående T18-kombinationer.

## Äldre frontend

`src/components/Chat.tsx`, `PdfViewer.tsx`, `References.tsx`, `Timeline.tsx`, `src/api.ts` och de gamla PDF-hjälparna hörde till tidigare dokumentapp. De använde numeriska dokument-ID:n och gamla rotvägar. CDN-worker, minneschatt, filnamnsmetadata, referenslista, tidslinje och DOM-highlights är historiska funktioner; flera saknar full motsvarighet i arbetsytan. [Frontendinventeringen](frontend-audit.md) anger filstatus och återimplementation. Blanda inte gamla typer eller fil-URL:er med `/api/v1`-versionerna.

Dokument med misslyckad första bearbetning visar ett uttryckligt fel i visaren och hänvisar till Jobb eller tidigare revision. Det utökade revisionsprovet verifierar att trasig C inte ersätter färdig B och att äldre källa A fortsatt öppnas.

## Visuell uppdatering efter användarreferens

D-049 flyttar modell-/rit-/inpassningsverktyg till flytande dockor i nederkant, centrerade inom själva visaren. Modellens navigeringshjälp ligger ovanför dockan. PDF har ritverktyg längst ned, sid-/zoomkontroller strax ovanför och aktiva verktygsfält ovanför dessa. Alla ligger i viewport-rymd; öppnat verktygsfält förskjuter inte ritningen eller ändrar sparade koordinater. I revisionsjämförelsen visar dockan kompakta uttryckliga revisionsetiketter medan dokumentnamnet finns i kontextkort/flik.

Det nya skalet har rundad infälld ram på desktop, kompakt header/flikrad, ett flytande kontextkort uppe vänster och problemknapp uppe höger. Status finns endast en gång i visaren; osparat arbete markeras i kontextkort och formulär. Bibliotekets nya standard är infällt, men tidigare sparat val respekteras. Det öppnas från flikradens biblioteksikon. Granskning och uppladdning ligger som namngivna ikonknappar i flikraden. Högerchatten är kvar med neutralare text, tunnare ramar och lugnare bakgrund.

Vid smal modellvy blir knapparna ikoner med bibehållna tillgängliga namn/titlar. Våningsvalet finns kvar och alla dockknappar ryms på 390 px. På mobil döljs kontextkortet när problemformuläret är öppet. Visuella kontroller omfattar 1512×982, 960×800 och 390×844 samt öppet bibliotek och problemformulär. Backendkontrakt, källbindningar, kalibrering och osparat-skydd är oförändrade. Browserproven anger uttryckligt öppet bibliotek för redigeringsflöden; de förlitar sig inte på ett gammalt standardval.

## Färg och typografi enligt DESIGN.md

D-050 ersätter gröna tematoner med varmvit/beige bakgrund, marinblå text och sparsam röd accent. Tektur Variable laddas från appens egna byggda fontfiler, inte Google Fonts vid runtime. Röda markörer, aktiv fliklinje och CTA ger accent; små CTA använder mörkare röd för vit text. Kort är rakare och skuggor mer diskreta. Flytande verktyg och responsiv layout från D-049 är kvar. Visuell kontroll vid 1512×982 och 390×844 visar att typsnittet laddas och att verktygsdockan ryms utan sidscroll.

[D-065](decisions.md#tydligare-byggnadsval) ersätter D-064:s röda pil med ett neutralt byggnadsfält: diskret ram, beige bakgrund, hovermarkering och större grå pil. Den befintliga native-väljaren fyller fältet; byggnadsikon och pil ligger ovanpå med `pointer-events:none`, så även klick vid ikonerna når väljaren. Befintliga responsiva maxbredder och tillgängligt namn behålls. Visuell kontroll och menyöppning i Chrome godkända 22 oktober 2026.

D-051 tar bort de dekorativa röda b-symbolerna i sidhuvudet och chattsvaren. Varumärkestext och källetiketter finns kvar.


D-056 kopplar den valda modellanteckningens prick direkt till det öppna Kommentar-kortets nederkant. Den dubbla vänsterbubblan utelämnas medan tråden visas; stängning återställer den. Tråden börjar med en tydlig kort sträcka uppåt och fortsätter som en svagare kurva över canvasen, så modellen inte bryter förbindelsen. Övriga anteckningar behåller sina bakre linjer. Kortets `data-issue-id` avgränsar rätt mål.

## Första modellurval med riktiga filer, D-060

Vid byggnadsbyte visas arkitekturmodeller (disciplin A) först, annars första modellen. Alla övriga modeller finns i biblioteket och slås på uttryckligen. Detta begränsar första laddningen av stora flerdisciplinprojekt; det arkiverar inte modeller och ändrar inte sparade versions-/platsankare. Den generella tomvyn hänvisar till IFC-uppladdning, inte ett demoprojekt. [Riktiga källarbetsytor](../bim-data/docs/browser-guide.md).


D-057 placerar alla modellproblem i en rullbar högerspalt. Gemensam trådform går från pricken upp en kort sträcka och böjer till kortets nederkant. Alla trådar ligger nu över canvasen och förblir sammanhängande. Ett öppet detaljkort ersätter sin bubbla; övriga kort hamnar nedanför. På smal vy visas detaljkortet ensamt tills det stängs. Objektlistan till vänster kräver ingen sidoflytt av problemen.

## Verkliga stora modeller och tom kontext, D-076

`ChatPanel.removeContext` behåller `manual` även när sista filen tas bort. Ny fil eller uttryckligt Allt projektinnehåll krävs för breddning. Utgå inte från att noll kontextbrickor betyder hela projektet.

`ModelViewport` läser mesh-JSON via [meshStream](../bim-main/frontend/src/workspace/viewports/meshStream.ts), ett objekt i taget. Converter skriver metadata före avslutande objects-array; parsern kontrollerar format, objektgränser, strängescapes, UTF-8 och avslut. Reader stängs vid fel/avbrott. Staging och atomisk publicering samt tidigare fungerande vy bevaras. Ingen ny endpoint eller omkonvertering krävs. Geometrin finns fortfarande i minnet för rendering/ytträff; [verkliga gränser](real-buildings-verification.md) gäller fortsatt.

`ModelViewTarget` är internt kamerafokus med valfri punkt. Exakt generation plus GUID kan fokuseras med det renderade objektets bounds, vilket behövs för verkliga IFC-källor utan sparad punkt. Detta anropar aldrig `onLocationSelected`; nytt problem får ingen plats/bild från ett källklick. Persistenta `ModelLocation`/`IssueLocation` kräver fortfarande punkt. Saknad generation öppnar fortsatt sparat utdrag/original; saknad punkt är inte i sig bevis för saknad geometri.

## Beräkningar och IFC-objekt utan geometri, D-083

ChatPanel visar lokalt beräknade svar med läget Modellberäkning. Sök utan AI visar samma serverskapade beräkningstext (`calculationAnswer`) före källorna; en begränsad källista styr aldrig antalet/summan. `ModelSource.renderable:false` öppnar EvidenceDialog med sparat utdrag och exakt IFC-original. Den flaggan bygger på den frysta generationens faktiska renderingslista, inte på att IFC-objektet har en representation. Vanliga GUID-källor utan punkt fokuserar fortfarande verklig geometri. Inget semantiskt objekt blir automatiskt ett geometriskt problemankare.

## Säker sidkoppling för planritningar, D-084

PDF-radens Koppla planritning öppnar PlanPageEditor för exakt revision/sida och en eller flera byggnadsvåningar. Även rapporter kan innehålla en plansida; filtypen ändras inte. Öppna vald PDF-sida återanvänder App:s exakta öppning med sidgränskontroll. Aktuella och historiska planlänkar märks separat. Endast aktuella bekräftade sidkopplingar utökar våningsfilter/räknare.

Översikten hålls monterad men dold i arbetsytan. Editor ligger utanför filfiltret; utkast överlever PDF-öppning och filterbyte. Byggnadsbyte och omladdning omfattas av befintligt utkastskydd. 409 behåller egna val, läser serverns aktuella head och kräver uttrycklig granskning samt ny bekräftelse. Sena svar från avmonterad editor ignoreras. [API](data-and-api.md#säker-sidkoppling-för-planritningar-d-084), [prov](verification.md#d-084--säker-sidkoppling-för-planritningar).

## OCR-källor och modellanalys, D-090/D-092

Dokumentkällor med `textSource:ocr` märks OCR i gemensamma `sourceLabel`. Chattens sparade täckning visar OCR-sidor och kända OCR-luckor; texten behöver kontrolleras mot originalet. [Extraktionskontrakt](ocr.md).

Granska underlag har alternativet **Kollisioner och rör i IFC**. Typbyte tömmer filurvalet så PDF-val inte följer in i modellanalys. Färdiga IFC-revisioner väljs uttryckligen; tolerans anges i mm och skickas i meter. Uppdatera hämtar både förslag och jobbstatus. `ModelAnalysisResults` visar antal, fullständighet/avkortning, källmodeller, begränsningar och rörmätningar. Fynd granskas genom befintliga korrigera/avvisa/godkänn-knappar. Källklick använder exakt generation och skapar inget problemankare. [Metod och praktisk användning](model-analysis.md).

## Trappor och golvföljning, D-094

Gång följer synliga stödtrianglar från Slab/Covering/Stair/StairFlight/Ramp/RampFlight och det bekräftade startobjektet. Ögat hålls 1,65 m över stödet. Högst 28 cm upp, 35 cm ned och 45 graders lutning accepteras; delsteg om högst 4 cm fångar trappkanter. Saknat stöd eller för höga steg stoppar rörelsen med hjälptext. Visa fler våningar om nästa avsats är dold. Ingen generell kroppskollision eller gravitation.

ModelViewport bygger ett bounds-index med befintliga geometriereferenser vid start. ground.ts använder picking.ts för exakt triangelstöd; stora enskilda mesh kan ge många triangelprov. Planbilden visar fortfarande startvåningen; pilen döljs vid minst 0,5 m höjdskillnad och kartan märks Annan höjd. Ingen automatisk våningsmappning eller ny WebGL-visare. [Verifiering och gränser](verification.md#d-094--trappor-och-golvföljning).

## Automatisk fyndplacering, D-100

Efter Godkänn öppnar ReviewDialog det skapade problemet via App:s vanliga platsåterställning. `issueLocation` väljer sparad `location` före äldre fynds `analysisLocation`; samma val styr kort, bibliotek, utkast, modellgeneration, objektfokus och röd markör. Föregående platsmål rensas vid problembyte. [Datakedja och gränser](model-analysis.md#automatisk-öppning-och-äldre-fynd-d-100).


## Rapportanalysens täckning, D-103

`ReviewDialog` beskriver att all indexerad text granskas i automatiska delar (D-106). `ReportAnalysisResults` visar sparade jobb med metod, granskade/utelämnade tecken och block, avkortning och fyndgränser. Varje rapport har fryst revision/generation och sidgrupper: granskad, delvis granskad, utelämnad och utan indexerad text. Sidornas block har egna räknare och källknappar. Källöppning visar hela originalrevisionens PDF-sida; det innebär inte att hela sidan skickades till AI.

Resultatet visas även utan förslag. D-106 visar klara delar av totalt antal under körning och efter fel/avbrott. Misslyckad del ger inget slutligt analysresultat; återförsök kör hela det frysta urvalet igen. Äldre kvittons sparade gränser visas fortsatt enligt dåvarande körning. Äldre lyckade jobb utan metadata får okänd täckning, medan köade, pågående, avbrutna och misslyckade jobb har egna besked. Full indexerad texttäckning är inget intyg om komplett bild-/tabellanalys. [Sparat kontrakt](data-and-api.md#rapportanalysens-täckning-d-103).

Varje AI-block kan vecklas ut till den exakt skickade texten. Blockets början och början av utelämnad text visas som uttryckliga förhandsvisningar; ursprungliga radbrytningar bevaras. Lokal nyckelordssökning får ingen panel som påstår att text skickades till AI.

D-106 håller textdetaljer utanför arbetsytans jobbuppdateringar. Visa granskat underlag hämtar valt jobbs fullständiga kvitto först vid klick; sammanfattningen visas direkt. Detaljer cachas medan vyn är öppen, med felbesked och nytt försök vid hämtningsfel.
