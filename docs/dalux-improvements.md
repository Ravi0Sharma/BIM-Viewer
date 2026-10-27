# Sändkö, sparad vy och formatprov

26 oktober 2026. Implementerar den begärda omfattningen från [inspo punkt 3–5](../inspo.md#inspirationspunkter). Dalux-underlaget ger inspiration; det bevisar inte beteende eller prestanda i vår app. [Beslut D-147–D-149](decisions.md#dalux-inspiration-punkt-3-5), [körda kontroller](verification.md#d-147-d-149--dalux-inspiration).

## Sändkö, D-147

**Spara problem** för ett nytt problem skriver titel, beskrivning, arbetsstatus, källor, exakt plats och alla valda `File`-bilagor i en enda IndexedDB-transaktion. Först efter commit får formuläret stängas. Full/avstängd lokal lagring lämnar formuläret kvar. Vanliga osparade formulär är fortfarande minnesutkast; kön skapas vid uttrycklig sparning.

Sändkön visas ovanför arbetsytan, filtrerad på vald byggnad:

| Tillstånd | Betydelse |
| --- | --- |
| Sparat lokalt | Transaktionen är klar; sändning har ännu inte försökt. |
| Väntar | Pågående försök eller tillfälligt anslutnings-/serverfel. Original och återstående bilagor finns lokalt. |
| Skickat | Problem och samtliga bilagor har kvitterats; aktuell serverpost har återlästs. |
| Behöver åtgärdas | Postspecifikt fel. Feltext och manuellt återförsök finns; nästa post kan skickas. |

Kön startar vid appöppning, sparning, `online`, manuellt återförsök och var 15:e sekund medan appen är öppen. Nätfel, timeout, HTTP 408/429/5xx stoppar körningen med posten väntande. Övriga fel markerar posten misslyckad och nästa fortsätter. Ingen service worker eller sändning med stängd app införs. En körning hanterar alla byggnaders köposter på samma origin; UI visar den valda byggnaden.

`issueOutbox.ts` använder `bim-issue-outbox/items`. `createRequestId` och ett separat beständigt bilage-ID genereras före sändning. Befintlig serverdeduplicering använder dessa nycklar och innehållshash. Efter kvitterat problem och varje bilaga skrivs checkpoint; efter förlorat svar skickas exakt samma payload/nyckel igen. Bilagebytes frigörs från kön efter respektive kvittens. Skickat-kvittot kan döljas manuellt. Web Locks samordnar flikar när API:t finns; serverdeduplicering skyddar identiska create/upload även vid samtidiga försök.

**Öppna för åtgärd** återöppnar en misslyckad post. Före kvitterad create ersätts den gamla lokala posten atomiskt när det rättade formuläret sparas, med ny create-nyckel. Efter kvitterad create öppnas det befintliga serverproblemet med återstående bilagor och deras ursprungliga nycklar; lyckad direkt sparning tar bort köposten. Ingen automatisk konfliktöverskrivning. **Ta bort lokalt** kräver användarens uttryckliga bekräftelse och raderar inga serverdata.

Avgränsning: kön gäller **nya registreringar**. Befintliga problem redigeras fortsatt direkt mot revisionskontrollerat API. Ingen fullständig offlineapp, cachning av modeller/PDF eller offlineinloggning. Kön överlever omladdning, men radering/eviktion av webbplatsdata tar bort lokal data; serverbackup innehåller inte oskickade webbläsarposter. Installationens befintliga gemensamma åtkomstmodell består. Inga nya paket eller databasändringar.

## Exakt sparad modellvy, D-148

`ModelLocation.modelGenerations` binder varje synlig modellversion till dess generation. Ytvalet fryser kartan tillsammans med huvudmodell, verklig världspunkt, kamera, filter och bild. Servern kontrollerar byggnad, version och generation samt att ankarets generation överensstämmer med kartan. Äldre API-anrop utan karta får aktuella kända generationer frysta vid den nya sparningen; historiska journalposter skrivs inte om.

`modelViewSources.ts` väljer explicit sparad version/generation utan senaste-fallback. Ny modellrevision eller omindexering flyttar inte ett sparat ankare. Äldre vy med känd ankargeneration men okända andra generationer visar endast ankarmodellen med tydlig varning. Okänd ankargeneration eller saknad sparad revision visas som fel. Ritningspunkt ligger fortsatt i exakt PDF-revision/sida; den konverteras inte till en modellpunkt. Bilagor och äldre ärendekällor fortsätter använda befintliga frysta revisionssnapshotar.

Modellvisaren skiljer **Första laddningen misslyckades** från **Uppdateringen misslyckades**. Ett vanligt laddfel får **Försök igen**, som bevarar aktiv scen tills nästa modell är färdig. Grafikfel och avbruten laddning behåller omstartsåtgärden. Modellnamn i vyn visar revision. Serverns publicerade revision, begärd vy och faktiskt visad modell hålls fortsatt isär.

## Format och GPU-anrop, D-149

Isolerat experiment utökar [viewer-cpu](../bim-data/experiments/viewer-cpu/README.md). Produktionsvisaren använder fortsatt mesh-JSON. `format-audit.mjs` läser samma objektström, packar Float64-positioner/normaler + Uint32-index och JSON-metadata, återläser och jämför samtliga tal och metadata. Normaliserad translation får räknas som återanvändbar bara när varje ursprungskoordinat kan återskapas exakt. SHA-256 inkluderar längder, topologi och normaler; material ligger kvar per objekt. Rotation/skalning matchas inte.

Kört ett varv per modell, samma lokala publika VS-artefakter som D-138:

| Mätning | DigitalHub | Sixty5 |
| --- | ---: | ---: |
| Objekt | 1 034 | 22 703 |
| Original mesh-JSON, byte | 103 503 081 | 672 852 360 |
| Packade objekt inkl. metadata/header, byte | 53 384 410 | 376 012 793 |
| Binär geometri före återanvändning, byte | 51 245 592 | 329 672 344 |
| Unik geometri + uppskattade referenser/translation, byte | 44 619 376 | 170 974 816 |
| Återanvändbara objekt utöver första kopian | 54 | 12 206 |
| JSON.parse för objekten, ms | 197,2 | 1 349,8 |
| JSON-header + typed-array-vyer, ms | 5,6 | 98,1 |
| Normalisering/hash för återanvändning, ms | 216,2 | 1 550,7 |
| WebGL bufferData/SubData, inskickade byte | 55 319 817 | 349 345 045 |
| CPU-tid i dessa WebGL-anrop, ms | 8,6 | 43,5 |

**Tolkning:** storlek och återanvändning motiverar fortsatt transport-/instansprov. Decode-tiderna är mikroprov med redan tillgängliga bytes, inte jämförbara hela laddkedjor. WebGL-tiden mäter CPU-anrop och omfattar buffertar under laddning/första rendering; asynkron GPU-exekvering mäts inte. Ingen komprimerad nätverksjämförelse, ny produktionsloader eller SDK-instansrendering ingår. Ett varv per modell ger ingen generell tidsvinst. [Maskin, källhashar, råa tider, paritet och gränser](../bim-data/reports/dalux-format-gpu.json).

## Ägare och beroenden

- `IssueEditor` → `issueOutbox` → IndexedDB → befintliga create/upload/get-API:er; `IssueOutbox` visar status och återställning. Befintlig redigering använder `entityRevision`.
- `ModelViewport` → `types` → `core/schemas.Location`/`core/references.validate_location` → befintliga problem-/revisionsposter → `modelViewSources`/`WorkspaceTabHost` → `ModelLoading`.
- Experimentet → befintliga lokala modellartefakter, `meshStream`, `LoadWork`, xeokit, Vite och Playwright. Ingen appdatabas, AI-tjänst eller extern nedladdning.
