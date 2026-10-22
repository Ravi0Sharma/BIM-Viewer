# Utveckling och drift

## Git och importhistorik

D-073/D-074 kopplar projektroten `bim/` till `https://github.com/Ravi0Sharma/Byggblick.git` som `origin`, med grenen `main`. Frontend och backend, tester, driftkonfiguration, krav/design, guider samt datakitets script, källregister, frågor och rapporter versionshanteras tillsammans.

Aktuell import enligt D-074 består av 47 kortnamngivna commits: 20 backendcommits den 21 oktober 2026, fördelade 09:00–18:00, och 27 övriga den 22 oktober, från 09:00 till importförberedelsen, tidszon Europe/Stockholm. Författar- och committider överensstämmer. Grupperingen importerar befintliga filer; exakt timfördelning är vald metadata, inte verifierade arbetstider. Mellanliggande importcommits är inte separata verifierade releaser. Den första historiken med 45 commits idag enligt D-073 ersattes efter användarens datumändring; en lokal backupgren och Git-bundle bevarar den. Ingen tidigare lokal Git-historik fanns före importen och fjärrrepot var då tomt.

`.gitignore` håller `.env` och privata miljövarianter, lokala databaser, nyckelfiler, virtuella miljöer, byggresultat, testcache, runtime samt stora original/IFC-/PDF-bearbetningar lokala. Båda ofyllda miljöexemplen följer med. Rådata återhämtas enligt [datakitet](../bim-data/README.md); ett klonat repo innehåller inte den lokala dataprofilen. Privata materialunderlag förblir undantagna.

D-097 delar nästa befintliga leverans i 20 nya lokala commits den 23 oktober 2026. D-074:s 47 importcommits bevaras. Funktionsgrupperna delar slutlig integration och verifiering; varje mellancommit är inte en separat körverifierad release. Ingen push ingår i denna beställning.

`git push -u origin main` publicerar och sätter upstream när GitHub-skrivåtkomst finns. Remote-konfiguration och lokal commit är skilda från genomförd push. Commitnamnet är repo-lokalt `Ravi0Sharma`; befintlig konfigurerad e-post används. Ingen global identitet ändras.

Ny standardapp: `workspace.main:app`. Äldre `main:app`, `ffu.db`, `data/` och `data_tagged/` bevaras; de läses inte automatiskt av den nya arbetsytan. Kommandon nedan utgår från projektroten om inget annat anges.

## Lokal start

Python 3.11 verifierades lokalt; containern använder 3.12. Frontend bygger med Node 22 i Docker. En befintlig `.env` ska inte skrivas över. Se [exempelkonfigurationen](../bim-main/.env.workspace.example); värden kan sättas i servermiljön. Standardläget gör inga externa AI-anrop.

```sh
cd bim-main/backend
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements-workspace.txt
SITE_PASSWORD='' WORKSPACE_AI_MODE=sources WORKSPACE_RUN_WORKER=1 WORKSPACE_ENABLE_DEV_ENDPOINTS=0 PERSIST_DIR=../.runtime/local .venv/bin/python -m uvicorn workspace.main:app --host 127.0.0.1 --port 8000
```

Tom/utelämnad `DATABASE_URL` ger en separat SQLite-databas under lagringsroten. För delad pilot: `DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE`. API och worker måste ha samma URL och bloblager.

```sh
cd bim-main/frontend
npm ci
npm run dev
```

Öppna `http://127.0.0.1:5173`. Vite proxar `/api/v1` och `/auth` till port 8000; `BACKEND_URL` kan ändra målet. Samma proxy finns för `npm run preview`. Produktionsbygget serveras direkt av nya FastAPI när `frontend/dist` finns.

För separat worker: sätt `WORKSPACE_RUN_WORKER=0` i API och kör med samma servermiljö:

```sh
cd bim-main/backend
.venv/bin/python -m workspace.worker
```

`--once` bearbetar väntande jobb och avslutar. Demo skapas bara med uttrycklig knapp/endpoint och `WORKSPACE_ENABLE_DEV_ENDPOINTS=1`; den består av märkt exempelrapport och egen exempelgeometri. Testbyggnader och demo är inte kundunderlag.

