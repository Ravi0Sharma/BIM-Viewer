# Agentuppdrag: hämta och organisera utvecklingsdata för BIM-MVP

Datum: 2026-10-22. Instruktionen ska kunna lämnas direkt till en kodagent med internetåtkomst och en lokal arbetsyta.

## Uppdrag

Ladda ner nedanstående utvalda modeller, frågor, svenska ritningar och svenska rapporter. Organisera original och bearbetningar, verifiera filerna och dokumentera **varför varje källa behövs för MVP:n**. Utför arbetet; stanna inte vid en lista med länkar eller en plan.

MVP:n omfattar dokument-/BIM-chatt med källhänvisningar, flera våningsplan och disciplinmodeller, förstapersonsvy, skadeärenden med bilaga, en informationsruta, PDF-markeringar, mätning, revisionsjämförelse och mobil webb. AI från ritning till modell är också ett mål, men kräver separat matchat ritning–modell-material.

Arbeta i `bim-data/` i projektets befintliga arbetsyta. Anpassa till befintliga instruktioner i projektet. Detta uppdrag gäller data och dokumentation; det omfattar inte att bygga själva appen.

## Urval och arbetsregler

- Använd endast de uttryckligen valda källorna nedan. Prioritera användbara, samhörande filer framför mängd.
- **TUM GNI ingår inte.** Detta är ett användarval, inte ett påstående om att datasetet är skadligt eller undermåligt.
- Hämta inte hela IFC-Bench. Hämta endast projektmapparna `digital_hub`, `sixty5`, `dental_clinic` och `duplex`, samt de små metadata-/frågefiler som anges nedan.
- Hämta inga `fantasy_*`-modeller eller andra projekt från TUM:s studentmaterial. Övriga IFC-Bench-projekt är också utanför starturvalet.
- Ingen Mercell/TendSign, registrering, inloggning, betalning, intresseanmälan, kontakt med kommuner eller mejlförfrågan.
- BIMcollab, Snowdon Towers, ResBIM, LivingBIM och andra tidigare nämnda dataset ingår inte i denna första körning. De ska inte läggas till automatiskt för att fylla ut volymen. ResBIM kan utvärderas separat när ritning-till-modell ska utvecklas.
- Om en källa kräver konto eller inte fungerar: dokumentera exakt URL, fel och datum och fortsätt med nästa. Gör högst två försök vid tillfälliga nätfel. Gör ingen ny bred källjakt.
- Använd offentliga hämtningar utan token där det går. Kringgå inte åtkomstkrav. Vid en miljö som blockerar all extern filhämtning: bevara färdiga skript och en exakt körinstruktion, och redovisa att inga originalfiler hämtades.
- Behåll originalfiler oförändrade. Spara normalisering, textutvinning, uppdelning och konvertering separat.
- Skapa inte påhittade skadeärenden, ritningar, revisionspar eller facit och presentera dem som källdata.

## 1. Internationella huvudprojekt

Gemensam distributionskälla: <https://huggingface.co/datasets/sylvainHellin/ifc-bench>

Läs och spara `README.md`, respektive `model_card.md` och `license.txt`. Modellernas egna licenser gäller; datasetkortets övergripande CC BY 4.0 ersätter inte varje modells licens. Bekräfta licensuppgifterna i den faktiskt hämtade versionen.

| ID / projektmapp | Innehåll enligt källan | Varför vi behöver det | Licens enligt projektbeskrivningen |
| --- | --- | --- | --- |
| `digital_hub` | Arkitektur, värme, sanitet/rör och ventilation i separata IFC. Spegelmappen listar ungefär 68 MB. | Första huvudprojekt för att kombinera A/V/VS, välja objekt, växla disciplin och behålla kamerans läge. | MIT |
| `sixty5` | Arkitektur, konstruktion, ventilation, rör, el, fasad och kök. Spegelmappen listar ungefär 840 MB. | Större bostadsprojekt för flera plan, många discipliner och realistiska laddnings-/mobiltester. | CC BY 4.0 |
| `dental_clinic` | Arkitektur, konstruktion och MEP. | Annan byggnadstyp för rum, dörrar, installationer och mer komplex objekt-/rumsinformation. | CC BY 4.0 |
| `duplex` | Arkitektur och MEP. | Mindre referensprojekt för snabb import, felsökning och grundläggande navigation. | CC BY 4.0 |

