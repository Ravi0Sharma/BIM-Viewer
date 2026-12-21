# BIM Viewer

BIM Viewer puts IFC models, drawings, reports and issues in one workspace. Ask questions in chat and every answer links back to the model object or file revision it came from.

The example questions below are translated. Without AI, chat matches them in Swedish only.

## How the graph connects the building

Each building element is a **node**. Links describe how elements relate to one another. To find the doors in a wall, BIM Viewer follows the relationships recorded in the IFC model.

**Wall → Opening → Door**

Select an element in 3D and ask about it. Each answer shows the path it followed and says if the search was cut short.

| Question | Answer |
| --- | --- |
| *Connected objects* | Everything on the same system |
| *Notes along the pipe system* | Notes on every connected object |
| *Paths to B* | All paths to B, shortest first |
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

| Issue pinned to an object | Selected object and graph questions |
| --- | --- |
| [![Issue with pin, saved view and attachments](docs/images/issue-pin.png)](docs/images/issue-pin.png) | [![Column properties and chat shortcuts for connections, quantities, notes and paths](docs/images/selected-object.png)](docs/images/selected-object.png) |
| **Section and cited answer** | **Walk mode** |
| [![Section through the model and a chat answer with sources](docs/images/section-chat.png)](docs/images/section-chat.png) | [![Walking inside the model with position plan](docs/images/walk-mode.png)](docs/images/walk-mode.png) |