## Konfiguration

| Variabel | Standard och innebörd |
| --- | --- |
| `DATABASE_URL` | Tomt: lokal SQLite. PostgreSQL för delad databas. |
| `PERSIST_DIR` | Lokal separat `.workspace-data`; arbetsytan lägger data under `workspace/`. |
| `SITE_PASSWORD` | Tomt: ingen grind. Annars gemensam cookie-session, inte användarroller. |
| `WORKSPACE_RUN_WORKER` | `1` startar inbyggd worker; annars separat process. |
| `WORKSPACE_ENABLE_DEV_ENDPOINTS` | Endast `1` öppnar demo-seed/process-pending. Standard stängt. |
| `WORKSPACE_AI_MODE` | `sources` standard. `openai` aktiverar externa AI-anrop. |
| `OPENAI_API_KEY` | Krävs bara för explicit AI-läge. Skickas aldrig till frontend. |
| `CHAT_MODEL` / `ANALYSIS_MODEL` | Konfigurerbara modellnamn. Analys faller tillbaka till CHAT_MODEL; kodens reserv är `gpt-5.5`, inte en tillgänglighetsgaranti. |
| `WORKSPACE_MAX_UPLOAD_MB` | 100 MB per fil. |
| `WORKSPACE_JOB_TIMEOUT_SECONDS` | 180 sekunder för PDF-/IFC-subprocess, högst 3600. |
| `WORKSPACE_S3_BUCKET` | Valfritt: gemensamt S3-lager med checksumkontrollerad lokal cache. |
| `WORKSPACE_S3_PREFIX` / `WORKSPACE_S3_ENDPOINT` | `workspace` / standard AWS-endpoint. |
| `AWS_REGION` | `eu-north-1`; credentials via vanliga AWS-miljövariabler eller IAM-roll. |