Öppna filförteckningar:

- DigitalHub: <https://huggingface.co/datasets/sylvainHellin/ifc-bench/tree/main/projects/digital_hub>
- Sixty5: <https://huggingface.co/datasets/sylvainHellin/ifc-bench/tree/main/projects/sixty5>
- Dental Clinic: <https://huggingface.co/datasets/sylvainHellin/ifc-bench/tree/main/projects/dental_clinic>
- Duplex: <https://huggingface.co/datasets/sylvainHellin/ifc-bench/tree/main/projects/duplex>
- DigitalHubs ursprungliga utgivare: <https://github.com/RWTH-E3D/DigitalHub>
- Sixty5:s ursprungliga beskrivning: <https://github.com/buildingsmart-community/Community-Sample-Test-Files/blob/main/IFC%202.3.0.1%20%28IFC%202x3%29/SDK%20-%20S1/README.md>

Ladda ned samtliga IFC-filer i dessa fyra mappar, deras licenser, modellkort och eventuella förhandsbilder. Inventera faktiskt antal och storlek; utgå inte från totalsiffror i webbtexten. Spegelfiler och originalutgivarens filer får inte räknas som separata byggnader.

### Reproducerbar hämtning från Hugging Face

Använd `huggingface_hub` i en lokal virtuell miljö och dess `snapshot_download`. Det hämtar riktiga stora filer och undviker att en Git LFS-/Xet-pekare misstas för IFC-data. Ingen fullständig `git clone` ska göras.

1. Läs den aktuella fullständiga commit-SHA:n för `main` en gång.
2. Hämta hela urvalet från samma SHA och spara den i `sources.json`.
3. Använd följande urval som start för ett återkörbart skript:

```python
from pathlib import Path
from datetime import datetime, timezone
import json
from huggingface_hub import HfApi, snapshot_download

repo = "sylvainHellin/ifc-bench"
api = HfApi(token=False)
revision = api.dataset_info(repo_id=repo, revision="main").sha
selected = ["digital_hub", "sixty5", "dental_clinic", "duplex"]
patterns = [f"projects/{name}/*" for name in selected] + [
    "README.md", "LICENSE*", "docs/CHANGELOG.md",
    "questions/ifc-bench-v2.csv",
    "questions/eval-split-hellin2026.csv",
]
target = Path("bim-data/raw/ifc-bench") / revision
snapshot_download(
    repo_id=repo,
    repo_type="dataset",
    revision=revision,
    allow_patterns=patterns,
    local_dir=str(target),
    token=False,
    max_workers=4,
)
(target / "_snapshot.json").write_text(json.dumps({
    "repo": repo,
    "revision": revision,
    "retrieved_at": datetime.now(timezone.utc).isoformat(),
    "projects": selected,
    "allow_patterns": patterns,
}, ensure_ascii=False, indent=2), encoding="utf-8")
```

Anpassa detta till körningens återupptagning: om samma körning redan har en sparad SHA, återanvänd den. En uppdatering ska bli en ny version, inte skriva över en tidigare snapshot. Spara även ett felresultat om hämtningen avbryts. Dokumentation: <https://huggingface.co/docs/huggingface_hub/guides/download>

## 2. Frågor och referenssvar från IFC-Bench

Hämta originalet `questions/ifc-bench-v2.csv` tillsammans med modellernas snapshot. Det lilla originalet behålls för spårbarhet; skapa en separat **aktiv delmängd** filtrerad på de fyra valda projektnamnen. Inga IFC-filer från andra projekt ska hämtas.

Varför: vi behöver kunna testa att chatten hittar objektegenskaper, räknar objekt, hanterar geometriska frågor och medger när information saknas.

