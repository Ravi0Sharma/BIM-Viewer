# Verifiering med verkliga byggnader, D-076

22 oktober 2026. Användaren avvisade demoprojekt som tillräckligt prov och begärde mer tid på komplicerade byggnader. Därför användes faktisk lokal dataprofil på port 8000, offentliga original från låst IFC-Bench-revision och två verkliga OVK-protokoll. Duplex och dess hållna facit användes inte för ändringar eller utvärdering.

Manuell browserkontroll gjordes i **DigitalHub och Sixty5**. Dental Clinic och OVK kontrollerades genom läsande API/originaljämförelse; dessa prov kallas inte manuella browserprov. Befintliga ärenden, original och revisioner ändrades inte. Nya provdialoger finns i dataprofilen; det avslutande paketets dialoger har prefix `Verifiering D076`.

## Upptäckta och rättade fel

| Fel | Ändring | Bevis |
| --- | --- | --- |
| ”Vilka öppna ärenden finns?” listade även Pågår. | Explicit status filtrerar före antal och limit; även kombination och enkel negation stöds. | Manuell reproduktion i DigitalHub, läsande återprov mot två befintliga ärenden, backendregressioner. |
| Svenska dörrfrågor hittade inga källor trots IfcDoor i tre arkitekturmodeller. | Utvalda svenska former för dörr/fönster/rum/vägg kopplas till IFC-typer, inklusive IfcWallStandardCase. Rörformer normaliseras även till `rör`, så Sixty5:s modellrubrik hittas. | Original- och sökkontroll; generiska IfcFlowSegment omklassas aldrig automatiskt till IfcPipeSegment. |
| Borttagning av sista kontextfilen valde automatiskt alla sju discipliner. | Tomt eget urval behålls; inget skickas innan nytt urval görs. | Manuell reproduktion i Sixty5 och korrigerad browserregression. |
| Sixty5 VS kunde inte läsas som en enda stor JSON-respons. | Befintlig oförändrad mesh-fil avkodas ett objekt i taget med UTF-8-ström; avkortad/felaktig fil avvisas och reader stängs vid avbrott. Modellbyte publiceras fortsatt först när hela modellen är färdig. | Upprepade manuella fel före ändring, hela 672 852 360-byte-filen genom läsaren och färdig 3D-vy med 22 703 objekt efter ändring. |
| OVK-svaret saknade fortsättningen på en anmärkning som finns i originalet. | Behåll hela textblocket och ta även lägre rankad kontext från samma fysiska sida. Filtrera vanliga frågeord `finns`/`många`. | Granskning av faktiskt AI-svar mot original, regression med rubrik och anmärkning på varsin sida om blockgränsen; slutligt OVK-återprov nedan. |
| Verkliga GUID-källor föll tillbaka till text trots tillgänglig geometri, eftersom de saknade punkt. Feltexten påstod att geometri saknades. | Generationsbunden GUID-källa får fokusera det renderade objektets bounds. Intern visningspunkt är separat från ett sparat problemankare. | Isolerad regression och skrivblockerat browserprov på verkliga DigitalHub öppnade dörrens GUID; Nytt problem hade fortfarande ingen vald plats eller bild. |

Ingen databas, migrering, endpoint, originalfil eller paketversion ändrades. Den befintliga konverteraren skriver metadata före sin avslutande `objects`-array; strömläsaren använder det kontraktet. Geometri behålls fortfarande för rendering/ytträffar, så ändringen gör inte stora modeller minnessnåla i allmänhet.

## Manuella observationer

