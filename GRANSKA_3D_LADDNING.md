# Granska 3D-laddningen

[Samlad granskningslista](docs/TODO_GRANSKNING.md): U01–U03 gäller laddning, cache/minne och koordinater; U04/U07 gäller AI-läge och rapportanalys. Listan skiljer nuläge från undersökning och möjliga ändringar. Råanteckningarna nedan bevaras.

Kort startpunkt för granskning. Nuläget är beskrivet i [D-122](docs/model-switching.md#aktuellt-beteende-d-122); körda prov och begränsningar finns i [verifieringen](docs/verification.md#d-122--små-laddningspass-och-prioritet-vid-påslag). Ingen kod ändras av den här anteckningen.

## Filer i laddningen

- [loadWork.ts](bim-main/frontend/src/workspace/viewports/loadWork.ts): delar beräkning i korta pass och höjer prioriteten när en modell väljs.
- [meshStream.ts](bim-main/frontend/src/workspace/viewports/meshStream.ts): läser mesh-JSON från nätverksströmmen, ett objekt i taget, med format- och avbrottskontroller.
- [meshGeometry.ts](bim-main/frontend/src/workspace/viewports/meshGeometry.ts): förbereder geometri och index i pass; behåller originalpositioner för precisa träffar.
- [modelLoading.ts](bim-main/frontend/src/workspace/viewports/modelLoading.ts): hämtar, bygger, mellanlagrar och aktiverar modeller samt hanterar avbrott och städning.

Flöde: `ModelViewport` → `ModelLoading` → `LoadWork` och mesh-hjälparna → aktiv modell publiceras i visaren.

## Våningsidentitet och möjlig chattkoppling, D-127

`storeys.ts` identifierar en modellvåning med modellversion, `indexGenerationId` och IFC-vånings-ID. Modellvyn använder uttryckliga våningsval för geometri och anteckningar; namn eller höjd matchas inte automatiskt.

Chatten har redan fryst modell-/indexgeneration som källscope, ett verktyg som räknar registrerade IFC-våningar per modell och ett strukturerat `levelId`-filter. Den får inte automatiskt modellvyns flervåningsval. En möjlig förbättring är att låta användaren skicka valda våningar som uttryckligt chattfilter, med exakt version + generation + IFC-ID per våning. Då blandas inte våningar med samma namn eller ID från olika modeller/generationer. Format, enkel-/flervåningsbeteende och användarens val av scope behöver utredas; detta är ett förslag, inte implementerat beteende. Se [chattinventeringen](docs/chat-function-inventory.md#möjlig-chattkoppling-till-modellvåning-d-127) och [D-127](docs/decisions.md#generationsbundet-våningsurval-som-möjlig-chattkontext).

## Valt modellobjekt som chattkontext, D-128

Användaren kan klicka på ett objekt i 3D-vyn eller [objektlistan](bim-main/frontend/src/workspace/viewports/ModelObjectBrowser.tsx) och fråga chatten om det. Om modellversionen ingår i chatturvalet skickas objektets version, ID och `indexGenerationId` som referens. Chatten får inte hela 3D-geometrin. [Kodväg och begränsningar](docs/chat-function-inventory.md#valt-modellobjekt-i-chatten-d-128), [D-128](docs/decisions.md#valt-modellobjekt-som-chattkontext-i-3d-granskningsanteckningen).

## Granska före ändring

- Mät första synliga modell och hur snabbt gränssnittet svarar med riktiga stora modeller.
- Profilera kvarvarande stora synkrona steg, särskilt `JSON.parse` per objekt, xeokits geometri-/objektbygge och XKT-laddning. Små arbetspass är ingen hård tidsgräns.
- Kontrollera minne separat för CPU och GPU. Cachegränsen 256 MiB räknar CPU-geometri, inte allt browser- eller GPU-minne.
- Överväg worker först om profileringen visar att strömtolkning eller geometriomvandling fortfarande blockerar gränssnittet. xeokit-anrop flyttas inte automatiskt med den.

Detta är granskningspunkter, inte bekräftade fel eller beslut om implementation


Local review i capabilities kanske något sin ska bort 

Vi får går igenom nogrant t.ex aimode , report analys