- Behåll originalens `id`, `question`, `ground_truth`, `ifc_model`, `project` och `category` där de finns. Lägg till egna kolumner utan att ersätta originalen.
- ID är stabil identitet, inte radnummer. Luckor i ID-serien är tillåtna. Gör ingen omnumrering.
- Spara faktiskt antal rader per valt projekt och kategori. Kontrollera att refererade modellfiler finns. Lista olösta referenser.
- Källans olika vyer kan ange olika antal modeller/frågor. Dokumentera avvikelser; hårdkoda inte 1 027 rader som ett obligatoriskt godkännandekrav.
- Ett fält kallat `ground_truth` är ett referenssvar som ska kontrolleras, inte automatiskt ett verifierat facit.
- Kontrollera upp till 25 representativa frågor mot IFC, spridda över projekten och de kategorier som faktiskt finns. Prioritera antal dörrar/rum, mått, system och frågor med saknad information.
- Klassificera granskade svar som `verified`, `inconsistent`, `assumption_required` eller `not_checked`. Spara metod, enhet och berörda GlobalId där det går. Lägg egna korrigeringar i en separat fil.
- Kategori 4 innehåller ofullständig information. Ett uppskattat svar får inte bli ett säkert modellfaktum i vår chatt.
- Spara eval-split-filen om den finns i snapshoten. Använd dess ID för att återskapa utgivarens split; räkna verkliga matchningar efter filtreringen. För vår utveckling: håll minst ett helt projekt utanför promptjustering och träning som ett eget generaliseringstest. Märk detta som vår split, inte utgivarens.
- Räkna inte DigitalHub/Sixty5 en gång till bara för att de också ligger i IFC-Bench. QA-versioner är inte byggnadsrevisioner.

## 3. Svenska källor och varför de behövs

De svenska källorna kompletterar huvudprojekten. De ska registreras som **separata underlag**, inte som ritningar eller besiktningsresultat för de internationella byggnaderna.

### SE-SKR: skalenliga ritningsexempel

Källsida: <https://skr.se/byggandeochbostaderplanering/exempelritningarforbygglov.9178.html>

Hämta följande separata PDF-filer:

| Lokalt namn | Direkt fil-URL |
| --- | --- |
| `nybyggnad_plan.pdf` | <https://skr.se/download/18.1adb2f31199a3373631acf12/1759926341294/Planritningar%20nybyggnad%20av%20enbostadshus.pdf> |
| `nybyggnad_fasad.pdf` | <https://skr.se/download/18.1adb2f31199a3373631acf15/1759926341514/Fasadritningar%20nybyggnad%20av%20enbostadshus.pdf> |
| `nybyggnad_sektion.pdf` | <https://skr.se/download/18.1adb2f31199a3373631acf10/1759926341153/Sektionsritning%20nybyggnad%20av%20enbostadshus.pdf> |
| `tillbyggnad_plan.pdf` | <https://skr.se/download/18.1adb2f31199a3373631acf11/1759926341213/Planritningar%20tillbyggnad%20av%20enbostadshus.pdf> |

**Varför behövs detta?** Svenska rumsnamn, symboler, ritningshuvuden, måttsättning och planritningar behövs för PDF-markeringar, dokumentregister, kalibrering, mätning och dörrräkning. Separata plan/fasad/sektion ger också ett litet tydligt underlag för ritningstolkning.

**Kvalitet och begränsning:** SKR beskriver de separata ritningarna som skalenliga. Använd dessa, inte informationshäftets illustrationer, som mätunderlag. Läs sidstorlek och verifiera mot ett känt utsatt mått per sida. Detta är ritningsexempel; någon matchad IFC/HVAC är inte belagd. Nybyggnad och tillbyggnad är inte ett verifierat revisionspar.

**Rättighetsunderlag:** spara SKR:s publicerade uppgift om fri användning och spridning och beskriv sammanhanget. Påstå inte att materialet har CC BY-licens om det inte står så.

### SE-LTU: byggnadsdelar med skickbedömningar

Källsida: <https://zenodo.org/records/15829603>

Hämta datasetets listade IFC-filer, `Object Assessments.csv`, tillhörande egenskapsdefinition och metadata. Använd Zenodos filförteckning/API och deras faktiska fillänkar; hämta inte andra relaterade dataset.

Två verifierade ingångar:

- IFC-dörr: <https://zenodo.org/records/15829603/files/Door%20s00%20o01.ifc?download=1>
- Bedömningstabell: <https://zenodo.org/records/15829603/files/Object%20Assessments.csv?download=1>