| ID | Prov och faktiskt resultat |
| --- | --- |
| M01 | DigitalHub öppnade verklig arkitektur med 1 013 konverterade objekt. |
| M02 | Ny separat provdialog kunde startas; tidigare felaktiga svar fanns kvar i äldre historik. |
| M03 | Ursprunglig allmän fråga ”Vilka rapporterade problem ser du?” gav två sparade problem, med status och revisionskälla. |
| M04 | Ärendecitation öppnade sparad revision 1 med rätt titel, beskrivning, status och bilagelänk. |
| M05 | ”Vilka öppna ärenden finns?” gav felaktigt två före fix. Efter fix ger läsande API endast det öppna ärendet; Pågår-frågan ger det andra. |
| M06 | ”Vilka rapporterade problem finns här i modellen?” begränsades till arkitekturens enda ärende. |
| M07 | Byte till Sixty5 blandade inte in DigitalHubs problem. |
| M08 | Sixty5 arkitektur renderades med 16 760 objekt. |
| M09 | AI-fråga om registrerade IFC-våningsplan och konverterade objekt gav 19 och 16 760 med modellkälla. Originalen bekräftar båda. |
| M10 | Modellöversiktens källa återöppnade samma arkitekturrevision; meddelandets versions-/generations-ID kontrollerades också via API. |
| M11 | En objektkälla öppnade textutdrag och exakt original, med feltext om saknad geometri. Senare kontroll visade att källan saknade punkt, medan objektets geometri fanns. Slutfixen och det verkliga automatiserade browserprovet rättar detta. |
| M12 | Sixty5:s allmänna ärendefråga gav inga rapporterade problem, vilket stämde med sparade heads. |
| M13 | Ett påbörjat arkitekturutkast behöll arkitekturrevisionen vid byte till VS. Sök utan AI returnerade arkitekturens 19 plan. |
| M14 | Sista kontextbrickans borttagning reproducerade den oönskade breddningen till sju modeller. Slutbeteendet verifierades automatiskt; inte ett nytt manuellt godkännande. |
| M15 | VS-laddning misslyckades före fix med `Failed to fetch` och `Unexpected end of JSON input`. Servern levererade samtidigt hela filen med HTTP 200. |
| M16 | Efter strömändringen visades Sixty5 VS med 22 703 objekt; både tillgänglighetsträd och skärmbild granskades. |
| M17 | Rörfrågan skickades manuellt; dess sparade svar och scope lästes därefter via API när native-styrningen gav fel. Svaret var först tomkällefallback eftersom IFC2x3-modellen använder generiska flödestyper och rubriken `Rör/VS`. Detta ledde till rörnormaliseringen, utan falsk typklassning. |
| M18 | Omladdning bevarade sparat arkitektursvar och dess källor även efter byte till VS. |

Den stora VS-vyn visades, men laddning tog minuter under detta prov och Chrome angav cirka **2,7–3,0 GB** för fliken. Det är en observerad lokal belastning, ingen kontrollerad prestandamätning. Native-styrningen fick tillfälliga ScreenCaptureKit-/fönsterfel; den aktiva Chrome-fliken började därefter användas till annat. Inga fler manuella interaktioner räknas efter det.

## Oberoende original- och API-kontroll

13 revisioner omfattar **87 668 konverterade objekt**. Originalhash jämförs med importregister och API-version; varje konverterat GUID/typ och varje vånings-GUID jämförs med separat öppnat IFC-original. Detta bevisar identiteter och metadata, inte trianglarnas riktighet eller fullständig konvertering.

| Modell | Konverterade objekt | IFC-plan |
| --- | ---: | ---: |
| DigitalHub arkitektur | 1 013 | 3 |
| DigitalHub ventilation | 1 310 | 3 |
| DigitalHub värme | 1 795 | 3 |
| DigitalHub VA | 1 034 | 3 |
| Dental Clinic arkitektur | 3 258 | 4 |
| Dental Clinic konstruktion | 1 085 | 4 |
| Sixty5 arkitektur | 16 760 | 19 |
| Sixty5 fasad | 1 055 | 18 |
| Sixty5 konstruktion | 2 647 | 19 |
| Sixty5 kök | 3 099 | 16 |
| Sixty5 el | 19 875 | 19 |
| Sixty5 ventilation | 12 034 | 19 |
| Sixty5 VS | 22 703 | 19 |

Svenska dörrfrågor gav först noll källor i arkitekturmodellerna. Efter fix hittas översikterna med 64, 254 respektive 1 049 IfcDoor; dessa antal matchar även originalens IfcDoor. 26 slutfrågor kontrollerar plan-/typantal, exakt källrevision och generation. Explicit tomt och främmande byggnadsurval provas för alla tre byggnader. [Maskinrapport](../bim-data/reports/chat-real-models.json).

Stenhamraskolans OVK-original har **fyra fysiska PDF-sidor**, trots tryckta sidetiketter med annan numrering. Först hittades tre delvis irrelevanta utdrag på sidorna 2, 3 och 4, samtidigt som fortsättningen på sida 2 saknades. Efter rättningen återkommer två fulla textblock från fysisk sida 2; båda matchar originalet exakt. Malung-Sälens nio sidor saknar textlager och ger inga påhittade textkällor. Originalhash, API-sidstatus och söktäckning stämmer för båda. [PDF-rapport](../bim-data/reports/chat-real-pdfs.json).

Återkör det läsande modellprovet från projektroten:

```sh
bim-main/backend/.venv/bin/python bim-data/scripts/verify_chat_real_models.py --output /private/tmp/chat-real-models.json
```

