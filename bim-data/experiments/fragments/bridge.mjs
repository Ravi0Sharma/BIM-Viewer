// Bounded IfcOpenShell mesh -> public Fragments edit API proof; no IFC parser.
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { createHash } from "node:crypto";
import * as THREE from "three";
import { EditUtils, EditRequestType as T, GeomsFbUtils, RenderedFaces, Stroke, Model, IfcImporter } from "@thatopen/fragments";
import { ByteBuffer } from "flatbuffers";
import pako from "pako";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "../../..");
const base = resolve(root, ".runtime/fragments");
const artifact = resolve(base, "bridge.frag");
const verifyExisting = process.argv.includes("--verify-existing");
if (verifyExisting && !existsSync(artifact)) throw new Error("--verify-existing requires bridge.frag.");
if (!verifyExisting && existsSync(artifact) && !process.argv.includes("--overwrite")) throw new Error("bridge.frag exists; pass --overwrite explicitly.");
const meshes = JSON.parse(readFileSync(resolve(base, "bridge-meshes.json"))).items;
const expected = JSON.parse(readFileSync(resolve(base, "bridge-expected.json")));
const defaults = new IfcImporter().geometryProcessSettings;
const settings = { ...defaults, threshold: 0 };
const requests = [];
const identity = { position: [0, 0, 0], xDirection: [1, 0, 0], yDirection: [0, 1, 0] };
const started = performance.now();
if (!verifyExisting) {
for (const row of meshes) {
  const key = row.guid;
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.BufferAttribute(new Float32Array(row.positions), 3));
  geometry.setIndex(new THREE.BufferAttribute(new Uint32Array(row.indices), 1));
  geometry.computeVertexNormals();
  const representation = GeomsFbUtils.representationFromGeometry(geometry, undefined, settings);
  requests.push(
    { type: T.CREATE_ITEM, localId: row.expressId, tempId: key, data: { guid: row.guid, category: row.category, data: { Name: { value: row.name, type: "IFCLABEL" } } } },
    { type: T.CREATE_REPRESENTATION, tempId: `${key}-repr`, data: representation },
    { type: T.CREATE_MATERIAL, tempId: `${key}-mat`, data: { r: 190, g: 205, b: 220, a: 255, renderedFaces: RenderedFaces.TWO, stroke: Stroke.DEFAULT } },
    { type: T.CREATE_LOCAL_TRANSFORM, tempId: `${key}-lt`, data: identity },
    { type: T.CREATE_GLOBAL_TRANSFORM, tempId: `${key}-gt`, data: { ...identity, position: row.center, itemId: row.expressId } },
    { type: T.CREATE_SAMPLE, tempId: `${key}-sample`, data: { item: `${key}-gt`, material: `${key}-mat`, representation: `${key}-repr`, localTransform: `${key}-lt` } },
  );
}
EditUtils.solveIds(requests, Math.max(...meshes.map(row => row.expressId)) + 1);
const empty = Model.getRootAsModel(new ByteBuffer(EditUtils.newModel({ raw: true })));
const result = EditUtils.edit(empty, requests, { raw: false });
writeFileSync(artifact, result.model);
}
// Decode the written artifact and its shell points, not the original buffers or stored bboxes.
const bytes = readFileSync(artifact);
const model = Model.getRootAsModel(new ByteBuffer(pako.inflate(bytes)));
const modelMeshes = model.meshes();
const guidById = new Map();
for (let i = 0; i < model.guidsLength(); i++) guidById.set(model.guidsItems(i), model.guids(i));
const observed = [];
for (let i = 0; i < modelMeshes.samplesLength(); i++) {
  const sample = modelMeshes.samples(i);
  const localId = model.localIds(modelMeshes.meshesItems(sample.item()));
  const guid = guidById.get(localId);
  const source = expected.items.find(row => row.guid === guid);
  const inputMesh = meshes.find(row => row.guid === guid);
  const repr = modelMeshes.representations(sample.representation());
  const shell = EditUtils.getShellData(modelMeshes.shells(repr.id()));
  const global = GeomsFbUtils.matrixFromTransform(EditUtils.getTransformData(modelMeshes.globalTransforms(sample.item())));
  const local = GeomsFbUtils.matrixFromTransform(EditUtils.getTransformData(modelMeshes.localTransforms(sample.localTransform())));
  const box = new THREE.Box3();
  const point = new THREE.Vector3();
  for (const xyz of shell.points) box.expandByPoint(point.fromArray(xyz).applyMatrix4(local).applyMatrix4(global));
  const bounds = [...box.min.toArray(), ...box.max.toArray()];
  const delta = Math.max(...bounds.map((value, index) => Math.abs(value - source.bounds[index])));
  const faces = [...shell.profiles.values(), ...shell.bigProfiles.values()];
  const triangles = faces.reduce((sum, face) => sum + face.length - 2, 0);
  let maxWorldTriangleCornerDeltaMetres = 0;
  let maxWorldTriangleCornerDistanceMetres = 0;
  let triangleCornerComparisons = 0;
  let cornerMismatchCount = 0;
  const rawTriangleStructureMatches = faces.every(face => face.length === 3) && shell.holes.size === 0 && shell.bigHoles.size === 0 && faces.length * 3 === inputMesh.indices.length;
  if (rawTriangleStructureMatches) {
    for (let faceIndex = 0; faceIndex < faces.length; faceIndex++) {
      for (let corner = 0; corner < 3; corner++) {
        const index = inputMesh.indices[faceIndex * 3 + corner];
        const inputWorld = inputMesh.positions.slice(index * 3, index * 3 + 3).map((value, axis) => value + inputMesh.center[axis]);
        const decodedWorld = point.fromArray(shell.points[faces[faceIndex][corner]]).applyMatrix4(local).applyMatrix4(global).toArray();
        const deltas = decodedWorld.map((value, axis) => Math.abs(value - inputWorld[axis]));
        const maxDelta = Math.max(...deltas);
        const distance = Math.hypot(...deltas);
        maxWorldTriangleCornerDeltaMetres = Math.max(maxWorldTriangleCornerDeltaMetres, maxDelta);
        maxWorldTriangleCornerDistanceMetres = Math.max(maxWorldTriangleCornerDistanceMetres, distance);
        if (!Number.isFinite(distance) || distance > 0.00001) cornerMismatchCount++;
        triangleCornerComparisons++;
      }
    }
  }
  const triangleGeometryPassed = rawTriangleStructureMatches && triangleCornerComparisons === source.triangleCount * 3 && cornerMismatchCount === 0;
  observed.push({ guid, expressId: localId, bounds, maxBoundsDeltaMetres: delta, triangles, expectedTriangles: source.triangleCount,
    rawTriangleStructureMatches, triangleCornerComparisons, cornerMismatchCount,
    maxWorldTriangleCornerDeltaMetres, maxWorldTriangleCornerDistanceMetres, triangleGeometryPassed,
    passed: delta <= 0.00001 && triangles === source.triangleCount && triangleGeometryPassed });
}
const report = {
  createdAt: new Date().toISOString(), artifact: ".runtime/fragments/bridge.frag", expected: ".runtime/fragments/bridge-expected.json",
  method: "Public EditUtils.newModel/solveIds/edit plus GeomsFbUtils.representationFromGeometry threshold=0; Float32 local positions and Float64 center transforms. Readback computes world bounds and compares every ordered triangle corner from decoded shell points/indices to the original input mesh indices/positions. Vertex renumbering is allowed; triangle/corner order and winding must match.",
  scope: "Six actual IfcOpenShell meshes; proves bounded mesh transport. Five walls differ between geometry pipelines; this does not establish which Boolean interpretation describes physical truth. No full adapter or full-model test.",
  verificationOnly: verifyExisting,
  settings, outputBytes: bytes.length, outputSha256: createHash("sha256").update(bytes).digest("hex"),
  seconds: (performance.now() - started) / 1000, guidCount: model.guidsLength(),
  samples: modelMeshes.samplesLength(), representations: modelMeshes.representationsLength(),
  toleranceMetres: 0.00001, passed: observed.length === meshes.length && observed.every(row => row.passed), items: observed,
};
writeFileSync(resolve(base, "bridge-report.json"), JSON.stringify(report, null, 2));
console.log(JSON.stringify(report));
if (!report.passed) process.exitCode = 1;