**Varför behövs detta?** Objekt kan kopplas till en faktisk skickbedömning. Det hjälper oss testa informationsrutan, val av objekt och uppgifter om exempelvis färgskador, saknade delar eller vattenskador.

**Kvalitet och begränsning:** svensk forskningskälla från Luleå tekniska universitet; beskrivningarna är engelska. Det är enskilda återbrukade dörrar/fönster, inte en hel byggnad. Spara CSV:s originalfält och IFC-egenskaper. Kontrollera mappningen mellan objektnamn, fil och GlobalId; anta inte att namn eller alla uppgifter är identiska i CSV och IFC. Dokumentera skillnader som hittas.

**Rättighetsunderlag:** läs och spara licensfältet från den aktuella Zenodo-posten. Om det inte går att belägga snabbt, markera `public_access_only`, håll materialet separat och lägg ingen tid på mejlförfrågningar. Registrera det inte som fritt redistribuerbart eller godkänt träningsmaterial.

### SE-OVK: verkliga svenska ventilationsrapporter

| Lokalt namn | Direkt fil-URL |
| --- | --- |
| `stenhamraskolan_hus_b_2020.pdf` | <https://www.ekero.se/download/18.72401a4217531a60b6cb10b/1603109709216/Stenhamraskolan%20%28600B0%29%20byggnad%20B%202020.pdf> |
| `malung_salen_2017.pdf` | <https://malung-salen.se/download/18.2dadfe8818388f183fc942e/1664787119806/OVK%202017.pdf> |

**Varför behövs detta?** Dokumentchatten behöver svenska besiktningsanmärkningar, systembeteckningar, datum, tabeller och luftflöden för att kunna testas mot verkligt formulerade dokument. Testa även hänvisning till exakt PDF och sida.

**Kvalitet och begränsning:** offentlig kommunal dokumentation, men ingen matchad BIM är belagd. Anmärkningarna får inte placeras som verkliga fel i DigitalHub eller Sixty5. Dokumentens äldre datum ska bevaras; de är testunderlag, inte aktuella tekniska krav. Spara källhänvisningen och sidnumren. Ta inte med personers kontaktuppgifter i skapade testfrågor när de saknar betydelse för funktionen.

**Rättighetsunderlag:** offentlig nedladdning är inte i sig en öppen licens. Registrera `public_access_only` om inga tydligare villkor finns; håll originalen utanför ett publikt distribuerat datakit. Fortsätt med de övriga källorna utan någon rättighetsutredning eller kontakt.

## 4. Mappstruktur och filer som agenten ska skapa

Använd följande sökvägar och håll all dokumentation på svenska där det inte är oförändrad källdata:

```text
bim-data/README.md
bim-data/sources.json
bim-data/manifest.csv
bim-data/ATTRIBUTION.md
bim-data/raw/ifc-bench/<commit-sha>/...
bim-data/raw/se-skr/2026-10-22/...
bim-data/raw/se-ltu/<record-id>/...
bim-data/raw/se-ovk/2026-10-22/...
bim-data/processed/qa/selected_questions.csv
bim-data/processed/qa/reviewed_answers.csv
bim-data/processed/qa/our_project_split.csv
bim-data/processed/pdf/<source-id>/<document-id>/...
bim-data/processed/ifc/<project-id>/inventory.json
bim-data/docs/datasets/<source-or-project-id>.md
bim-data/docs/mvp-coverage.md
bim-data/docs/data-gaps.md
bim-data/reports/download-results.jsonl
bim-data/reports/validation-summary.md
bim-data/reports/blocked-and-skipped.md
bim-data/scripts/download_data.py
bim-data/scripts/validate_data.py
bim-data/requirements-data.txt
```

Originalens filnamn ska bevaras i rådata och manifest. För svenska HTTP-källor får tydliga lokala namn enligt tabellerna användas om originalnamnet och URL också finns i manifestet. Byt inte namn på allt till `arc.ifc` utanför respektive projektmapp.

`sources.json` ska innehålla: stabilt käll-ID, utgivare, land/språk om belagt, källa och originalkälla, hämtad version/SHA, åtkomst- och hämtningstid, rättighetsuppgift med belägg, syfte i MVP:n och kända begränsningar. Markera var IFC-Bench är distributionsspegel av en annan utgivare.

