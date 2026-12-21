# BIM Viewer

BIM Viewer puts IFC models, drawings, reports and issues in one workspace. Open a citation to see the model object, issue revision or PDF page behind an answer.

The example questions below are translated. Without AI, chat matches them in Swedish only.

## How the graph connects the building

Each building element is a **node**. Links describe how elements relate to one another. To find the doors in a wall, BIM Viewer follows the relationships recorded in the IFC model.

**Wall → Opening → Door**

Select a pipe in 3D and choose **Påverkan**.

| Question | Answer |
| --- | --- |
| *Connected objects* | Count and examples of components reachable through modeled connections and ports |
| *Notes along the pipe system* | Notes with verified links to the selected or connected objects |
| *What could a pipe failure affect?* | Connected components, flow direction where known, reported issues and related drawings |
| *Paths to B* | Simple paths, shortest first, within the depth, work and display limits |
| *Shared issues* | Issues on the same object |

## Material quantities

Walls, slabs and coverings keep their material layers in IFC order. A 10 m² wall with two layers of plasterboard needs **20 m² of board**. A 15 cm concrete core gives **1.5 m³**.

| Question | Answer |
| --- | --- |
| *How much plasterboard?* | m² of board |
| *How much concrete?* | m³ of concrete |
| *Boards 1200 × 2400, 10 % waste* | Number of boards |
| *Quantities for selected object* | Every layer of that element |

Waste is added only when you give a percentage. Missing data is never counted as zero. The answer is then marked as an estimate or incomplete.

## UI features

- **Combined 3D view.** Show several IFC models together. Hide, isolate, cut sections and filter by floor.
- **Selected object.** Read its property sets. Chat picks it up with shortcut questions.
- **Walk mode.** Walk through the building. A small plan shows where you are.
- **Issues.** Pin a comment to an object with camera view, sources and attachments.
- **Drawings.** Mark up PDFs, measure after calibration and compare revisions.
- **Chat with sources.** Open the cited page or model object from the answer.

| Issue pinned to an object | Selected object |
| --- | --- |
| [![Issue with pin, saved view and attachments](docs/images/issue-pin.png)](docs/images/issue-pin.png) | [![Column properties and chat shortcuts for connections, quantities, notes and paths](docs/images/selected-object.png)](docs/images/selected-object.png) |
| **Section plane** | **Walk mode** |
| [![Height section through the architecture model](docs/images/section-chat.png)](docs/images/section-chat.png) | [![Walking inside the model with position plan](docs/images/walk-mode.png)](docs/images/walk-mode.png) |
