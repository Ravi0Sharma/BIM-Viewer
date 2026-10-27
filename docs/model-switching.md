# Mjukare modellväxling, D-121–D-122

## Revisionssäker retry och formatprov, D-148–D-149

Sparade vyer fryser nu samtliga synliga modellgenerationer. Första laddfel skiljs från misslyckat byte; Försök igen bevarar aktiv scen. Separat experiment mäter formatstorlek, geometriåteranvändning och WebGL-bufferanrop, utan byte av appens mesh-JSON eller renderer. [Beteende, mätresultat och gränser](dalux-improvements.md).

23–24 oktober 2026. D-121:s förundersökning följs av **implementerad D-122** efter användarens begäran om små arbetspass och omedelbar prioritering vid påslag. Omfattning: modellvisarens klientladdning för alla discipliner. Referensbildens exakta projekt är inte identifierat; verkliga DigitalHub/Sixty5 provas separat.

## CPU-skanning, D-138

26 oktober 2026. Objektströmmens numeriska partier skannas nu med inbyggd sökning efter klammer/citattecken, i block om högst 8 192 tecken. Detta minskar teckenvis JavaScript-kostnad; strängar/escapes och strikt `JSON.parse` behålls. `LoadWork` får checkpoints mellan block. Samma geometri, SDK-batcher, kanter, cache och publiceringskontrakt som D-122. Hela ett enskilt JSON-objekt buffras fortfarande och dess parsing/SDK-bygge kan blockera. [Mätningar, regression och gränser](verification.md#d-138--cpu-skanning), [återkörning](development.md#cpu-prov-d-138).

## Aktuellt beteende, D-122

- `LoadWork` ger valda modeller arbetspass med cirka **4 ms** budget och bakgrundsjobb cirka **2 ms**. Mellan passen används feature-detekterad `scheduler.postTask`. Fallback väntar 0 ms för valt jobb och 32 ms för bakgrund; browserns timergränser gäller. Prioritetsändring avbokar väntande continuation och köar om samma fortsättning direkt; hämtning och redan byggd geometri återanvänds. En dold visare ger sina jobb bakgrundsprioritet utan att avsluta gångläge eller återpublicera en färdig scen vid flikbyte.
- Strömmen kontrollerar budget mellan textblock om 8 192 tecken; geometriomvandlingen mellan block om 8 192 tal. Objektbygge, metadata och publiceringens lookup/filter får också pass. `preFinalize` flushar efter cirka 250 000 vertex, följt av yield. RTC-rutnät, Float64-världskoordinater och indexbredder bevaras.
- Om en påbörjad modell väljs bort kan den senaste fortsätta dolt med lägre prioritet. Vid återval innan den släppts höjs prioriteten på **samma jobb**. Hela önskade urvalet publiceras först när färdigt. Ett färdigt cacheobjekt behöver ingen ny artefakthämtning eller geometriomvandling.
- Högst **en** bortvald modell, färdig eller pågående, behålls i högst **30 sekunder**. Högst **256 MiB CPU-geometri** räknas från Float64-positioner och typade index. Gränsen gäller **inte totalt browser-/GPU-minne**. Ett större bakgrundsjobb avbryts vid gränsen; en större färdig bortvald modell förstörs. Nästa påslag laddar igen med högre prioritet. Aktiva modeller har ingen ny storleksgräns.
- Bara användarinitierade jobb fortsätter; inga nya discipliner förladdas automatiskt. Ny generation ersätter gammal cache. Okänd generation och XKT behålls inte som bortvald färdig cache. Byggnadsbyte monterar om visaren; explicit avbrott stoppar ofärdiga/bortvalda jobb, grafikavbrott/omstart/unmount frigör lagret. Tidigare aktiv vy bevaras vid fel/avbrott.
- Aktivt urval styr objektlookup, footer, anteckningar, våningar, gångytor, sparade vyer och bild-/chattkontext. Cache/staging är culled; återaktivering förbereder filter medan modellen är dold. Kamera/snitts appbounds räknas från aktiva modeller. SDK 2.6.114:s scen-AABB invalideras efter collidable-byte eftersom dess setter inte gör det själv.

Prioriteten påverkar väntande klientarbete. Den gör inte nätverk, server, JSON.parse av ett enskilt objekt eller ett pågående SDK-/GPU-anrop avbrytbart mitt i. XKT:s interna parser, allokering och vissa modellflaggor är fortsatt synkrona; budgeten är inget hårt 4 ms-löfte. PDF-rendering och backendens import-/analysjobb ändras inte.

Relationer: App/WorkspaceTabHost väljer exakta källor → [ModelLoading](../bim-main/frontend/src/workspace/viewports/modelLoading.ts) äger jobb/cache → [LoadWork](../bim-main/frontend/src/workspace/viewports/loadWork.ts) schemalägger [ström](../bim-main/frontend/src/workspace/viewports/meshStream.ts)/[geometri](../bim-main/frontend/src/workspace/viewports/meshGeometry.ts) → ModelViewport förbereder filter och publicerar atomiskt. Browserns inbyggda API; ingen ny dependency, worker, endpoint eller migration. [Specifikationens dynamiska prioritet](https://wicg.github.io/scheduling-apis/) och [Chromes yield-förklaring](https://developer.chrome.com/blog/use-scheduler-yield?hl=en) stödjer uppdelat arbete; implementationen köar om väntande postTask med ny prioritet och AbortSignal.

[Körresultat, verkliga modellmått och kvarstående prov](verification.md#d-122--små-laddningspass-och-prioritet-vid-påslag). Nedan bevaras D-121:s ursprungsbedömning; rekommenderade värden där är historik, gränserna ovan gäller nu.

## Nuläge vid förundersökningen, D-121

`App.onToggleModel` → `visibleModelIds` → `WorkspaceTabHost` väljer modellrevision/generation → `ModelViewport` laddar till en dold `SceneModel` och publicerar först när hela urvalet är klart. Tidigare färdig vy finns kvar under laddning. Gemensamma modeller återanvänds; bortvalda förstörs vid publicering. A → A+VS → A → A+VS bygger alltså VS två gånger. HTTP-cache kan återanvända bytes men behåller inte färdig CPU-/GPU-geometri.

Mesh-JSON strömläses objektvis. Loopen släpper huvudtråden efter cirka 12 ms arbete, men JSON.parse, geometriomvandling, createMesh/createEntity och finalize kör på huvudtråden. Detta är asynkron hämtning med uppdelat arbete, inte separat arbetstråd. Gångläge, modellplan och bildfångst väntar på färdig laddning; orbit är fortsatt aktiverat.

Källor: [App](../bim-main/frontend/src/workspace/App.tsx), [WorkspaceTabHost](../bim-main/frontend/src/workspace/viewports/WorkspaceTabHost.tsx), [ModelViewport](../bim-main/frontend/src/workspace/viewports/ModelViewport.tsx), [meshObjects](../bim-main/frontend/src/workspace/viewports/meshStream.ts), [prepareMeshGeometry](../bim-main/frontend/src/workspace/viewports/meshGeometry.ts). [D-102](large-models.md) beskriver befintlig minnes-/laddprofil, inte den föreslagna cachen.

## Rekommenderad ordning

1. **Återanvänd senaste bortvalda modellen.** Separera aktiva modeller från en begränsad cache i samma viewer. Avmarkering döljer modellen; återmarkering av samma revision/generation återanvänder färdig geometri. Börja med senaste bortvalda modellen, inte alla discipliner. Storleksgräns och livstid bestäms efter mätning; även en VS-modell kan vara stor. Töm vid byggnadsbyte, viewer-destroy och grafikavbrott; återanvänd aldrig annan generation. Detta ger störst direkt nytta för upprepad växling.
2. **Ge första laddningen mindre arbetspass.** Prova 4–6 ms som mätparameter, med extra paus vid interaktion. Använd feature-detekterad `scheduler.postTask`/`scheduler.yield` och fallback; bakgrundsprioritet passar förberedelse, användarvald laddning får inte svälta. Behåll färdig scen och visa en diskret status, exempelvis ”Förbereder VS…”. Publicera hela modellen när klar. Detta kan öka total laddtid men minska konkurrens med input/rendering. [Chromes primärkälla](https://developer.chrome.com/blog/use-scheduler-yield?hl=en) beskriver prioritet och yield; en stor synkron operation delas inte automatiskt.
3. **Worker först om mätningen visar behov.** Flytta i så fall strömtolkning och typed-array-beredning till en worker; överför arrayer med backpressure, utan växande kö eller dubbla geometriarkiv. Befintliga viewer-/SceneModel-anrop stannar i nuvarande tråd. GPU-uppladdning/finalize blir inte automatiskt bakgrundsarbete. [HTML:s workerstandard](https://html.spec.whatwg.org/multipage/workers.html#workers) stödjer fristående beräkning; detta är ett större efterföljande arbete.

Ladda inte automatiskt alla discipliner. Hämtning av enbart litet manifest förbereder inte den dyra geometrin. [D-102:s tidigare prov](large-models.md#mätning-och-stödd-omfattning) hade cirka 2,21 GiB högsta samplade renderer-RSS; en cache har därför en verklig minneskostnad. Den siffran gäller tidigare prov och är inte en ny cachemätning.

## Beroenden och fallgropar vid genomförande

- Cacheidentitet behöver revision, generation och källa; `sourceIdentity`/`sourceGeneration` finns redan. Versions-ID ensamt räcker inte vid omkonvertering. Äldre manifest med okänd generation behöver uttrycklig strategi.
- Aktivt urval ska ensamt styra objektlookup, footer, `onLoadedVersionsChange`, anteckningar, våningar, gångytor, sparade problem och bildens modellista. Cache är ingen synlig chattkontext.
- SDK:s `model.visible = true` sätter alla objekt synliga. Återapplicera objekt-/våningsfilter före renderingen. En dold modell ska heller inte vara pickbar eller styra scenens bounds. `collidable` och SDK:s cachade AABB måste provas; använd vid behov bounds från det aktiva modellurvalet. Nuvarande kod använder `scene.aabb` för bland annat helmodellvy och snitt.
- Snabba av/på under laddning behöver tydligt ägarskap: senaste önskade urval vinner, ingen dubbel scen med samma ID och ingen sen publicering efter avbrott. Bevara D-102:s städning och D-101:s kamera-/snittkontrakt.
- `finalize` är fortfarande synkron. Installerad SDK 2.6.114 har `preFinalize`, men tätare användning kan skapa fler renderlager. Prova först efter profilering; inget SDK-byte eller nytt modellformat krävs för första steget.

Inga nya paket, API:er, migreringar eller konverterade artefakter behövs för cache och uppdelat arbete. Worker kan senare använda browserns inbyggda API och Vites befintliga paketering.

## Förundersökningens prov, D-121

Isolerad Vite på port 5186, separat headless Chrome och syntetisk browserharness. Alla API-/auth- och externa anrop blockerades i det särskilda VS-provet; ingen projektdatabas användes.

- Nuvarande A → A+VS → A → A+VS: A hämtades en gång, VS två gånger.
- Direkt SDK-prov med 2 048 VS-objekt: tre dölj/visa-cykler med visible/pickable/collidable behöll samma modell- och objektinstanser, utan ytterligare hämtning eller pageerrors. Synkront arbete inklusive tvingad render var 7,8 / 6,2 / 5,8 ms. Små upprepade golvmeshar, ingen riktig VS-prestandaprognos och inget mått på tid till färdig skärmbild.
- Befintligt `viewer-loading.spec.ts`: 1 godkänt. Täcker avbruten ström, CPU-yield, generationsåterförsök, scenstädning och grafikavbrott.

SDK-provet ändrar flaggor direkt och går förbi Reacts urval/filter. Det visar teknisk möjlighet, inte en färdig appcache. [Full körstatus och kvarstående prov](verification.md#d-121--mjukare-vs-växling).

D-121:s föreslagna acceptans: verklig VS i minst tre av/på-varv, snabba motstridiga val, generations-/byggnadsbyte, avbrott, minnesgräns/eviction och dold modells påverkan på kamera, snitt, picking, anteckningar och bildkontext. Mät input-/framegap, tid till synlig modell samt heap/backing och renderer-RSS. [D-122:s utförda prov och återstående gränser](verification.md#d-122--små-laddningspass-och-prioritet-vid-påslag) ersätter inte denna historik med påhittade godkännanden.