En rad per faktisk fil i `manifest.csv`:

```text
source_id,project_id,document_id,version_id,relative_path,original_filename,source_url,revision,format,discipline,size_bytes,sha256,downloaded_at,download_status,validation_status,rights_status,synthetic,notes
```

Använd tomt fält för okänd uppgift, inte påhittat nollvärde. PDF-sidregister ska separat ange `document_id`, `version_id`, sidindex, utskrivet sidnummer om läsbart, sidstorlek och eventuell text-/OCR-status.

## 5. Nedladdning och kontroll

1. Skapa källregistret innan stora hämtningar. Spara planerat filurval och kontrollera ledigt utrymme. Lägg stora binärer utanför vanlig Git-historik.
2. Hämta internationellt urval från en låst SHA. Inventera Svenska källornas faktiska fil-URL:er. Följ normala offentliga omdirigeringar.
3. Spara till temporär fil tills hämtningen är komplett. Kontrollera storlek och beräkna SHA-256. Jämför också med publicerad MD5/SHA där den finns. En lokalt beräknad hash utan extern jämförelse ska inte kallas källverifierad.
4. Kontrollera att svaret är en riktig PDF, IFC eller CSV och inte HTML för inloggning/fel. Avvisa LFS-/Xet-pekare som modellfiler. Extrahera arkiv med sökvägskontroll om arkiv används.
5. Läs samtliga hämtade IFC med IfcOpenShell. Spara schema, enheter, byggnader, våningsplan, objektantal, klasser, GlobalId och systeminformation. Läs discipliner schemamedvetet: IFC2x3 och IFC4 uttrycker inte alltid rör/kanaler på samma sätt.
6. För A/MEP i samma projekt: kontrollera placering, skala, höjd, orientering och bounding boxes. Överlappande bounding boxes räcker inte som bevis på samordning. Kontrollera också några identifierbara objekt/plan i vy om en visare finns; annars markera visuell kontroll som återstående.
7. Flagga om spillvatten, dagvatten, dränering och lutningar faktiskt går att identifiera. Ordet `Plumbing` räcker inte för att påstå att allt detta finns. Saknade eller otydliga system ska stå i `data-gaps.md`.
8. Öppna PDF med ett PDF-bibliotek. Spara antal sidor och text per sida. Flagga raster-/OCR-behov. Verifiera skalan i SKR:s separata planer mot måttsättning; OCR får inte skapa säkra mått utan kontroll.
9. Kontrollera LTU:s CSV/IFC-koppling och filtrera/granska IFC-Bench-frågorna enligt avsnitt 2.
10. Gör en snabb återkörning av skriptens register-/skipfunktion. Redan kompletta filer med samma källa/version/hash ska inte laddas ned igen. Redovisa kvarstående fel utan att kalla hela körningen lyckad.

För IFC bör en användbar fil minst kunna parsas och innehålla relevant modellstruktur och objekt. Skilj filintegritet, parse-resultat, användbarhet för ett visst test, visuell kontroll och rättighetsstatus. Spara varje resultat separat; ett grönt parse-resultat är inte ett intyg om projekteringskvalitet.

Använd befintlig projektmiljö eller en separat virtuell miljö. Vanliga paket för uppdraget är `huggingface_hub`, `ifcopenshell` och `pypdf`. Notera exakta använda versioner och Pythonversion i dokumentationen. Installera inte en ny tung BIM-/renderingsmiljö enbart för att få en kontroll att se färdig ut.

## 6. Dokumentera anledningen till varje källa

Skapa en kort `docs/datasets/<id>.md` för varje vald källa/projekt med:

1. Vad vi faktiskt laddade ner, från vem, när och i vilken version.
2. Varför det behövs och exakt vilka MVP-funktioner som kan testas.
3. Ett konkret test att genomföra och vilket facit eller belägg som finns.
4. Vad materialet inte täcker, samt upptäckta kvalitetsproblem.
5. Licens/rättighetsstatus med källhänvisning och eventuell attribution.
6. Lokala sökvägar och resultat av kontrollerna.

`mvp-coverage.md` ska innehålla en tabell för samtliga MVP-funktioner med käll-ID, lokala filer, testförslag, facitstatus och återstående lucka. Ange särskilt:

