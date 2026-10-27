# Viewer CPU experiment

Isolerad CPU-/SDK-mätning för DigitalHub VS och Sixty5 VS. Ingen databas eller app-API används. Lokal modellfil förhämtas som Blob före mättid; appens nätverk, manifest, React-publicering och hela input-to-paint-flöde ingår inte.

Kräver befintliga frontendberoenden, installerad Google Chrome och de redan importerade publika modellartefakterna. Kör en browsermätning åt gången.

```sh
VIEWER_CPU_BENCH=1 node bim-data/experiments/viewer-cpu/benchmark.mjs
```

Standard: tre varv per projekt; baseline 250000 vertex, 125000, 62500 och separat edges-off-diagnostik. Variantordning roteras per varv. Varje prov får nytt browsercontext.

På macOS kan kommandot startas som `caffeinate -i node ...` för att förhindra automatisk vila bara under körningen. Provet avbryts vid över 3 sekunders skillnad mellan väggklocka och monoton klocka, eller över 240 sekunder per varv. Avbrutna delrapporter bevaras separat och får inte räknas som godkända mätserier.

Flaggor: `VIEWER_CPU_PROJECTS=digital_hub,sixty5`, `VIEWER_CPU_VARIANTS=baseline,batch125k,batch62k,edges-off`, `VIEWER_CPU_CYCLES=3`, `VIEWER_CPU_REPORT=/private/tmp/viewer-cpu.json`. `VIEWER_CPU_PROFILE=1` sparar separata CPU-profiler; jämför tider utan profiler för A/B-beslut.

`VIEWER_CPU_INPUT=1` skickar verkliga CDP-musklick mot en fast knapp under laddning och första rendering. Knappen växlar synlig färg. Injektorn försöker var 50 ms med högst ett pågående klick; upptagna ticks räknas som skippedInputTicks. Detta innebär coordinated omission: längre blockeringar kan ge färre försök, så belastningen är inte en fast inputkö. Event Timing samlar interactionId, presentationstid och processing delay; webbläsaren utelämnar händelser kortare än 16 ms och avrundar duration till 8 ms. Rapporterad observerad p95 är därför censurerad, inte p95 över alla klick. Antal skickade/hanterade klick och råa event ingår. Detta testar den isolerade knappen under samma laddarbete, inte hela appens verkliga kontrollflöden eller certifierad INP.

`VIEWER_CPU_BASELINE_REF` materialiserar fem visarfiler från angiven full Git-SHA i en tillfällig mapp. Alternativt väljer `VIEWER_CPU_SOURCE_ROOT` en redan fryst mapp med modelLoading.ts, meshStream.ts, meshGeometry.ts, loadWork.ts och types.ts. `VIEWER_CPU_PARSER` anger en alternativ meshStream.ts för varianten `parser`. Kandidaten väljs i browsern; båda varianter använder identisk övrig kod.

Återkör baseline mot den implementerade parsern efter D-138:

```sh
VIEWER_CPU_BENCH=1 \
VIEWER_CPU_BASELINE_REF=2d62e62c63b93958da05d929da481587f4d86956 \
VIEWER_CPU_PARSER=bim-main/frontend/src/workspace/viewports/meshStream.ts \
VIEWER_CPU_VARIANTS=baseline,parser \
VIEWER_CPU_CYCLES=3 \
VIEWER_CPU_REPORT=/private/tmp/viewer-cpu-parser-ab.json \
node bim-data/experiments/viewer-cpu/benchmark.mjs
```

Rapporten sparar källhashar före/efter, fixture-SHA256, original-/artefaktidentiteter, maskin/Chrome/GPU, synkrona faser, cooperative yield-väntan, frame-/50ms-heartbeat-gap, Long Tasks, objekt-/vertex-/triangelantal, bounds, surface-pick, orbit, PNG och minne. RSS samplas varje sekund och efter GC; heap/backing redovisas separat. RSS omfattar alla renderers i provets Chrome men inte GPU-processen. Det kvarhållna Blob-underlaget gör minnet olikt appens vanliga strömhämtning.

`passed` betyder slutförd körning, förväntat objektantal, lyckad surface-pick, inga browserfel och oförändrade källor; inputprov kräver också fungerande Event Timing och att skickade klick hanterats. Det är ingen prestandatröskel eller fullständig geometrikontroll. Separat SHA-paritetsprov jämför alla objektdata. Long Tasks är diagnostik; äldre A/B-/screeningrapporter filtrerade på callbacktid, medan senare inputprov dränerar observern och avgränsar poster mot mätfönstret. Ursprunglig A/B-orbit roterade per bildruta; senare prov roterar 36°/s och återställer kameran före bild/pick.

`createMesh` inkluderar kantberäkning och SDK:ns interna lagerfinalisering. `geometryExcludingYield` är väggtid minus uppmätt cooperative väntan, inte exakt exklusiv CPU. `preFinalize` kan anropas inifrån `finalize`; summera inte blint alla faser. Frame/heartbeat är responsproxies, ingen input-to-paint-mätning.

Edges-off sätter både visningsflaggor och tomma edgeIndices. Enbart edges:false undviker inte xeokits kantberäkning. Diagnostiken ändrar utseendet och är ingen godkänd produktionsåtgärd.

CPU-snapshot 2026-10-26 utgår från Git-revision `2d62e62c63b93958da05d929da481587f4d86956`. Resultat och begränsningar sammanställs i projektets prestandadokumentation.

## Format och WebGL, D-149

`VIEWER_FORMAT_AUDIT=1` kör efter laddmätningen ett separat strömmat per-objektprov: JSON.parse mot metadata + typade vyer, Float64/Uint32-packning med exakt paritet och SHA-256-kandidater för exakt translationsåteranvändning. Inget nytt produktionsformat eller instansrendering. `format` i rapporten redovisar kostnad och gränser.

`gpuSubmission` räknar bytes/anrop till WebGL bufferData/SubData under laddning och första bildrutor; respektive fas mäter synkron CPU-tid. Asynkron GPU-exekvering, GPU-minne och ren geometriöverföring isoleras inte. Formatprovet körs efter laddfaserna men före minnes-/orbitkontrollen, så efterföljande minnesmått kan påverkas av auditens allokeringar.

[Körd rapport](../../reports/dalux-format-gpu.json), [tolkning och återkörning](../../../docs/dalux-improvements.md#format-och-gpu-anrop-d-149). Ett varv per modell är förundersökning, ingen hastighetsgaranti.
