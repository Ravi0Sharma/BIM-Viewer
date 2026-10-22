# digital_hub

A/V/VS, objektval och samläsning. Hämtat 2026-10-22T13:19:14.473526+00:00 från IFC-Bench som distributionsspegel, commit `9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa`. Utgivare: 2020 RWTH Aachen University - E3D Institute of Energy Efficiency and Sustainable Building. [Originalkälla](https://github.com/RWTH-E3D/DigitalHub/tree/master).

## Innehåll och kontroller

| Fil | Byte | Disciplin | Kontroll |
| --- | ---: | --- | --- |
| [arc.ifc](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/digital_hub/arc.ifc) | 9,022,255 | Architecture | parsed_inventory_sample_geometry |
| [heating.ifc](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/digital_hub/heating.ifc) | 20,890,415 | MEP-Heating | parsed_inventory_sample_geometry |
| [license.txt](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/digital_hub/license.txt) | 1,141 | Metadata/förhandsbild | hash_signature_ok |
| [model_card.md](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/digital_hub/model_card.md) | 1,005 | Metadata/förhandsbild | hash_signature_ok |
| [plumbing.ifc](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/digital_hub/plumbing.ifc) | 25,178,864 | MEP-Plumbing | parsed_inventory_sample_geometry |
| [snapshot.png](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/digital_hub/snapshot.png) | 160,033 | Metadata/förhandsbild | hash_signature_ok |
| [ventilation.ifc](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/digital_hub/ventilation.ifc) | 12,737,833 | MEP-Ventilation | parsed_inventory_sample_geometry |

## Konkret användning

Samläs arc/heating/plumbing/ventilation i en separat testbyggnad. Växla disciplin och plan, välj ett känt GlobalId och spara/återställ kamera. Kontrollera chattens antal värmekomponenter mot granskat fråga-ID 200 och system mot 211/221/235. Värmerörens lagrade längdsumma är cirka 1 207,377 m, inte referensens 1 207 377,10 m.

## Enheter, plan och samordning

| Fil | Schema | Längdenhet till meter | Plan | Geometristickprov | Fel i stickprov/placering |
| --- | --- | ---: | ---: | ---: | ---: |
| arc.ifc | IFC4 | 1.0 | 3 | 24 | 0 |
| heating.ifc | IFC4 | 0.001 | 3 | 24 | 0 |
| plumbing.ifc | IFC4 | 0.001 | 3 | 24 | 0 |
| ventilation.ifc | IFC4 | 0.001 | 3 | 24 | 0 |

Fullständigt [inventarium](../../processed/ifc/digital_hub/inventory.json) och objektrader (`*.objects.jsonl`) innehåller GlobalId, typ, ärvda/egna psets, placering i meter, system och plan. IFC2x3:s generiska flödesklasser kompletteras med `type_entity_class` och `predefined_type`; lita inte enbart på `IfcPipeSegment`. Högst 24 geometriobjekt per fil har triangulerats; triangelantal/bounds gäller stickprov. IfcProduct omfattar även rum, portar och öppningar, och är inte antal unika fysiska delar.

Visuell samordning, fullständig geometri, verklig mobilprestanda och appimport är inte godkända av denna inventering. Ingen matchad svensk ritning, besiktningsrapport, skadebild eller kronologisk revision har belagts för byggnaden.

## Rättigheter

Modell: **MIT**, kontrollerat mot hämtad [license.txt](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/digital_hub/license.txt) och [modellkort](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/digital_hub/model_card.md). Frågor/kort från IFC-Bench: CC BY 4.0. Bevara attribution och licens vid användning. Modellkort och spegel är inte två olika byggnader. Se [attribution](../../ATTRIBUTION.md).
