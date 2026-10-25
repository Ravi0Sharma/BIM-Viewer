# Plan för walk mode

Status: ursprunglig plan och källreview 22 oktober 2026. Användaren godkände implementationen; D-080 genomför grundflödet 23 oktober. [Aktuellt beteende](frontend.md#gångläge-d-080) och [körbevis/gränser](verification.md#d-080--gångläge) gäller före plantexten nedan. IFC-typ utan golvklass kräver nu alltid golvbekräftelse. Planbilden är en höjdfiltrerad modellöversikt som behåller väggtoppar, inte ett exakt höjdsnitt. Användaren visade en surfplatta med planvy till vänster och förstapersonsvy till höger; bilden är visuell referens. D-077 bevarar planeringsvalen. D-094 ersätter planens fasta Y och uppskjutna trappor med [implementerat golv-/trappstöd](frontend.md#trappor-och-golvföljning-d-094); övrig plantext nedan är historisk.

## Mål och nuvarande grund

Användaren ska kunna välja en startplats, gå i mänsklig skala och se sin position/riktning i en planöversikt. Kontrollerna följer appens beige/marinblå stil, Tektur och befintliga flytande dockor. Planbildens gröna tema kopieras inte.

I dag finns knappen **Gå i modellen**. [ModelViewport](../bim-main/frontend/src/workspace/viewports/ModelViewport.tsx) växlar `cameraControl.navMode` mellan `orbit` och `firstPerson`; fokus styr SDK-tangentbordet. Startpunkten är den tidigare kameran. Fast ögonhöjd, särskilda touchreglage och minikarta saknas. [Befintligt browserprov](../bim-main/frontend/tests/e2e/viewport.spec.ts) täcker utvalda kamerarörelser och chattfokus, inte hela det föreslagna gångflödet.

Första leveransen omfattar W0–W4 nedan: gång på vald fast höjd, desktop/touch och modellbaserad planöversikt. Väggkollision, golvföljning, trappor och ramper kräver ett senare geometripaket. V1 kan passera genom väggar och har ingen verifierad gångbarhetsmodell. Detta ska framgå i gånghjälpen.

## Föreslaget användarflöde

1. Välj **Gå i modellen** → **Välj startplats**. Kameran flyttas först efter godkänd placering. Befintlig orbitvy kan användas för att hitta golvet.
2. Peka på ett golv. Visa en förhandsmarkör och **Starta här**. Använd exakt triangelträff och en uppåtvänd, nära horisontell golvyta i vald modell/våning; väggar, undersidor, rumvolymer och möbler avvisas. Okänd ytklass kräver att användaren uttryckligen bekräftar golvytan. Normal ensam bevisar inte ett golv. Ingen träff innebär ingen kameraflytt.
3. Starta cirka **1,65 m över träffen**, i perspektiv med horisontell initial blickriktning. Ögonhöjden är ett föreslaget standardvärde. Rörelse sker i world XZ och håller denna world Y tills ny startplats väljs.
4. Desktop: **WASD** för gång, **pilar** för blick och dra för att titta. Touch: vänster styrspak för gång, dra på högra blickytan för att titta. Samtidig gång och blick ska fungera. Hastighet väljs som Lugnt/Normalt; föreslagen normalhastighet 1,4 m/s. Ingen rörelseinerti efter släpp. Blickens lutning begränsas så kameran inte slår runt.
5. En kompakt gångdocka visar **Plan**, hastighet, **Ny startplats** och **Avsluta**. Första användningen visar kort hjälp som går att stänga. Touchmål minst 44 × 44 CSS-px, synliga fokusmarkeringar och namngivna kontroller.
6. Planen visar vald referensmodell, våning och en positionspil med blickriktning. Desktop/surfplatta: infällbar vänsterspalt när modellens egen yta räcker. Smal vy: stängbar karta över 3D-vyn. Layouten beräknas från viewportens bredd; öppet bibliotek/chatt räknas in. Ingen obligatorisk tredelning på mobil.
7. **Avsluta/Escape** lämnar gångläget och återställer vyn före gång. Escape under första placeringen återgår till orbit. Efter **Ny startplats** återgår Escape till föregående gångposition med input stoppad; ursprunglig orbitvy behålls för senare Avsluta. **Översikt** lämnar gångläget och visar hela modellen. Ett käll-/problemklick lämnar gångläget och visar det valda målets sparade vy; gammal orbitkamera får inte skriva över den.

Startmarkören och minikartans pil är navigation. De får aldrig anropa `onLocationSelected`, skapa platsbild eller byta chattens objekturval. Vanligt objekt-/problemval fungerar fortsatt genom befintlig ytträff. Under placering reserveras klicket för navigation; under gång skiljs blickdrag/styrspak från ett uttryckligt objektklick.

## Teknik och paketordning

| Paket | Minsta ändring | Klart när |
| --- | --- | --- |
| W0: kontraktsprov | Prova egen inputägare, exakt golvträff och säker plan-snapshot i låst xeokit 2.6.114 på DigitalHub. Kontrollera world Y-up/meter, projektion, touch och snapshotens felväg. | Ingen fastnad rörelse; huvudkamera, canvas, snitt och annotationer återställs även när snapshot kastar fel. Planbilden visar rum i stället för bara tak/bjälklag. |
| W1: start och gång | `orbit → placing → walking`, förhandsmarkör, startvalidering, egen liten `useWalkNavigation`, sparad vy och stoppregler. | Fast gånghöjd, jämn fart oberoende av FPS/blickriktning och entydigt avslut. Ogiltig start bevarar kameran. |
| W2: touch och form | `WalkControls`, separat blickyta/styrspak, gångdocka, hjälp och responsiv layout i befintlig stil. | Samtidig gång/blick, fungerande avbryt och plats för problemkort/kontroller på desktop och smal vy. |
| W3: planöversikt | `WalkMap` med cachad ortografisk bild från samma laddade geometri, markeringslager i SVG och en gemensam world↔karttransform. | Pilens position/riktning stämmer; planbyte och generationsbyte ger rätt karta. Ingen andra WebGL-visare eller duplicerad modellgeometri. |
| W4: regression och reviewer | Fokuserade enhets-/browserprov, verkliga modeller, visuell granskning och uppdaterade docs. Reviewern granskar kod och körbevis före färdigmarkering. | T18 nedan godkänd med tydligt redovisade kvarvarande begränsningar. |

W0 görs först och avgör planbildens tekniska genomförbarhet. W1–W2 kan färdigställas självständigt om kartan behöver mer arbete; leveransen märks då uttryckligen som delvis. En trasig eller missvisande karta får inte räknas som W3 klar. PDF-koppling och fysisk gångbarhet ligger efter W0–W4 och behöver egna planer.

### En ägare för input och kamera

- Egen liten controller äger tangent-/pointerrörelse under `walking`. Sätt SDK:s `cameraControl.active=false` och `scene.input.setKeyboardEnabled(false)` då. Orbit/placering använder befintlig navigation. Ingen ändring i `node_modules` eller åtkomst till privata SDK-fält.
- W0 provar även överlämningen från SDK till gång och tillbaka med en redan nedtryckt tangent. Att sätta `active=false` bevisar inte att SDK:s tidigare tangenttillstånd har rensats. Återaktivering får inte återstarta gammal input; fungerande överlämning är ett leveransvillkor.
- Normalisera diagonal input; använd förfluten tid med tak efter en lång frame. Gångens horisontella bas följer kamerans yaw, inte dess pitch. Samma meter/sekund för framåt och sidled. Ingen triangelsökning per frame.
- Registrera pekare per `pointerId` med pointer capture. Släpp, `pointercancel`, förlorad capture, fokusbyte till chatt/formulär, window blur, dold sida och inaktiv modellflik nollställer rörelse. Återfokus kräver ny input; kameran får inte fortsätta av en gammal nedtryckt tangent. Fullskärmsbyte stoppar också input.
- Skicka ett explicit `active` från `App` via `LazyViewport`/`WorkspaceTabHost` till modellvisaren. Flikarna hålls i dag monterade när de döljs; monterad får inte betyda aktiv navigation. Döljning pausar och bevarar gångpositionen, återvisning återupptar aldrig gammal rörelse.
- Kopiera kameraarrayer, aktiv projektion och berörda projektionsparametrar samt navigationsinställningar före gång. Återställ med publika API:er. Lita inte på att SDK:s `CameraMemento` återställer hela projektionen i denna låsta version.
- Vid lyckat byte av modellrevision/generation: stoppa och lämna gångläget vid scenens atomiska commit; gamla positions-/kartdata får inte följa med till ny geometri. Misslyckad staging behåller den tidigare fungerande scenen och gångpositionen, med rörelsen stoppad. Våningsbyte kräver ny startplats. WebGL-förlust/återstart lämnar gångläget.
- Kameraåterställning från källa/problem, `reset`, objektfokus och egen gångcontroller måste samordnas före kameraskrivning. Varje övergång har ett enda kameramål.

### Golvträff och koordinater

[picking.ts](../bim-main/frontend/src/workspace/viewports/picking.ts) returnerar i dag bara en punkt. Utöka internt med träffnormal/triangel och avstånd för startvalidering; bevara befintligt `intersectTriangles`-kontrakt för problemankare. Validera att träffen hör till synlig, laddad modellrevision/generation och tillåten startyta. GPU-djup eller objektets bounds-centrum räcker inte.

[Konverteraren](../bim-main/backend/workspace/models/conversion.py) transformerar placerad IFC-geometri till meter/Y-up. `levels[].elevation` kommer däremot från IFC-våningens skalära Elevation och är inte verifierad world-golvhöjd. Startens Y tas från verklig triangelträff. Modellens vånings-GUID och byggnadens plan-ID får inte likställas utan uttrycklig match. Referensvåning binds till modellversion + generation + vånings-ID; lika våningsnamn eller elevation slår inte ihop modeller automatiskt.

### Planbild utan extra modellkopia

Använd manifestets `levelId`/objektmappning och en vald arkitekturreferens. Xeokits [StoreyViewsPlugin](https://xeokit.github.io/xeokit-sdk/typedocs/classes/StoreyViewsPlugin.html) är referens för snapshotflödet. Den kräver dock `MetaModel`/våningsträd som den nuvarande mesh-JSON-laddningen inte skapar. Föreslaget val: liten manifestadapter för bilden, inte ny full IFC-metadataimport.

- Skapa ett horisontellt plansnitt över vald golvyta så övre bjälklag/tak inte skymmer rummen. Snitthöjd och avgränsning kontrolleras i W0; vid otillräckligt våningsunderlag visas att planen saknas.
- Snapshot sker endast när kartan öppnas eller dess underlag ändras. Position/riktning uppdaterar bara SVG-pilen, högst en gång per bildruta. Cachen är begränsad och binds till modellversion/generation, referensvåning, snitthöjd och relevanta synlighetsfilter. Inga fulla geometriarrayer kopieras.
- Spara kopior av kamera/projektion, objektsynlighet, snitt, canvasmått och påverkade overlaytillstånd. Stoppa input, gör bildtagningen och återställ i `try/finally`, inklusive avslut av snapshotläge och ny huvudrendering vid fel. Kamerahändelser under bildtagning får inte flytta pins/ledlinjer permanent eller skapa problemankare. Ett fel visar kartfel och låter 3D-vyn fortsätta.
- W0 måste visa att detta sker utan synligt kamerahopp eller annotationflimmer. SDK:s inbyggda memento och `getSnapshot` har brister i full återställning/felhantering i låst källkod; de är ingen garanti för adapterbeteendet. Om provet misslyckas omplaneras W3; lägg inte till en andra full modellvisare som genväg.
- Första kartan visar orientering. Klick-för-start kan läggas till först när samma world↔pixel-transform och exakta golvvalidator fungerar även på tom yta, vid kartpadding och stora koordinater. En kartpixel blir aldrig direkt ett problemankare.
- En PDF kan senare vara kartbakgrund först efter revisions-/sidbunden PDF→modell-inpassning. Befintlig PDF→PDF-revisionsinpassning ger inte denna transform; D-017 gäller fortsatt.

[CameraControl-dokumentationen](https://xeokit.github.io/xeokit-sdk/typedocs/classes/CameraControl.html) bekräftar förstapersonsläge och höjdlås. Den lokalt installerade/låsta SDK-koden är källa för versionsspecifika detaljer. `constrainVertical` ger ett höjdlås, ingen kollisions- eller golvfysik.

## Föreslagen verifiering T18

Alla prov här är **planerade, inte körda**.

| Prov | Observerbart resultat |
| --- | --- |
| W18-01 Start | Godkänd golvträff ger Y + 1,65 m och horisontell blick. Vägg, undersida, möbel, rumvolym, dold/snittsatt yta, tom yta och saknad geometri flyttar inte kameran. Okänd yta kräver bekräftelse. |
| W18-02 Rörelse | Samma sträcka vid 30/60/120 simulerade FPS. Diagonal gång är inte snabbare. Blick upp/ned ändrar inte world Y. Lång frame ger inget stort hopp. |
| W18-03 Stopp | Håll W → fokusera chatt → släpp W → återfokus ger stillastående kamera. Prova även inaktiv flik, window blur, dold sida, pointercancel, förlorad capture och fullskärmsbyte. |
| W18-04 Återgång | Avsluta återställer föregående kamera/projektion/inställningar. Escape vid första placering återgår till orbit; Ny startplats → Escape återgår till tidigare gångposition utan rörelse och bevarar ursprunglig orbitvy. Översikt visar hela modellen i orbit. Problem-/källklick visar sitt sparade mål utan att gammal gångvy skriver över det. Även SDK→gång→SDK med redan nedtryckt tangent får ingen fastnad rörelse. |
| W18-05 Scenbyte | Lyckad ny generation lämnar gångläget och rensar kartan. Misslyckad laddning behåller tidigare scen/position. Våningsbyte kräver startval; grafikförlust/retry och byggnadsbyte lämnar ingen aktiv controller. |
| W18-06 Touch och layout | Två fingrar kan styra gång/blick samtidigt. Knappar fungerar utan att vrida kameran. Kontroll vid 1512×982, 960×800 och 390×844, öppet bibliotek/chatt, problemkort och helskärm; ingen sidscroll eller övertäckta nödvändiga reglage. |
| W18-07 Karta | Kända world↔pixel-punkter och riktningar stämmer, även med padding/resize och stora koordinater. Våningssnitt visar rummen. Inget kamerahopp; exakta kamera-/projektions-/snitt-/synlighets-/canvasvärden återställs både vid lyckad snapshot och injicerat fel. |
| W18-08 Problem och prestanda | Navigation skapar inga ankare/captures/objekturval. Verkligt objektklick behåller exakt version/generation/triangel och fryst kamera/PNG. Prova DigitalHub och Sixty5 med relevanta discipliner; dokumentera FPS/pauser/minne och kartans kostnad jämfört med samma scen utan karta. Ingen andra viewer eller modellkopia. |

Enhetsprov: rörelsematematik, stoppövergångar, golvvalidator, kamerakopia och karttransform/felåterställning. Browserprov: verklig WebGL/input/touch, fliklivscykel, problem-/källåtergång och layout. Använd isolerad testinstallation för skrivande E2E; verklig modellkontroll kan göras läsande. Följ [utvecklingsguiden](development.md#verifiering): frontend `npm run typecheck`, `npm test`, `npm run build` och relevanta Playwrightflöden. Backendprov krävs om implementationen faktiskt ändrar backendkontrakt.

## Review och leveransstatus

Oberoende reviewer användes uttryckligen enligt användarens önskemål. Kodgranskningen identifierade risk för tappad keyup i SDK:s interna tangentkarta, felaktig befintlig Q/E-hjälp, kameraåterställning vid reset/scenbyte, krav på verklig golvyta och full snapshotåterställning. Valet av en egen liten inputcontroller och explicit kamerasnapshot tar hänsyn till detta. Slutreview fann inga materiella blockerare; dess precisering av Ny startplats → Escape är införd ovan och i W18-04. Review är plan-/källgranskning; den bevisar inte runtimebeteende.

Berörda implementationsfiler: `ModelViewport.tsx`, `picking.ts`, viewport-/hosttyper, `WorkspaceTabHost.tsx`, `App.tsx`, `viewports.css` samt föreslagna `useWalkNavigation.ts`, `WalkControls.tsx`, `WalkMap.tsx` och fokuserade tester. `LazyViewport`-gränsen behöver föra vidare aktivstatus. W0–W4 föreslår inga nya paket, backendroutes eller databasscheman. Kartan återanvänder faktiskt inlästa revisioner; den ändrar inte chattens sökscope.

Nästa steg: W0, därefter W1–W4 i ordning. Fysik och PDF-inpassning kräver egna belagda beslut innan de byggs.

Leveranskontroll 22 oktober: sju berörda guider, 348 lokala länkar och 115 ankare utan fel; D-077 unik och W18-01–08 finns. 61 befintliga frontend-/backendkällfiler jämfördes med hashbaslinje och var oförändrade. `git diff --check` för berörda guider gav inga fel. Inga app-, WebGL-, touch- eller prestandaprov kördes i denna planeringsleverans.