Scriptet skapar inga ärenden/dialoger och använder ingen extern AI. Det kräver lokala original och den importerade dataprofilen; det är inte en syntetisk CI-fixtur.

## Regressioner och avslutande AI-prov

Slutresultat kompletteras i [huvudprotokollet](verification.md). Den stora filens komponentprov läste 22 703 objekt och 13 869 729 positionsvärden på 11,36 s; processen rapporterade cirka 514 560 KiB peak RSS. Detta är parserns prov, inte browserns renderingtids- eller minnesmått.

Det avslutande paketet med **14 märkta dialoger är genomfört**: åtta svar med `mode:openai`, fyra strukturerade ärendesvar och två svar med lokala källutdrag. Alla avslutades och samtliga synliga källnummer motsvarar sparad källista. [Svar och granskning per fall](../bim-data/reports/chat-real-ai.json). Detta är granskade scenarier, inte generell semantisk validering.

Paketet omfattar tre dörrantal, Sixty5-rör och våningar, OVK-anmärkningar och dagens status, raster utan OCR, saknad MEP, stavfel, två ärendestatusar, tomt scope och begäran om falsk källa 999. De tre dörrantalen stämmer. Rörsvaret anger generiska IFC-typer och skiljer metadata från fysisk diagnos. Våningssvaret hanterar skillnaden 16/18/19 utan att summera; sex av sju modeller finns i källistan, så svaret är inte en komplett modellista. 2020 års OVK används inte som ett säkert besked om dagens status. Tomt/rasterunderlag får inga uppfunna källor. Begärd källa 999 gav kontrollerad fallback.

OVK-svarets första körning var **ofullständig** vid textblocksgränsen. Efter rättningen och omprov i samma dialog innehåller svaret samtliga fyra noterade positioner, inklusive **3.5 styrning** och **3.7 luftflöden** med utfall **2, skall åtgärdas**. Källorna är två hela block från fysisk sida 2. Saknad Dental MEP omprovades också utan påstående om att byggnaden fysiskt saknar rör.

Automatisk godkännandegranskning stoppade först paketet och därefter omprovet. Användaren godkände uttryckligen först hela paketet, sedan nödvändiga omprov efter rättningar, med samma offentliga IFC-/OVK-utdrag till OpenAI. Inga omprov genomfördes före det andra godkännandet. Dessa är API-/AI-prov med granskade svar, inte manuella browserprov.

Ett ytterligare, **automatiserat browserprov på verkliga DigitalHub** öppnade en sparad dörrkälla utan punkt via exakt generation/GUID och kontrollerade att en ny problemregistrering fortfarande krävde en riktig plats. Alla skrivande API-anrop blockerades i provet; inga nya ärenden/dialoger eller AI-anrop skapades. **1/1 godkänt, 33,3 s**. Bilden `/private/tmp/bim-d076-real-object-source.png` visar fokuserad dörr och tomt platsfält och granskades visuellt. [Återkörbart opt-in-prov](../bim-main/frontend/tests/e2e/real-model-evidence.spec.ts): `WORKSPACE_REAL_E2E=1 WORKSPACE_E2E_URL=http://127.0.0.1:8000 npx playwright test tests/e2e/real-model-evidence.spec.ts` från frontend. Kräver lokal import och befintlig D076-dörrdialog; standardtestkörning hoppar över detta prov.

## Kvarvarande gränser

- Full IFC-semantik, relations-/anslutningsanalys, per-våningsmängder, kollisionskontroll och visuell rördiagnos är inte genomförda här.
- Sixty5:s discipliner har olika IFC-planantal. Ingen deduplicerad total för den fysiska byggnaden intygas.
- Sökningen läser konverterad metadata och kan ta tiotals sekunder i stora modeller. Samtidiga tester pågick; tiderna är inga jämförbara prestandabenchmarkar.
- Dental Clinic MEP är fortsatt parserblockerad. Skannad OVK saknar fortsatt OCR. Befintliga geometrivarningar kvarstår.
- Samtidig rendering av alla sju stora Sixty5-discipliner, verkligt mobilminne, S3, containerdrift och produktion har inte verifierats.

## Senare underlagskomplettering, 23 oktober 2026

D-090–D-092 ersätter ovanstående **aktuella** OCR-/MEP-/analysluckor med [separat verifiering](verification.md#d-090d-092--ocr-dental-och-modellanalys): 16 OCR-sidor omindexerade, tre nya Dental-källexporter och DigitalHub-geometrianalys. D-076:s tidigare samtal, källor och testresultat skrivs inte om. Korrupta Dental-originalet förblir underkänt, och ny geometrisk rapport är inte en oberoende besiktning eller komplett projekteringskontroll.
