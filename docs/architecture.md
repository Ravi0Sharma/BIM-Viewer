# Arkitektur

Den aktiva arbetsytan är implementerad i `bim-main/frontend/src/workspace` och `bim-main/backend/workspace`. Docker och frontendens startpunkt använder denna enda appversion. Den äldre dokumentappen är historik enligt [repoinventeringen](repo-audit.md); dess databas och original kan fortfarande läsas av den uttryckliga `workspace.cli.legacy_import` utan gammal appkod. Detta är en körbar pilot, inte en verifierad produktionsinstallation.

## Delar och samband

```mermaid
flowchart LR
  UI[React arbetsyta] -->|JSON och SSE /api/v1| API[FastAPI workspace]
  API --> DB[(PostgreSQL / lokal SQLite)]
  API --> Blobs[Oföränderliga original och artefakter]
  Worker[Separat worker] --> DB
  Worker --> Child[PDF / IFC i tidsbegränsad subprocess]
  Child --> Blobs
  Worker -->|Valfritt och explicit| AI[OpenAI]
  UI --> PDF[PDF.js med lokal worker]
  UI --> Model[xeokit SceneModel]
```

API och worker delar databas och bloblager. Compose har separata processer, PostgreSQL 16 och beständiga volymer. På samma maskin används delad filvolym; på skilda maskiner konfigureras S3 med lokala cachemappar. SQLite och inbyggd worker är avsedda för lokal utveckling. En egen databasbackad kö används, inte den tidigare föreslagna Procrastinate-kön; se D-041 i [besluten](decisions.md).

## Original, version och publicering

En byggnad äger dokument, modellfiler, problem, konversationer och jobb. Varje uppladdning får eget blob-ID, SHA-256, dokumentversion och jobb. Filnamnet avgör inte lagringsidentiteten. Original publiceras före databasreferensen; ett fel kan lämna en orefererad blob, men ersätter aldrig ett tidigare original.

En indexgeneration äger sina chunks. Arbetaren sparar allt i en transaktion efter kontroll av jobbets claim-token och giltig lease. Reindexering behåller gamla generationer och chattens gamla källor. Endast en lyckad senare versionssekvens får flytta dokumentets aktuella pekare framåt. Misslyckade eller avbrutna jobb lämnar tidigare färdig revision tillgänglig.

Jobb har en beständig kö, heartbeat, återtagning efter förlorad lease, högst tre försök och uttryckligt retry/cancel. PDF och IFC körs i separat subprocess med tidsgräns. Compose begränsar worker till 4 GB och två CPU; lokal worker har ingen motsvarande minnesgräns. Databas- och lagringsdetaljer finns i [backend](backend.md).

## Gränssnitt och koordinater

Arbetsytan håller ett valbart bibliotek till vänster, flikar för PDF/modell/jämförelse i mitten och en permanent chatt till höger. Problemkort länkar källor och återställer lagrad ritningspunkt eller modellpunkt med kameravy. Osparat arbete har en gemensam Spara/Kassera/Avbryt-grind. Sena hämtningar binds till aktuell begäran; konversationer och dokumentrevisioner har egna identiteter.

PDF-geometri sparas i sidans **oroterade PyMuPDF-rymd med origo uppe till vänster och fysiska punkter**. Sidan är 1-baserad. Servern extraherar full `pdfToPage`, CropBox, originalrotation och UserUnit efter att tillfälligt ha satt rotation till noll i minnet. Originalfilen ändras inte. PDF.js-vyn inverterar sin viewport och applicerar denna matris en gång. Kalibrering hör till exakt version/sida; ändrad skala markerar tidigare mått som inaktuella.

IFC konverteras med IfcOpenShell till mesh-JSON i meter: world placements bevaras och `(x,y,z)` går en gång till `(x,z,-y)`. Ingen individuell centrering flyttar disciplinmodeller i förhållande till varandra. `modelToBuilding` är identitet i denna pilot. IFC:s MapConversion/CRS tillämpas inte automatiskt; olika koordinatsystem behöver ett separat verifierat arbetsflöde. Objektidentitet binder modellrevision till IFC GlobalId. Ritnings- och modellplats sammanförs inte genom gissad 2D–3D-inpassning.

## Sökning och förslag

Standardläget `sources` fungerar lokalt och visar uttryckligen **Källutdrag**. Den nya sökningen är lexikal; den gamla appens embeddings och LlamaParse används inte. `WORKSPACE_AI_MODE=openai` aktiverar konfigurerad dokumentchatt samt strukturerad rapport-/bildanalys. Dokumentinnehåll behandlas som underlag, aldrig som appinstruktioner. Ett rapportförslags citerade text måste finnas i angiven källa.

Analysjobb fryser indexgeneration och, vid modellprov, kalibrering. Rapportfel får ingen påhittad position: de förblir Ej placerade tills användaren anger en plats. Modell från ritning är ett avgränsat schematiskt prov för en sida med känd skala. Lokalt vektorspår benämns inte AI-klassificerade väggar. En valfri visionmodell ger granskningsbara segment. Höjd och segment kan korrigeras; varje redigering skapar ny oföränderlig förhandsversion. Godkännande publicerar modellen, inte ett belagt as-built-resultat eller dolda installationer.

## Driftgräns och bevis

`SITE_PASSWORD` ger gemensam projektåtkomst; personkonton och rollbaserad behörighet ingår inte. Byggnadsscope valideras inom domänrelationerna, men är inte en säkerhetsgräns mellan användare i samma installation.

[Verifieringsprotokollet](verification.md) skiljer körda integrationer/webbläsarflöden från ej utförda kvalitetsprov. Externa AI/S3-anrop, representativa kund-IFC:er, stora filer och faktisk containerdrift kräver separat verifiering. [Utveckling](development.md) anger start, migration och återställning; [kravspårningen](traceability.md) visar funktionernas aktuella status.

UI-uppdatering D-049: verktyg och kontextkort är flytande inom visaren, biblioteket är infällt som nytt standardval. Flytten berör presentation och bibehåller koordinat-/API-kontrakten. Se frontendguiden.
