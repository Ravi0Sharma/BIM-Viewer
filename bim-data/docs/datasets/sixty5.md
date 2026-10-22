# sixty5

Flera plan, discipliner och storleks-/mobilprov. Hämtat 2026-10-22T13:19:14.473550+00:00 från IFC-Bench som distributionsspegel, commit `9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa`. Utgivare: Selahattin Doelger. [Originalkälla](https://github.com/buildingsmart-community/Community-Sample-Test-Files/tree/main/IFC%202.3.0.1%20(IFC%202x3)/SDK%20-%20S1).

## Innehåll och kontroller

| Fil | Byte | Disciplin | Kontroll |
| --- | ---: | --- | --- |
| [arc.ifc](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/sixty5/arc.ifc) | 342,657,851 | Architecture | parsed_inventory_sample_geometry |
| [electrical.ifc](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/sixty5/electrical.ifc) | 97,058,912 | Electrical | parsed_inventory_sample_geometry |
| [facade.ifc](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/sixty5/facade.ifc) | 6,067,026 | Facade | parsed_inventory_sample_geometry |
| [kitchen.ifc](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/sixty5/kitchen.ifc) | 49,670,229 | Kitchen | parsed_inventory_sample_geometry |
| [license.txt](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/sixty5/license.txt) | 335 | Metadata/förhandsbild | hash_signature_ok |
| [model_card.md](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/sixty5/model_card.md) | 1,441 | Metadata/förhandsbild | hash_signature_ok |
| [plumbing.ifc](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/sixty5/plumbing.ifc) | 222,099,255 | Plumbing | parsed_inventory_sample_geometry |
| [snapshot.png](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/sixty5/snapshot.png) | 530,243 | Metadata/förhandsbild | hash_signature_ok |
| [str.ifc](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/sixty5/str.ifc) | 7,422,441 | Structural | parsed_inventory_sample_geometry |
| [ventilation.ifc](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/sixty5/ventilation.ifc) | 114,891,068 | Ventilation | parsed_inventory_sample_geometry |

## Konkret användning

Importera arkitektur och en disciplin i taget med särskild storleks-/resurskonfiguration. Kontrollera 19 IfcBuildingStorey, 110 IfcSpace och 1 049 IfcDoor i arkitektur. IfcSpace är inte i sig bevis för en bostad. Mät faktisk importtid, toppminne och bildfrekvens på samma maskin i A/B; sådana prestandamått är ännu inte körda.

## Enheter, plan och samordning

| Fil | Schema | Längdenhet till meter | Plan | Geometristickprov | Fel i stickprov/placering |
| --- | --- | ---: | ---: | ---: | ---: |
| arc.ifc | IFC2X3 | 0.001 | 19 | 24 | 0 |
| electrical.ifc | IFC2X3 | 0.001 | 19 | 24 | 0 |
| facade.ifc | IFC2X3 | 0.001 | 18 | 24 | 0 |
| kitchen.ifc | IFC2X3 | 0.001 | 16 | 24 | 0 |
| plumbing.ifc | IFC2X3 | 0.001 | 19 | 24 | 0 |
| str.ifc | IFC2X3 | 0.001 | 19 | 23 | 1 |
| ventilation.ifc | IFC2X3 | 0.001 | 19 | 24 | 0 |

Fullständigt [inventarium](../../processed/ifc/sixty5/inventory.json) och objektrader (`*.objects.jsonl`) innehåller GlobalId, typ, ärvda/egna psets, placering i meter, system och plan. IFC2x3:s generiska flödesklasser kompletteras med `type_entity_class` och `predefined_type`; lita inte enbart på `IfcPipeSegment`. Högst 24 geometriobjekt per fil har triangulerats; triangelantal/bounds gäller stickprov. IfcProduct omfattar även rum, portar och öppningar, och är inte antal unika fysiska delar.

Visuell samordning, fullständig geometri, verklig mobilprestanda och appimport är inte godkända av denna inventering. Ingen matchad svensk ritning, besiktningsrapport, skadebild eller kronologisk revision har belagts för byggnaden.

## Rättigheter

Modell: **CC BY 4.0**, kontrollerat mot hämtad [license.txt](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/sixty5/license.txt) och [modellkort](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/sixty5/model_card.md). Frågor/kort från IFC-Bench: CC BY 4.0. Bevara attribution och licens vid användning. Modellkort och spegel är inte två olika byggnader. Se [attribution](../../ATTRIBUTION.md).
