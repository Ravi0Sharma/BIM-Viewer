# Våningsval och användbar modellnavigation

## Startplatspanel, D-107

23 oktober 2026: användarens skärmbild visar en stor frågerubrik, dekorativt typsnitt och inaktiv startknapp före platsval. D-107 inför en kompakt verktygspanel med direkt instruktion och stegvis visning av vald yta, golvbekräftelse och startknapp. Detta är vårt designval.

Återanvända lokala belägg: Dalux BIM Viewers dekompilerade [DrawingPage](../../bygg/analysis/dalux-bim-viewer/decompiled/app/Field.Views.DrawingPage.decompiled.cs), rader 749–775, för över vald planposition till 3D-kamera; rader 2975–2985 binder en flytande platsväljare till kommando och breadcrumb. Det är statisk Androidkod, inget prov av desktoplayout eller exakt startdialog. [Dalux officiella desktopguide](https://support.dalux.com/hc/en-us/articles/15489351313052-Navigate-in-Locations-on-desktop), läst igen 23 oktober 2026, beskriver verktygsfältets vyval, planklick till 3D och markör för position/riktning. Den styrker sammanhängande platsnavigation, inte vår textsättning, typsnitt eller panelgeometri. [Implementation](frontend.md#gångläge-d-080), [verifiering](verification.md#d-107--startplatspanel).

## Våningsval, D-099

Bedömning 23 oktober 2026, D-099. **Behåll nedre högra våningsväljaren. Ta bort den övre. Separera bibliotekets underlagsfilter från modellvisningen.** Den ursprungliga bedömningen nedan bevaras som historik. D-101 genomför därefter de sex förbättringsområdena; tidigare påståenden om aktuell kod är ersatta av [aktuell frontendguide](frontend.md#modellnavigation-och-våningsurval-d-101).

Användarens uppdrag: jämför med Dalux i `Desktop/bygg`, använd en utredare och oberoende granskare, bedöm vad viewern behöver. En Dalux-utredare och två kod-/UX-granskare har bidragit. Målet är att hitta rätt plats, granska rätt objekt och underlag och kunna återvända utan tappad orientering.

## Genomförande efter bedömningen, D-101

| Område | Implementerat beteende |
| --- | --- |
| Ett modellvåningsval | Övre väljaren borttagen. Bibliotekets vånings-/disciplinfilter gäller listan; kryssrutor väljer scenmodeller. Anteckningar följer dockans modellurval. |
| Återställning och helskärm | Visa hela modellen rensar lokala visningsfilter. Byte av modeller bevarar giltig kamera, världssnitt och kvarvarande dolda objekt/våningar. Helskärm inkluderar hela viewporten och verktygen. |
| Våningar i flera modeller | Modellnamn visas. Användaren kombinerar uttryckligen version+generation+IFC-ID; lokala grupper och problemfilter bevarar identiteterna. Ingen höjd-/namngissning. |
| Modellplan/3D | Plan nås från orbitläge; klick/touch eller tangentbord väljer önskad plats. Verklig synlig stödyta och golvbekräftelse krävs före gång. Position/riktning behålls. |
| Objektgranskning | Namn/typ/GUID-sökning, träffantal, 100 objekt per sida, alla tillgängliga egenskapsgrupper och isolering. |
| Urval/laddning | Sidfoten visar laddade modeller/discipliner. Inga filer, inga val, laddning och fel skiljs åt. Misslyckad ersättning behåller fungerande scen. |

Detta är kodens genomförande, inte ett generellt användbarhetsgodkännande. Lokal kombination är ingen projektgemensam mappning; planbilden avser en referensmodell/våning. PDF-inpassning, generell kroppskollision och storskalig prestanda återstår. [Beslut D-101](decisions.md#genomförd-förenkling-av-modellnavigation), [krav och beroenden](traceability.md#modellnavigation-och-våningsurval-d-101), [faktisk körstatus](verification.md).

## Vad reglagen gjorde vid ursprungsgranskningen

| Plats | Funktion före D-101 | Föreslagen ändring vid D-099 |
| --- | --- | --- |
| Bibliotekets Alla våningsplan | Byggnadsregistrets `App.levelId`; filtrerar underlag, inklusive bekräftade plansidor. | Eget registerfilter med synlig etikett **Filtrera underlag per våning**. Visa inget tomt våningsreglage när registrerade våningar saknas. |
| Övre kortets Alla våningar | Samma `App.levelId`; visas som modellkontroll trots att alternativ kommer från byggnadsregistret. | Ta bort väljaren. Komprimera kortet till relevant modellstatus. |
| Nedre högra Alla våningsplan | IFC-våningar från laddade manifest; `localLevel` styr geometri och anteckningar. | Behåll som enda aktiva modellväljare. |
| Anteckningarnas Våningsplan | Samma modellfilter, ändrar också geometrin. | Visa aktuell modellvåning som text. Behåll egna status-/disciplinfilter. |

Källor: [App](../bim-main/frontend/src/workspace/App.tsx), [LibraryPanel](../bim-main/frontend/src/workspace/components/LibraryPanel.tsx), [ModelViewport](../bim-main/frontend/src/workspace/viewports/ModelViewport.tsx), [underlagsmatchning](../bim-main/frontend/src/workspace/utils/buildingContent.ts). Relevanta kodställen vid granskning: App 163/183, LibraryPanel 20–26/68, ModelViewport 74–102/445/469.

`externalLevelMatches` ger registerfiltret förtur endast vid exakt IFC-ID-match och låser då den nedre väljaren. Annars styr den nedre separat. Två till synes likadana reglage kan alltså visa olika urval. Våningsval är metadatafiltrering, inte ett geometriskt plansnitt; objekt utan våningsmetadata förblir synliga, medan anteckningar utan känd våning endast ingår i Alla.

**Verifierat genom läsande lokala API-anrop:** DigitalHub har `workspace.levels=[]`. Övre väljaren har därför inget specifikt plan att välja. De fyra modellmanifesten har vardera B01_OKRD (−3,37 m), E00_OKRD (−0,15 m) och E01_OKRD (3,75 m). Arkitekturens tre vånings-GUID skiljer sig från installationernas tre GUID. Kodens union på GUID ger därför sex alternativ med tre upprepade namn när arkitektur och installation laddas tillsammans; detta sista steg är härlett från kod och API, inte observerat i browser.

Modellversioner vid kontroll: arkitektur `fa1d6d68-646c-4941-883e-6a7f91a5744d`, VS `0d09d08c-a2be-4c77-883b-9f2f076ffc7e`, ventilation `85e65f6f-cd42-4fbe-9ccb-b979949880b9`, värme `6b03a23d-35ef-44ad-b017-8a199d8be0c3`. API: byggnadens workspace och respektive `/api/v1/model-versions/{id}/manifest`.

## Vad Dalux ger stöd för

`Desktop/bygg` innehåller statiskt analyserade Androidpaket och egna återbyggen. Det belägger inte dagens desktoplayout eller exakt antal våningsknappar. [Evidensgräns](../../bygg/analysis/dalux-bim-viewer/README.md).

- Originalpaketets rekonstruerade `DrawingPage` binder en plats-/ritningsväljare till `DrawingSelectionTappedCommand` och `DrawingBreadcrumb` (2975–2985); resultatet uppdaterar gemensamt `Selection` (279 ff). Samma sida mappar planposition till 3D (749–775), visar delad vy (1624 ff) och uppdaterar kamerans position/riktning i planen (590, 703 ff). [Kod](../../bygg/analysis/dalux-bim-viewer/decompiled/app/Field.Views.DrawingPage.decompiled.cs).
- Nyare paket skiljer ritningsval från ritningstyp; två kontroller behöver alltså ha olika uppgifter. [DrawingViewModel](../../bygg/analysis/dalux/decompiled/rendering/Field.ViewModels.DrawingViewModel/Field.ViewModels.DrawingViewModel.decompiled.cs), 1677 ff.
- Modellens nivåsnitt och riktig ritning har skilda identiteter och `IsDrawing`-värden i samma navigationsmodell. [BimDrawing](../../bygg/analysis/dalux/decompiled/models/Field.Models.BimDrawing.decompiled.cs), 44–78.
- Dalux officiella desktopguide beskriver **3D, Ritning, Delad vy och 3D-snitt**. Delad vy kopplar planklick till 3D-position och visar position/riktning. Utan ritning kan nivåsnitt användas. [Dalux HelpCenter](https://support.dalux.com/hc/en-us/articles/15489351313052-Navigate-in-Locations-on-desktop), läst 23 oktober 2026.

Slutsats för vår produkt: sammanhängande platsnavigation har större värde än flera liknande väljare. Vår gångkarta visar redan position och riktning; nästa förbättring är att göra den användbar även för att hitta och välja plats. Återbyggets egna sliders/layout får inte räknas som Dalux-originalets design.

## Ursprunglig prioriterad byggordning

| Ordning | Leverans | Observerbart godkännande |
| --- | --- | --- |
| 1 | En modellväljare; frikopplade underlagsfilter för både våning och disciplin. | Biblioteksfilter ändrar aldrig scen/kamera eller låser modellväljaren. Modellval styr geometri och anteckningar konsekvent. Ingen tom övre väljare. Modellernas synlighetsval är uttryckliga. |
| 2 | Pålitlig återställning, modellväxling och helskärm. | **Visa hela modellen** visar alla objekt i valda modeller, utan snitt/våningsfilter. Att lägga till ventilation bevarar giltig kamera och vyinställningar; ogiltiga urval återställs med besked. Helskärm behåller docka, snitt och utgång. |
| 3 | Begripliga våningar över flera modeller. | Visa modellnamn vid omappade/dubbla våningsnamn. Bekräftad gemensam våning binder exakta modellrevisioner/generationer och IFC-ID. Samma namn eller nästan samma höjd är inte ensam grund för automatisk likställning. Saknad höjd förblir okänd. |
| 4 | Sammanhängande modellplan och 3D. | Återanvänd gångkartans rendering/position. Planöversikt nås utan påbörjad gång; start från plan kräver giltig modellträff. PDF märks Ritning, genererad bild Modellplan. PDF→3D-klick införs först med verifierad geometrisk inpassning. Gång vid våningsbyte kräver säker ny startplats. |
| 5 | Användbar objektgranskning. | Visa träffantal och nå även objekt efter de första 150. Sök exakt GUID. Alla tillgängliga egenskapsgrupper kan öppnas. Fokusera/dölj och senare isolera valt objekt med tydlig återställning. |
| 6 | Tydligt synligt urval och laddningsläge. | Skilj inga modellfiler, inga modeller valda, laddar och laddfel. Visa faktiskt laddade modeller/discipliner när biblioteket är stängt. Tidigare fungerande vy behålls vid misslyckad ersättning. |

Granskningens ursprungliga rekommendation var att begränsa första byggpaketet till 1–2 och tydliga modellnamn från 3. Användaren beställde därefter samtliga sex områden. D-101 använder lokal explicit våningskombination inom befintligt problemfilter; projektgemensam mappning och PDF-inpassning tillkommer inte.

## Kodrisker som identifierades före D-101

Raderna nedan avser koden vid ursprungsgranskningen. Aktuell hantering finns ovan och i frontendguiden; radnummer är historiska.

- Bibliotekets `discipline` filtrerar även App:s `displayedModels` (163). Ett sökfilter kan alltså avlägsna modeller från scenen. Frikopplingen måste omfatta både våning och disciplin.
- ModelViewport `reset()` (363 ff) rensar lokalt våningsval men inte externt `props.levelId`. Lyckad modellomladdning (192–205) nollställer snitt/dolda objekt/våning och flyttar kameran. Bevara giltigt tillstånd vid ändrad modelluppsättning, men blanda inte ihop detta med första laddning, byggnadsbyte eller explicit återställning av sparad problemvy.
- Helskärm aktiveras på `wb-model-stage` (445/448), vars syskon är dockan och snittreglagen. Deras frånvaro i helskärm följer av DOM-strukturen; browserprov återstår.
- Höjdlikhet under 5 cm används för att visa andra modellers våningar (98–102/218–223). [Konverteraren](../bim-main/backend/workspace/models/conversion.py) gör saknad `Elevation` till 0 (100–102). IFC-Elevation är inte automatiskt transformerad world-höjd. Korrigering kräver import-/manifestkontrakt och hantering av äldre generationer; skriv inte om sparad källhistorik.
- [WalkMap](../bim-main/frontend/src/workspace/viewports/WalkMap.tsx) visar redan position och riktning. Kartan kommer från startmodellen/startvåningen, inte en PDF eller hela federeringen. Dold trappavsats kan stoppa gång enligt D-094. Återanvänd [planImage](../bim-main/frontend/src/workspace/viewports/planImage.ts), skapa inte extra permanent scen.
- D-084:s bekräftade PDF-sidkoppling är registermetadata. Den är inte en geometrisk PDF→modell-inpassning eller IFC-våningsmappning. Behåll exakta revisioner, generationer, verkliga ytträffar och frysta problemvyer enligt D-080/D-084/D-094.
- Objektlista och egenskaper kapas genom `slice(0,150)` respektive `slice(0,3)` (474–475). Detta är begränsad presentation, inte ett komplett granskningsgränssnitt.

## Verifiering av ursprungsgranskningen D-099

Genomfört: tre oberoende agentgranskningar, källäsning, aktuell officiell Dalux-guide och läsande API-kontroll av DigitalHubs register/fyra manifest. Inga appfiler eller projektdata ändrade. Rapportens 12 lokala länkar finns; dokumentens hänvisningar och unikt D-099 kontrollerade.

Inte kört: browserprov, användbarhetstest, typkontroll, enhetstester, bygge eller original-Dalux. Dessa är inte genomförda genom en kodgranskning. För implementation följs [utvecklingsguiden](development.md): typkontroll/test/bygge och riktade browserprov i isolerad profil. Kravspårning: R1.2/R1.3/R3.1/R3.4/P1–P3, T04/T06/T07/T16/T18/T19.

Prioriterade acceptansfall: DigitalHub med tomt register; arkitektur + installation med dubbla namn; register-ID som matchar respektive inte matchar IFC-ID; okänd våning/höjd; byte av disciplin under aktivt snitt/gång; helskärm på desktop och smal vy; återöppna sparat problem efter filterbyte. Ingen generell användbarhet eller prestanda är godkänd före dessa prov.
