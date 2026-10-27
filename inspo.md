## Produktinriktning

26 oktober 2026: användaren prioriterar **granskning vid datorn**, men **registrering ute på bygget ingår fortsatt**. [D-143](docs/decisions.md#produktfokus-granskning-vid-datorn) dokumenterar ursprungsvalet. Gemensamt urval för chatt, tabell och 3D med synliga filter och sparad granskning är implementerat enligt [D-145](docs/decisions.md#gemensamt-objekturval-för-granskning); [körstatus och gränser](docs/verification.md#d-145--gemensamt-objekturval). Återkontroll av godkända IFC-fynd mellan modellrevisioner är implementerad enligt [D-146](docs/model-analysis.md#återkontroll-mellan-modellrevisioner-d-146), med fyra statusar och explicita kontrollbelägg; [körstatus och gränser](docs/verification.md#d-146--återkontroll-mellan-modellrevisioner).

Punkt 3–5 är nu hanterade enligt [D-147–D-149](docs/dalux-improvements.md): beständig kö för nya problem, generationssäker sparad vy och separat format-/GPU-prov. Efter förklaring av kön bad användaren uttryckligen att implementera den; detta ersätter D-144/U21:s tidigare borttagningsinriktning. Befintlig redigering kräver nät. Mätprovet ändrar inte produktionsformatet och bevisar ingen generell hastighetsvinst.

## Inspirationspunkter

1.BIMcollab: samma urvalsbeskrivning för vy, mängdlista och kontroll.
Kartläggningen visar återkommande filter för IFC-typ, egenskap och villkor. Kollisionsregler har två objekturval; mängdlistornas sparade filter använder också SMARTVIEW.
För oss: frågan ”dörrar på plan 2” bör skapa ett gemensamt, kontrollerbart urval. Samma objekt ska sedan räknas, visas i tabellen, markeras i 3D och kunna kontrolleras. Det knyter ihop chatten med produkten.
[Urvalsregler (line 23)](/Users/rs/Desktop/bygg/analysis/bimcollab-zoom/resources/clashrules.bcr:23)

2.Solibri: ett tekniskt fynd och ett arbetsärende har olika liv.
Samma fyndnyckel kan återanvändas efter en kontroll. Flera fynd kan kopplas till ett ärende, och samordningsinformation kan flyttas till kvarvarande gruppmedlemmar.
För oss: ett ärende behöver bestå över flera modellrevisioner. Varje körning sparar nya belägg. Om mått eller förutsättningar ändras ska ett tidigare accepterat fynd kunna markeras behöver ombedömas. Det är särskilt värdefullt för ”har felet blivit löst?”.
[Fynd och återkontroll](/Users/rs/Desktop/bygg/analysis/solibri/docs/08-FYND-OCH-ATERKONTROLL.md)

3.Dalux: användarens arbete går genom en beständig sändkö.
Den lästa klientkoden skiljer nätverksfel från fel i en enskild post. Nätfel lämnar posten väntande; andra fel kan markera posten som misslyckad och låta nästa fortsätta.
För oss: ett registrerat problem med bild och position behöver synliga tillstånd: sparat lokalt, väntar, skickat, behöver åtgärdas. Detta är särskilt intressant om produkten ska användas ute på arbetsplatsen. Serverns deduplicering är däremot inte kartlagd.
[Ärendeflödet](/Users/rs/Desktop/bygg/analysis/dalux/docs/11-ARENDEFLODE-FORDJUPNING.md)

4.Dalux: revision, plats och visning hålls isär.
Bilagor binds till revisions-ID. Ritningspunkt, världspunkt och vald 3D-punkt har separata roller. Offlinehanteringen skiljer dessutom misslyckad första nedladdning från misslyckad uppdatering.
För oss: ett gammalt svar eller problem måste fortfarande öppna rätt underlag och plats när nya handlingar kommer. Vi har redan revisionsbundna källor; kartläggningen hjälper främst med uppdateringsflödet och tydligare status för användaren.
[Dokument och revisioner](/Users/rs/Desktop/bygg/analysis/dalux/docs/10-DOKUMENT-REVISIONER-FORDJUPNING.md), [koordinatkedjan](/Users/rs/Desktop/bygg/analysis/dalux/docs/12-KOORDINATER-FORDJUPNING.md)

5. Dalux: konkret inspiration för stora modeller.
Materialet visar progressiva renderpass med polygonbudget, spatial filtrering före exakt objektträff och separata data-/bas-/instansbuffertar.
För oss: intressant att jämföra med vår JSON-baserade geometriöverföring. Vi har redan arbetspass, cache och lokala renderkoordinater. Nästa relevanta experiment är därför att mäta kostnaden för format, geometriåteranvändning och GPU-uppladdning. Kartläggningen bevisar ingen viss hastighetsvinst hos oss.
[Rendering och modellbuffertar (line 50)](/Users/rs/Desktop/bygg/analysis/dalux/docs/03-RENDERING-OCH-PICKING.md:50)