API och separat worker läser `bim-main/.env` vid start. Processmiljön har företräde; `.env` fyller endast värden som saknas. Ändrad `.env` kräver omstart av berörda processer. För AI-chatt behövs både `WORKSPACE_AI_MODE=openai` och `OPENAI_API_KEY`; en nyckel ensam ändrar inte standardläget. `GET /api/v1/capabilities` visar valt `aiMode`, men bevisar inte fungerande leverantörsanrop. Se [D-069:s körstatus](verification.md#d-069--ai-läge-från-konfiguration-22-oktober-2026).

Inga legacy LlamaParse-/embeddingnycklar behövs för den nya lokala indexeringen. PyMuPDF extraherar text per verklig sida; skannade sidor utan text märks och får inte uppfunnen text. D-090 aktiverar lokal OCR på helt textsaknade sidor när språkdata finns; se [installation och gränser](ocr.md).

## Containerpaketering

```sh
cd bim-main
docker compose up --build
```

Compose beskriver PostgreSQL 16, API och separat worker med databas-/filvolymer. API exponeras på lokal port 8000; en egen TLS/proxy behövs vid extern drift. Worker har 4 GB minnesgräns och två CPU. Sätt egna produktionsvärden via servermiljön. En enstaka Railway-service behöver ansluten PostgreSQL, beständigt bloblager och workerprocess; `railway.toml` ensam skapar inte detta.

Docker-daemon var inte igång under implementationens verifiering. Containerbygget och Compose-start har därför **inte körverifierats**. Lokal PostgreSQL, API, worker och frontend har körts separat; se [protokollet](verification.md).

## Backup, återställning och legacyimport

### Uppgradering till schema 2

D-066 kräver uttrycklig uppgradering för en befintlig schema-1-installation. Ny databas får schema 2. Kör med installationens befintliga `DATABASE_URL` och `PERSIST_DIR`; stoppa API och workers före uppgraderingen. Skriv aldrig över `.env`. Från `bim-main/backend`:

```sh
.venv/bin/python -m workspace.maintenance backup /ny/saker/plats/fore-schema2.zip
.venv/bin/python -m workspace.maintenance restore /ny/saker/plats/fore-schema2.zip --root /ny/tom/provaterstallning
.venv/bin/python -m workspace.maintenance upgrade
```

Restore uppgraderar gamla backuper endast i det nya målet. Kontrollera kopian före uppgradering av originaldatabasen och starta sedan API/worker med samma profil. Uppgraderingen är additiv: anteckningsbaslinjer och kända modellgenerationer bevaras, äldre förlorad historik förblir okänd. En gammal server ska inte fortsätta skriva efter övergången. D-060:s `clear_demo_workspace.py --apply` är ett schema-1-engångsverktyg och vägrar schema 2 för att skydda revisionshistoriken.

### Backup och import

Backup tar en konsistent databassnapshot och samlar alla refererade original/artefakter med SHA-256. Målfiler skrivs inte över.

```sh
cd bim-main/backend
.venv/bin/python -m workspace.maintenance backup /ny/saker/plats/workspace.zip
.venv/bin/python -m workspace.maintenance restore /ny/saker/plats/workspace.zip --root /ny/tom/aterstallning
```

Återställning kräver tom databas och ny tom rot. `--database-url` väljer separat tom mål-PostgreSQL; utelämnat ger ny SQLite. Produktionsåtkomstdata ska hanteras i servermiljö. Skrivstopp behövs för slutlig övergång, trots att backupens databasläsning är konsistent.

Legacyimport är ett separat uttryckligt kommando. Standard gör endast inventering; `--apply` kopierar till nya arbetsytan, sparar gammalt ID → ny version och köar ny indexering. Ursprunglig databas öppnas read-only, gamla embeddings återanvänds inte, saknade filer redovisas. Tidigare överskrivna revisioner och datum kan inte återskapas.

```sh
cd bim-main/backend
.venv/bin/python -m workspace.legacy_import --database /gammal/ffu.db --files /gammal/data
.venv/bin/python -m workspace.legacy_import --database /gammal/ffu.db --files /gammal/data --building BEFINTLIGT_BYGGNADS_ID --apply
```

Gör backup och provåterställning först, kontrollera inventeringen och stoppa gamla skrivningar före slutimport. Implementationens tester använder egna syntetiska filer; befintlig `ffu.db` och privata PDF:er har inte migrerats automatiskt.

## Verifiering

### Semantiskt IFC-index för befintliga modeller, D-083

Nya IFC-importer får ett separat strukturerat produktindex. Befintliga generationer ändras inte automatiskt. Kör först inventering från `bim-main/backend` med rätt installationsmiljö (`DATABASE_URL`/`PERSIST_DIR`); `.env` fyller bara saknade värden:

```sh
.venv/bin/python -m workspace.index_models --building BYGGNADS_ID
.venv/bin/python -m workspace.index_models --building BYGGNADS_ID --apply
```

`--version VERSION_ID` kan upprepas för exakta äldre revisioner. Utan urvalsflaggor avses aktuella versioner i oarkiverade modeller. Utan `--apply` sker endast inventering. Verktyget kräver befintligt schema 2, verifierar originalets och återanvänd mesh-artefakts SHA-256, läser IFC-semantik och publicerar en ny generation utan ny triangulering. Gamla generationer/källor och original bevaras. Köad/pågående konvertering hoppas över; ändrad generation eller jobbpekare under extraktionen förhindrar publicering. Redan indexerade modeller hoppas över.

Publicering är atomisk per modellversion, inte för hela batchen. Om en senare fil felar finns tidigare lyckade generationer kvar. Kontrollera JSON-resultatet och kör om berörda återstående versioner. IFC utan användbar geometri kan fortfarande inte nyimporteras genom den befintliga mesh-konverteraren; semantiskt index ändrar inte dess importkrav. Äldre manifest får fortsatt `manifest-only` och ofullständig beräkningsstatus tills de indexerats. Ingen sådan driftomindexering ingår i kodändringens isolerade testkörningar.

### Testkommandon

```sh
cd bim-main/backend
.venv/bin/python -m pytest -q tests
```

För PostgreSQL: sätt `WORKSPACE_TEST_DATABASE_URL` till en separat databas vars namn slutar `_test`. Testerna raderar och återskapar endast de nya workspace-tabellerna där. Använd aldrig driftens databas.

```sh
cd bim-main/frontend
npm run typecheck
npm test
npm run build
npm run test:e2e
```

Playwright kräver startad ny backend med worker och frontend. `WORKSPACE_E2E_URL` ändrar klientadress. På macOS används installerad Google Chrome; annars Playwrights Chromium eller `PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH`. Testerna skapar egna byggnader i den anslutna arbetsytan; kör mot särskild testinstallation. Valda flöden dokumenteras i [verifieringsprotokollet](verification.md).

## Verkliga utvecklingsdata

[bim-data/README.md](../bim-data/README.md) innehåller hämtnings-/valideringskommandon, miljöversioner och källguider enligt D-053. Datakitet är separat från appens runtime och databas. Validatorn ger avsiktligt exitkod 1 vid det kända parserfelet i Dental Clinic MEP; läs rapporten och kör övriga steg separat. Återkörning med download_data.py --offline verifierar lokala hashes och hämtar inget. Ny källversion ska få separat körningsrot, inte skriva över gamla original.

Börja appprov med Duplex/DigitalHub och Ekerö-PDF. Sixty5 arc/plumbing/ventilation överskrider standardgränsen 100 MB och behöver särskilt isolerat konfigurations-/resursprov; Dental Clinics stora MEP-fil är dessutom parserblockerad. [A/B-protokollet](../bim-data/docs/ab-test.md) håller frågor/facit skilda och beskriver framtida jämförelse mot förbättrad BIM-sökning. Ingen B-implementation eller appimport ingick i dataleveransen.

## Lokal profil med verkliga underlag, D-060

Vanlig migrering skapar numera inga byggnader. Skapa en egen byggnad i appen; endast uttryckliga testfixturer använder Database.migrate(seed_demo=True). Ny legacyimport ska ange befintligt byggnads-ID via --building. Den rensade lokala dataprofilen startas med `sh bim-data/scripts/start_workspace.sh` från projektroten: befintlig PostgreSQL på 55432, API 8000, dev-endpoints av, en worker, 512 MiB uppladdning och 1 800 sekunders konverteringsgräns. Under massimport hjälpte två tillfälliga extra workers till; profilen använde då `sources` utan ändrad `.env`. [Användarguide och status](../bim-data/docs/browser-guide.md).

D-069 tar bort startscriptets hårdkodade AI-läge. Processmiljö → `bim-main/.env` → backendens standard `sources` avgör nu läget. Den lokala `.env` får uttryckligt `WORKSPACE_AI_MODE=openai` efter användarens begäran om fungerande AI-chatt; befintlig API-nyckel bevaras. Kör `WORKSPACE_AI_MODE=sources sh bim-data/scripts/start_workspace.sh` för lokala källutdrag. Starta om API/worker efter konfigurationsändring och kontrollera `capabilities` samt [körstatus](verification.md#d-069--ai-läge-från-konfiguration-22-oktober-2026). Chattens underlag är fortfarande text; modellvy, skärmbild och geometrisk kollisionsanalys ingår inte.

## Isolerat ärendechattprov, D-072

Det nya `tests/e2e/issue-chat-live.spec.ts` skapar syntetiska dokument, ärenden och historik. Kör det mot separat SQLite-rot, aldrig den vanliga dataprofilen. Exempel från `bim-main/backend`:

```sh
PERSIST_DIR=/private/tmp/bim-issue-test DATABASE_URL=sqlite:////private/tmp/bim-issue-test.sqlite SITE_PASSWORD='' WORKSPACE_AI_MODE=sources WORKSPACE_RUN_WORKER=1 WORKSPACE_ENABLE_DEV_ENDPOINTS=1 .venv/bin/python -m uvicorn workspace.main:app --host 127.0.0.1 --port 8014
```

Bygg frontend först. Från frontend: `WORKSPACE_E2E_URL=http://127.0.0.1:8014 npx playwright test tests/e2e/issue-chat-live.spec.ts`. Listvägen anropar ingen AI, även i openai-läge. Backendens `tests/test_issue_chat.py` provar providerfel med fake-klient. PostgreSQL-fullsvit kräver fortsatt separat databas med namn som slutar `_test`; testfixturerna raderar dess workspace-tabeller. [Körresultat](verification.md#d-072--ärendechatt-och-källkontroll-22-oktober-2026).

## Läsande prov mot verklig dataprofil, D-076

Med originalen och de 13 importerade DigitalHub-/Dental Clinic-/Sixty5-modellerna tillgängliga, kör från projektroten:

```sh
bim-main/backend/.venv/bin/python bim-data/scripts/verify_chat_real_models.py --output /private/tmp/chat-real-models.json
```

Provet jämför originalhash, konverterade GUID/typer och vånings-GUID samt 26 sökfrågor och sex urvalsgränser. Det skapar inga dialoger/ärenden och använder ingen extern AI. `--base-url` ändrar lokal API-adress, standard `http://127.0.0.1:8000`.

Det särskilda browserprovet läser en redan sparad D076-dörrdialog och blockerar skrivande API-anrop. Från frontend:

```sh
WORKSPACE_REAL_E2E=1 WORKSPACE_E2E_URL=http://127.0.0.1:8000 npx playwright test tests/e2e/real-model-evidence.spec.ts
```

Det hoppas över utan opt-in och kräver den lokala importen samt provdialogen; det ersätter inte isolerade tester och ska inte blandas med den skrivande browser-sviten ovan. [Omfattning, resultat och begränsningar](real-buildings-verification.md).

## Prov av planritningens sidkoppling, D-084

Ingen ny schemamigrering krävs från schema 2. Kör backend `.venv/bin/python -m pytest -q tests/test_plan_pages.py` och frontendens vanliga typkontroll/test/bygge. `tests/e2e/plan-pages.spec.ts` skapar syntetiska byggnader och PDF-revisioner; kör endast mot isolerad backend med worker och sources-läge. Vite kan använda BACKEND_URL för separat testport; WORKSPACE_E2E_URL väljer frontend. [Körstatus](verification.md#d-084--säker-sidkoppling-för-planritningar).

## Åtgärdade underlagsluckor, D-090–D-092

Installera/verifiera språkdata enligt [OCR-guiden](ocr.md). Den vanliga lokala profilen tar därefter `TESSDATA_PREFIX` från runtime-katalogen om ingen extern variabel satts. Starta om API/worker; befintliga PDF-index kräver omindexering.

```sh
bim-main/backend/.venv/bin/python bim-data/scripts/setup_ocr.py --offline
bim-main/backend/.venv/bin/python bim-data/scripts/recover_dental_mep.py --download --convert
bim-main/backend/.venv/bin/python bim-data/scripts/apply_data_gaps.py --apply
bim-main/backend/.venv/bin/python bim-data/scripts/apply_data_gaps.py
```

Ta databasbackup först. Apply-scriptet gäller den befintliga lokala importprofilen, kontrollerar originalhashar, bevarar äldre generationer och återanvänder registrerade jobb/modellhashar. Utan `--apply` läser det status och uppdaterar lokal rapport. Dental-exporter får egna modellidentiteter; korrupta IFC-Bench MEP förblir bevarad och underkänd. Scriptet godkänner inga förslag.

Kollisioner/rör startas i Granska underlag, eller via `analysis-jobs` med `type:model-analysis`. Samma worker, lease/cancel och `WORKSPACE_JOB_TIMEOUT_SECONDS` gäller. Stora modeller kan ge ofullständig täckning eller timeout; använd rapportens räknare. [Användning](model-analysis.md), [verifieringsresultat](verification.md#d-090d-092--ocr-dental-och-modellanalys).

DigitalHubs fyra aktuella modellrevisioner omindexerades enligt D-093 den 23 oktober 2026. [Generationer och kontroll](verification.md#d-093--digitalhub-index). Övriga äldre modellindex ändrades inte. Ladda om arbetsytan för att hämta nya generationspekare; sparade historiska källor fortsätter öppna sin tidigare generation.