- **A/V/VS och flera plan:** DigitalHub och Sixty5; använd faktiskt inventerade discipliner.
- **Objekt/rumsfrågor:** de fyra IFC-projekten och filtrerade referensfrågor.
- **Svensk dokumentchatt:** OVK-rapporterna med exakta sidreferenser.
- **Svenska PDF-markeringar och mätning:** SKR:s separata ritningar.
- **Objektets skick och informationsruta:** LTU, efter verifierad objektmappning.
- **Mobil/prestanda:** jämför de faktiska små och större modellerna; notera bytes, objektantal och geometrisk komplexitet.

Följande ska redovisas som luckor om de inte faktiskt kan beläggas:

- Matchade PDF-planer och BIM för samma huvudprojekt.
- Verifierade kronologiska ritningsrevisioner med kända förändringar.
- Fullt identifierade avlopps-/dräneringssystem och lutningar.
- Verkliga skadefoton/rapporter med verifierad position i samma byggnadsmodell.
- Par av ritning och modell för att utvärdera ritning-till-modell.
- BCF-ärenden och bilagor som verifierat hör till de valda modellerna.

Skapa inga falska kopplingar för att fylla dessa luckor. Om egna testkopior eller svenska översättningar senare skapas ska de ligga under `processed/` eller `fixtures/`, vara tydligt märkta som bearbetade/syntetiska och hänvisa till originalet.

## 7. Klart när

- [x] De fyra tillåtna internationella projektmapparna är hämtade och inventerade, eller ett konkret blockerat/felaktigt resultat finns per projekt.
- [x] Inga extra projektmodeller, TUM GNI eller `fantasy_*`-modeller har hämtats.
- [x] Svenska SKR-, LTU- och OVK-filer är hämtade eller har ett dokumenterat felresultat.
- [x] Varje faktisk fil har källa, version, lokal sökväg, storlek, hash och separata statusuppgifter i manifestet.
- [x] Licenser, modellkort och attribution är sparade där de finns; osäkra uppgifter är inte presenterade som verifierade.
- [x] IFC/PDF/CSV har kontrollerats och resultaten sparats. Ej utförd visuell kontroll är tydligt angiven.
- [x] Aktiva QA-rader avser endast de fyra projekten. Ett granskat urval av referenssvaren och en egen projektbaserad split är dokumenterade, eller orsaken till att de inte kunde skapas är redovisad.
- [x] Varje källa har dokumenterad anledning, koppling till MVP och begränsningar.
- [x] Återkörbara hämtnings-/kontrollskript och miljöversioner finns sparade.
- [x] README visar vad utvecklaren ska öppna först, hur data används och vilka luckor som återstår.

Slutrapportera kort: antal hämtade projekt/filer, faktisk totalvolym, vilka som är användbara för respektive test, vad som blockerades och varför. **Kalla inte en källförteckning eller en färdig mappstruktur för en genomförd nedladdning.**

## Status vid överlämning

Denna Markdown-fil är arbetsinstruktionen. Den bifogade inklistrade texten har lästs och publika filförteckningar har kontrollerats. Stora originaldataset har inte laddats ner eller kvalitetsvaliderats i arbetet med instruktionen. Nästa agent ska utföra stegen och ersätta antaganden med observerade resultat.

### Utförd hämtning, 22 oktober 2026

Ovanstående överlämningsstatus beskriver läget när instruktionen skrevs. Uppdraget har därefter utförts: [54 originalfiler, 1 085 792 227 byte](bim-data/README.md), låst IFC-Bench-SHA, fyra projekt och de valda svenska underlagen. Alla hämtningar lyckades; 27 av 28 IFC parsas. Dental Clinic MEP:s parserfel, OCR-behov, referensfel och olöst LTU-mappning är dokumenterade. [Kontrollresultat](bim-data/reports/validation-summary.md), [MVP-täckning](bim-data/docs/mvp-coverage.md) och [kvarstående luckor](bim-data/docs/data-gaps.md) anger faktisk omfattning. A/B-underlag för nuvarande chatt mot förbättrad BIM-sökning är förberett; B och själva jämförelsen är inte körda/implementerade i denna dataleverans.
