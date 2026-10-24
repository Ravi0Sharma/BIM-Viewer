# Plan för byggnadsöversikt

Implementationsstatus 23 oktober: D-079 genomför första register-/UI-etappen. D-082 ersätter planens krav att dölja chatten: samma chatt och breddreglage förblir synliga bredvid översikten, med bevarat urval och utkast. Endast arbetsytan döljs med inaktiv modellinput. Se [aktuellt chattbeteende](frontend.md#chatt-i-byggnadsöversikten-d-082), [översiktens körda delprov och återstående acceptans](verification.md#d-079--byggnadsöversikt) samt [chattens verifiering](verification.md#d-082--chatt-i-byggnadsöversikten). Den ursprungliga planen nedan bevaras som historik; dess ”inte körda” avser planleveransen, inte senare prov.

Status: föreslagen implementationsplan, 22 oktober 2026. **Planleveransen ändrar ingen appkod; inga nya UI-flöden är körverifierade här.** D-078 samlar förslaget. Planerare, byggare och oberoende reviewer har granskat aktuell kod och stämt av riskerna tillsammans.

Källa: användarens begäran och `Screenshot 2026-10-21 at 11.46.27.png`. Bilden är visuell referens: en byggnad samlar BIM-filer, ritningar och våningar. Bildens knappar, varumärke och text är inte instruktioner om nya funktioner.

## Rekommenderad målbild

Lägg en tydlig **Byggnadsöversikt** vid byggnadsvalet. Där syns vad som tillhör byggnaden, uppdelat i **BIM-filer**, **Ritningar** och **Övriga underlag**, med registrerade våningsplan bredvid. Varje fil går att öppna i befintlig arbetsyta. Samma gruppering återkommer kompakt i biblioteket.

Behåll 3D som startvy enligt D-039. Översikten är en egen yta i befintligt appskal, inte en ny projektplattform. Knapparna **Till arbetsytan** och **Öppna i 3D** leder tillbaka till arbetet. Namnet Byggnadsöversikt skiljer sig från modellverktygets befintliga **Översikt**, som återställer kameran.

Observerbar framgång: användaren ser vald byggnad och dess registrerade filer, hittar rätt typ och våningskoppling och öppnar rätt revision utan att förlora pågående arbete.

### Föreslagen layout

Schemat visar struktur, inte faktiska filnamn eller antal:

```text
Byggnad: [vald byggnad ▼]   [Byggnadsöversikt] [Till arbetsytan]

Byggnadens namn                              [Ladda upp underlag]
Registrerade filer i denna byggnad           [Öppna i 3D]

┌ Våningsplan ────────┐  ┌ BIM-filer ─────────┐ ┌ Ritningar ─────────┐
│ Alla registrerade  │  │ Namn / disciplin  │ │ Namn / våningsplan │
│ [registrerat plan] │  │ Aktuell revision  │ │ Aktuell revision   │
│ [registrerat plan] │  │ Status · Öppna    │ │ Status · Öppna     │
│ Utan våningskoppl. │  └────────────────────┘ └────────────────────┘
└────────────────────┘  ┌ Övriga underlag ──────────────────────────┐
                        │ Rapporter och dokument · revision · Öppna │
                        └───────────────────────────────────────────┘
```

- Återanvänd cream/beige, marinblå text, diskret röd accent, lokalt Tektur och befintliga Lucide-ikoner från D-050. Inga globala stilbyten. Avgränsa ny CSS till översikten.
- Lugn rubrikhierarki, tunna avdelare och filrader i stället för stora kort per fil. Föreslagen radtext 14 px och radhöjd cirka 48 px; verifiera kontrast och långa namn i browser.
- Visa namn, disciplin/våningskoppling, aktuell revision och textstatus. Detaljer och revisionshistorik fälls ut vid behov. Färg kompletterar alltid text.
- Bred vy: smal våningskolumn och BIM/Ritningar bredvid varandra. Övriga underlag under. Vid otillräcklig innehållsbredd staplas grupperna; ingen sidscroll. Utgå från faktisk panelbredd, inte bara fönsterbredd.
- Smal vy: byggnadsnamn och återgång först, infällbart våningsurval, sedan BIM-filer, Ritningar och Övriga underlag. Filnamn får radbrytas; viktig revision/status får inte döljas. Touchmål minst 44 × 44 CSS-px.
- Ingen ny liveförhandsvisning i översikten. Filrader kräver varken PDF-rendering, modellmanifest eller geometri. Befintlig 3D öppnas med en tydlig handling.

## Nuvarande grund och konkreta luckor

| Nuvarande beteende | Belägg och konsekvens |
| --- | --- |
| Byggnad äger dokument/modeller; dokument har typ, disciplin, valfri byggnadsvåning och revisioner. | [db.py](../bim-main/backend/workspace/db.py), `Building`/`Document`/`Version`. Ingen projekt-/mapp-/medlemsmodell finns. Tolka mappen som byggnadens visuella behållare. |
| Workspace returnerar oarkiverade `models`, `documents`, `levels`, problem och jobb. | [api/buildings.py](../bim-main/backend/workspace/api/buildings.py), `workspace`. Första översikten kan byggas med befintligt svar. |
| Biblioteket har Modeller och Dokument, modellcheckboxar och dokumentrevisioner. | [LibraryPanel.tsx](../bim-main/frontend/src/workspace/components/LibraryPanel.tsx). Dokumentsökning finns; modellrader använder inte samma sökfråga. Icke-ready modell visas som Bearbetas även vid fel. |
| Helpers faller tillbaka till sista version om aktuell pekare saknas. | [types.ts](../bim-main/frontend/src/workspace/types.ts), `currentVersion`/`modelVersion`. Detta får inte göra ett misslyckat försök till publicerad revision i nya UI:t. |
| Flikar hålls monterade men döljs; App äger dirty-grind och revisionsöppning. | [App.tsx](../bim-main/frontend/src/workspace/App.tsx). Återanvänd öppning och Spara/Kassera/Avbryt. Montering ensam betyder inte att dold canvas är säker. |
| PDF-uppladdning förväljer Ritning; tom våning heter Hela byggnaden. | [Dialogs.tsx](../bim-main/frontend/src/workspace/components/Dialogs.tsx), `UploadDialog`. Äldre filtyp kan vara felregistrerad; null betyder ingen registrerad våningskoppling. |
| Modellens IFC-våningar och byggnadens plan har olika identiteter. | [model_conversion.py](../bim-main/backend/workspace/model_conversion.py), [modellvisaren](../bim-main/frontend/src/workspace/viewports/ModelViewport.tsx). Samma namn eller höjd bevisar inte gemensam våning. |

## Innehåll och tillstånd

### Gruppering och våningsplan

- **BIM-filer:** `workspace.models`. **Ritningar:** dokument med `kind === 'drawing'`. **Övriga underlag:** `report` och `document`, med respektive typ synlig. Inget innehåll göms för att en ritning saknas.
- Ritningsgruppen betyder **registrerad som ritning**, inte verifierad planritning. Tomläget säger **Inga registrerade ritningar** med Lägg till ritning; det påstår inte att byggnaden saknar planritningar. Befintliga typer skrivs inte om automatiskt.
- Räkna en fil per stabilt dokument-/modell-ID, inte per revision. Visa exempelvis visade/registrerade när ett filter används. Sök titel och versionsfilnamn på samma sätt i alla tre grupper; sökträff på en äldre revision märks och länkar till just den revisionen.
- Våningslistan kommer från `workspace.levels`. Valt byggnadsplan matchar endast exakt registrerat `levelId`. Okopplade filer visas separat som **Utan våningskoppling**, inte som träffar på varje våning. Modeller utan byggnadsvåning kan fortfarande omfatta flera IFC-våningar; etiketten beskriver registreringen.
- Valt byggnadsplan filtrerar översiktens register. Det sätter inte tyst modellvisarens IFC-filter. Modellvyns egna planval behålls; gemensam våningsmappning är ett senare kontrakt.
- Ursprunglig plan: saknade byggnadsplan ger **Inga registrerade våningsplan** och användbara filer. D-110 tar bort denna stödtext; **Alla underlag** och **Utan våningskoppling** finns fortsatt i dropdownen. Inga matchningar ger ett eget tomläge med Rensa filter. Datan hämtas om vid byggnadsbyte; query/expansion/översiktsfilter återställs per byggnad.

### Revision och status

Härled två separata saker: **publicerad aktuell version** via exakt `currentVersionId` med `status === 'ready'` och **senaste filversionens kända bearbetningsstatus**. Saknas giltig aktuell pekare visas att ingen aktuell revision finns; välj inte en godtycklig sista version. Explicit historiköppning får öppna en annan färdig revision. Befintliga versionssvar är sekvenssorterade; deras `indexStatus` är inte en full jobbhistorik.

| Tillstånd | Föreslagen presentation och handling |
| --- | --- |
| Aktuell A är ready | Rev. A · Öppningsbar. Öppna binder exakt versions-ID. |
| A aktuell; B köas/bearbetas | A förblir öppningsbar. Separat B · I kö/Bearbetas. |
| A aktuell; B får failed | A förblir öppningsbar. Separat B · Bearbetning misslyckades. Avbruten visas bara när orsaken är säkert känd. |
| Ingen aktuell; första import pågår/felar | I kö/Bearbetas/Misslyckades. Ingen fungerande öppningsknapp förrän underlaget är tillgängligt. |
| PDF ready, senaste indexering failed | Öppningsbar · senaste indexering misslyckades. Bevarad giltig generation får inte beskrivas som raderad. |
| Modell ready men inte visad | Öppningsbar, inte Laddad i 3D. Laddad kräver visarens faktiska kvittens. |

Jobbstatus och fil-/indexstatus är olika. [service.py](../bim-main/backend/workspace/service.py), `version_json`/`job_json`, exponerar inte versionens aktiva jobb-ID eller jobbets versions-ID. Workspace innehåller högst 100 jobb. Efter omladdning kan klienten därför inte säkert koppla rätt fel/återförsök till filraden eller skilja avbruten import från annat failed. Första leveransen visar fil-/indexstatus och **Visa byggnadens jobb**; specifik orsak/jobblänk visas bara om exempelvis uppladdningens fångade jobId bevisar relationen. Ett generellt byggnadsfel får inte märka alla filer. Beständig versions→jobbkoppling kräver separat additivt API-arbete om det senare behövs.

## Teknik och bevarat arbete

1. Lägg lokalt `surface: 'overview' | 'workspace'` i `App`. En separat navigation **Byggnadsöversikt / Arbetsyta** ligger utanför arbetsflikarnas tablist. Lägg inte overview i `WorkspaceTab`; nuvarande unionshantering antar modell/PDF/jämförelse. Ingen router behövs.
2. `BuildingOverview.tsx` tar befintligt `Workspace` och callbacks. Härled gruppering/status med små rena funktioner, delade med biblioteket där samma logik behövs. Undvik parallella kopior av workspace eller generisk stateplattform.
3. Byt bara synlig yta när översikten öppnas. Arbetsflikar, problemformulär och ChatPanel hålls monterade men döljs tillsammans. Pågående chatt och fryst utkast behåller befintligt scope; översikten skickar ingen egen chattkontext och visar ingen dold arbetsflik som aktuell översiktskontext. Återgång visar samma arbetsflik och utkast. Pågående serverjobb fortsätter.
4. Utöka uttryckligt `active` genom `LazyViewport`/`WorkspaceTabHost` till modellvisaren med `surface === 'workspace' && tab.id === activeTabId`. Under planeringen tillkom parallell arbetskod för aktiv flik och walk mode; återanvänd och granska den vid implementation. Detta är kodnärvaro, inte bevis för den nya översiktsövergången eller full D-077-acceptans. Dold/inaktiv canvas släpper tangent-/pointerinput, utan att tappa kamera. Återvisning kräver ny input. Inputkontraktet delas med [D-077](walk-mode-plan.md#en-ägare-för-input-och-kamera). CSS display:none eller SDK active=false bevisar inte tömd intern tangentstatus. Prova överlämningen före leverans; full walk mode/minikarta behövs inte här.
5. Öppna ritning/dokument via `openDocument(document, exactVersionId, page)`. Kontrollera att explicit version finns och är öppningsbar; annars synligt fel. Dagens `find ?? currentVersion` får aldrig tyst ersätta ett uttryckligt versionsval. Standard är aktuell öppningsbar revision, sida 1; en explicit historikträff använder sin version. Befintlig dirty-grind gäller när sida/utkast faktiskt ersätts.
6. BIM-radens **Öppna i 3D** använder en liten `openPublishedModel(modelId, versionId, indexGenerationId)` med fångad färdig version/generation. Den rensar gamla objekt-/platsval, källvy och filter och visar vald modell i befintlig modellflik via `ModelViewTarget` utan `point`/`objectId`, med `visibleModelVersionIds: [versionId]`. Befintlig restore-effekt passar kameran till modellen; App skriver inte kameran. Stoppa/lämna gång före restore. **Till arbetsytan** behåller däremot föregående samläsning/kamera och anropar inte hjälparen. Ingen låtsad problemplats eller extra modellvisare skapas. Modellbytet behåller staging/felåtergång; saknad explicit version/generation ger fel, inte ett tyst senaste-byte. Eventuellt stängande av problemutkast går genom befintlig guard.
7. Byggnadsbyte använder befintlig dirty-grind och nollställer översiktsytan till arbetsyta. Stäng gamla dialoger och bind uppladdningscallback till fångat byggnads-ID/epoch. Sent svar från A får aldrig öppna en A-fil eller dialog i B. Redan accepterad uppladdning stannar i sin ursprungliga byggnad.
8. Kontextstyr uppladdning: BIM → IFC; Ritningar → PDF med förvald Ritning; Övriga → PDF med rätt uttrycklig typ. Generisk uppladdning kräver uttryckligt typval. Vald byggnad visas alltid. PDF kan få förvald registrerad våning, med **Utan våningskoppling** som neutralt alternativ. Utöka befintlig dialog; modellens våningsurval utlovas inte när klienten inte skickar det.

Öppning av annan fil, stängning och byggnadsbyte ska behålla rätt Spara/Kassera/Avbryt-beteende. Ren växling till översikt kastar inget arbete och behöver därför ingen kassera-dialog. Fokus flyttas till översiktsrubriken vid öppning och tillbaka till rimlig utlösare/arbetsrubrik vid återgång. Dolda ytor ska varken få tabb-fokus eller läsas som aktivt innehåll.

Första leveransen använder befintliga React-, Lucide-, PDF- och xeokit-beroenden, API och schema 2. Ingen extra viewer, originalhämtning, geometri- eller PDF-cache per filrad. Redan laddad 3D behåller sitt minne när arbetsytan döljs; denna plan löser inte Sixty5:s befintliga minnesåtgång.

Komplettera manuella klienttyper med de redan returnerade fält som behövs: `ModelVersion.indexStatus`, `DocumentVersion.indexGenerationId` och `sequence` om härledningen använder det. Backendens `version_json` returnerar redan dessa. Detta kräver ingen ny route eller migrering.

## Byggpaket och agentansvar

| Paket | Ansvar | Leverans och beroende |
| --- | --- | --- |
| O0: kontrakt och provdata | Planerare + reviewer | Lås grupper, strikt aktuell version, senaste försök, okopplad våning, navigations- och chattscope ovan. Inventera faktiska metadatafel utan att ändra original. Definiera T19-fixturer. |
| O1: register och filrader | Byggare | Små härledningar för gruppering, sökning, revision/status och räknare. Återanvänd i biblioteket; fokuserade datatester. Efter O0. |
| O2: vy och uppladdning | UI-byggare | BuildingOverview, appnavigation, befintlig färg/typografi, responsivitet, tomlägen och dialogens kontext. Kan byggas parallellt med O1 mot låsta props; slutkoppling efter O1. |
| O3: öppning och livscykel | Byggare + reviewer | Exakt PDF-/modellöppning, active/input-stopp, bevarade utkast och byggnadsbundna sena svar. Delar inputkontrakt med D-077; måste bli klar före O2 aktiveras i appen. |
| O4: verifiering och slutreview | Reviewer + byggare | T19, relevanta befintliga regressioner, visuell desktop/mobil och läsande kontroll med verkliga underlag. Dokumentera faktiska resultat och kvarstående gränser före färdigmarkering. |

Samarbete: planeraren äger kontrakt och kravkoppling, byggaren implementerar, reviewern ifrågasätter identiteter/tillstånd och verifierar resultat. Dela filägande före kodning: en ägare för `App.tsx`, en för översikt/CSS, och gemensam granskning av props och status. Ingen samtidig omformning av App från flera agenter.

### Fortsättning för faktiska planritningar

**Genomförande 23 oktober 2026, D-084:** explicit bekräftade sidkopplingar är implementerade enligt [det aktuella API-kontraktet](data-and-api.md#säker-sidkoppling-för-planritningar-d-084), med versionsbunden historik och ändringsrevision. Schema 2:s befintliga Entity/EntityRevision räcker; ingen ny tabell eller automatisk datamigrering behövs. [Körstatus](verification.md#d-084--säker-sidkoppling-för-planritningar) skiljer prov från återstående acceptans. Texten nedan bevarar den ursprungliga planens krav.

Första leveransen visar registrerade ritningar korrekt med dagens kontrakt. Ska nästa steg kunna säga **Planritning för våning X, sida Y**, behövs explicit mänskligt bekräftad metadata per `versionId + page`, eventuell flervåningskoppling och revisionskontroll. Blandade flersidiga PDF:er kan inte säkert klassas med ett enda dokumentfält. Ny revision är inte automatiskt samma sidindelning; tidigare sidkoppling är historik tills den bekräftas för den nya versionen.

Planera då separat schema/API/klient, migrations-/backup-/historikprov och `entityRevision` för metadataändringar. Dagens dokument-PATCH stödjer titel/disciplin/våning men inte `kind`; typkorrigering får inte beskrivas som befintlig funktion. Äldre felregistrerade typer kräver en uttrycklig korrigeringsväg, inte automatisk massklassning.

Gemensam byggnadsvåning ↔ IFC-våning kräver i sin tur en explicit versions-/generationsbunden relation per modell, granskad på riktiga discipliner. En PDF-plan är ingen modellkarta utan separat PDF→modell-inpassning. Se D-017 och D-077. Projekt-/mapphierarki, användarhantering och RVT-import ingår inte i denna första leverans; referensbilden är inget stöd för att appen redan kan dessa format/flöden.

## Föreslagen verifiering T19

Alla funktionsprov nedan är **föreslagna, inte körda**.

| Prov | Godkänt när |
| --- | --- |
| O19-01 Behållare och grupper | Två byggnader med lika filnamn visar bara egna oarkiverade filer. BIM/Ritningar/Övriga räknar varje fil en gång. Endast IFC, endast PDF, blandat och tom byggnad fungerar. |
| O19-02 Sökning och våning | Alla grupper följer samma sökning. Äldre revisionsträff är tydlig. Exakt byggnadsplan och Utan våningskoppling skiljs åt. Inga registrerade plan/ritningar skiljs från inga träffar; Rensa filter återställer. Två IFC-våningar med lika namn i olika modeller kopplas inte automatiskt. |
| O19-03 Status och revision | A förblir aktuell/öppningsbar när B köas, felar eller avbryts. Efter reload gissas varken avbrottsorsak eller jobbrelation. Ingen aktuell pekare ger ingen påhittad publicerad revision. ready+indexfel visar rätt tillgänglighet. Oladdad modell märks inte Laddad. |
| O19-04 Exakt öppning | Dokument och historik öppnar vald version/sida; modellrad öppnar vald färdig version/generation. Saknad explicit identitet ger synligt fel utan fallback. Misslyckad modellstaging behåller fungerande scen. Källa/problem öppnar fortsatt historisk revision och skapar inget nytt ankare. |
| O19-05 Arbete och input | PDF-sida/zoom/osparad kommentar, problemutkast, kamera och fryst chattutkast består över översikt→arbetsyta. Spara/Kassera/Avbryt fungerar vid verkligt ersättande navigering. Håll W→översikt→släpp→återgång ger stillastående kamera; även pointercancel/blur provas. |
| O19-06 Byggnadsbyte/uppladdning | Dialog visar rätt byggnad/typ. Avbryt i dirty-grind behåller A. Efter byte till B ignoreras sena A-svar, medan accepterade filer tillhör A. Ingen gammal query/expansion/objektkontext läcker. |
| O19-07 Visuell och tillgänglig | 1512×982, 960×800, 390×844 och 320 px bredd: inga överlapp eller sidscroll, långa filnamn läsbara, 44 px touchmål. Tangentbord når alla handlingar; fokus återgår rätt och dolda ytor saknar tabb-fokus. Status begriplig utan färg. |
| O19-08 Resurser och verkliga data | Översiktens öppning/filter laddar noll extra manifest, geometrier eller PDF-original och skapar noll ytterligare WebGL-scener. Kontrollera verklig DigitalHub och stor Sixty5 läsande; jämför med samma arbetsyta före översikt. Svenska SKR/OVK-PDF ligger kvar i sina källarbetsytor; ingen påhittad modell-/ritningssamordning. |

Följ [utvecklingsguiden](development.md#verifiering): `npm run typecheck`, `npm test`, `npm run build` och fokuserade Playwrightprov. Återanvänd `draft-navigation.spec.ts`, `chat-context.spec.ts`, `viewport.spec.ts` och `object-evidence.spec.ts` där beteendena berörs; komplettera med ett avgränsat översiktsprov. Backendtester behövs när kontrakt/schema faktiskt ändras i fortsättningen, inte för denna dokumentationsleverans. Skrivande browserprov körs mot isolerad installation; verkliga datakontroller är separata och läsande.

## Review och leveransstatus

Planeraren bekräftade befintliga relationer och luckorna i ritnings-/våningsmetadata. Byggaren valde återanvänt appskal utan ny tabtyp/router/scen och identifierade sena uppladdningssvar. Reviewern krävde sanningsenliga statusar, strikt revisionsidentitet, konsekvent sökning, bevarade utkast, säker dold input och prov på smal vy. Dessa invändningar är införda ovan.

Första genomförandesteg är O0, därefter O1 och O2 parallellt och O3 före aktivering. O4 avgör om implementationen är klar. Fortsättningen för säker planritningsklassning kräver eget kontraktsbeslut.

Slutreview godkänd efter rättningar av jobbkoppling och explicit versionsöppning. Leveranskontroll: åtta berörda dokument, 380 lokala länkar och 128 ankare utan fel; samtliga D-001–D-078 deklarerade en gång och O19-01–08 finns. `git diff --check` för de sju uppdaterade guiderna passerade; nytillkomna rader i alla åtta dokument kontrollerades också mot avslutande whitespace. Jämförelse med dokumentbaslinjen visar endast planens tillägg och uppdaterad beslutsmall. Parallella appändringar bevarades och ingår inte i denna leverans. Inga app-, WebGL-, PDF-, touch- eller prestandaprov kördes. Dessa dokumentationskontroller är inte appacceptans.
