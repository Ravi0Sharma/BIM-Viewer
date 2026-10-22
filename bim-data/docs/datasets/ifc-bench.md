# IFC-Bench: frågor och metadata

Utgivare: Sylvain Hellin et al. [Källa](https://huggingface.co/datasets/sylvainHellin/ifc-bench). Låst commit `9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa`; samtliga fyra modellprojekt kommer från samma version. Original: `raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/questions/`.

Originalfilen har **1026 rader**, samtliga med unikt stabilt ID. Aktiv fil har **329 frågor**: DigitalHub 102, Sixty5 115, Dental Clinic 43, Duplex 69. Övriga projekt finns endast i det lilla oförändrade frågeoriginalet; deras modeller hämtades inte. ID 21 är avsiktligt borttaget av utgivaren. README:s olika antal 1 026/1 027 beskriver olika versioner; vi använder observerat antal.

Varför: jämföra objektfrågor, summeringar, geometri och korrekt osäkerhet i chatt. `ground_truth` är referenssvar. [25 granskningar](../../processed/qa/reviewed_answers.csv): 13 verified, 3 inconsistent, 7 assumption_required, 2 not_checked. De tre avvikande längdsvaren finns separat i [korrigeringar](../../processed/qa/answer_corrections.csv); de ersätter inte originalet. Övriga 304 frågor är inte kontrollerat facit.

Eget test: lås A/B-konfiguration, fråga om 269 rum/254 dörrar i Dental Clinic och kontrollera rätt GlobalId/modellrevision som belägg. Prova sedan frågor som saknar säkra uppgifter och granska att antaganden framgår. Se [A/B-protokollet](../ab-test.md).

Utgivarens split efter filtrering: **159 train, 170 test**, 329 matchade ID, inga olösta filreferenser. Vår separata split: **260 utveckling, 69 holdout (hela Duplex)**. Ingen promptjustering/träning på Duplex. [Räkningar](../../processed/qa/summary.json), [aktiv CSV](../../processed/qa/selected_questions.csv), [egen split](../../processed/qa/our_project_split.csv).

Frågor, dokumentation och modellkort: CC BY 4.0 enligt sparad README/LICENSE. Modeller har egna projektlicenser. Källans publicerade SHA-256 för v2 matchar hämtad fil: `2e84f2f19e70dafce55f64f27e1527d66b286ead3315dac57a1ba3c1fdcb2315`.

Nio oberoende geometristickprov, de tre längsta raka segmenten per DigitalHub-disciplin, stödjer millimeter→meter-tolkningen av lagrad Länge. [Metod, GUID och avvikelser](../../reports/length-unit-evidence.json). Detta är inte en full geometrisk längdmängdning eller godkänd våningsfördelning.
