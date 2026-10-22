# duplex

Snabb import, navigation och generaliseringstest. Hämtat 2026-10-22T13:19:14.473567+00:00 från IFC-Bench som distributionsspegel, commit `9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa`. Utgivare: BSI (2020) Duplex Apartment Test Files, buildingSMART International. [Originalkälla](https://github.com/buildingsmart-community/Community-Sample-Test-Files/tree/main/IFC%202.3.0.1%20(IFC%202x3)/Duplex%20Apartment).

## Innehåll och kontroller

| Fil | Byte | Disciplin | Kontroll |
| --- | ---: | --- | --- |
| [arc.ifc](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/duplex/arc.ifc) | 1,656,153 | Architecture | parsed_inventory_sample_geometry |
| [license.txt](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/duplex/license.txt) | 401 | Metadata/förhandsbild | hash_signature_ok |
| [mep.ifc](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/duplex/mep.ifc) | 11,129,368 | MEP | parsed_inventory_sample_geometry |
| [model_card.md](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/duplex/model_card.md) | 794 | Metadata/förhandsbild | hash_signature_ok |
| [snapshot.png](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/duplex/snapshot.png) | 137,761 | Metadata/förhandsbild | hash_signature_ok |

## Konkret användning

Använd som projektbaserat generaliseringstest efter fryst prompt/implementation. Kontrollera samtliga 21 rumsnamn och 3,10 m mellan Level 1 och Level 2. Datarevision här är tillåten; använd inte holdoutfrågor/facit för promptjustering eller träning.

## Enheter, plan och samordning

| Fil | Schema | Längdenhet till meter | Plan | Geometristickprov | Fel i stickprov/placering |
| --- | --- | ---: | ---: | ---: | ---: |
| arc.ifc | IFC2X3 | 1.0 | 4 | 24 | 0 |
| mep.ifc | IFC2X3 | 1.0 | 3 | 24 | 0 |

Fullständigt [inventarium](../../processed/ifc/duplex/inventory.json) och objektrader (`*.objects.jsonl`) innehåller GlobalId, typ, ärvda/egna psets, placering i meter, system och plan. IFC2x3:s generiska flödesklasser kompletteras med `type_entity_class` och `predefined_type`; lita inte enbart på `IfcPipeSegment`. Högst 24 geometriobjekt per fil har triangulerats; triangelantal/bounds gäller stickprov. IfcProduct omfattar även rum, portar och öppningar, och är inte antal unika fysiska delar.

Visuell samordning, fullständig geometri, verklig mobilprestanda och appimport är inte godkända av denna inventering. Ingen matchad svensk ritning, besiktningsrapport, skadebild eller kronologisk revision har belagts för byggnaden.

## Rättigheter

Modell: **CC BY 4.0**, kontrollerat mot hämtad [license.txt](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/duplex/license.txt) och [modellkort](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/duplex/model_card.md). Frågor/kort från IFC-Bench: CC BY 4.0. Bevara attribution och licens vid användning. Modellkort och spegel är inte två olika byggnader. Se [attribution](../../ATTRIBUTION.md).
