import { createReadStream, openSync, readSync, closeSync, statSync, writeFileSync, mkdirSync, existsSync } from "node:fs";
import { createHash } from "node:crypto";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { performance } from "node:perf_hooks";
import { IfcImporter, Model } from "@thatopen/fragments";
import { ByteBuffer } from "flatbuffers";
import pako from "pako";

const args = process.argv.slice(2);
const [inputArg, outputArg] = args.filter(arg => arg !== "--overwrite");
if (!inputArg || !outputArg) throw new Error("Usage: node convert.mjs input.ifc output.frag [--overwrite]");
const input = resolve(inputArg);
const output = resolve(outputArg);
if (!args.includes("--overwrite") && [output, `${output}.conversion.json`, `${output}.identity.json`].some(existsSync)) {
  throw new Error("Output already exists; use --overwrite to replace experiment artifacts explicitly.");
}
mkdirSync(dirname(output), { recursive: true });
const sha = createHash("sha256");
for await (const chunk of createReadStream(input)) sha.update(chunk);
const inputSha256 = sha.digest("hex");
const importer = new IfcImporter();
importer.wasm = { path: fileURLToPath(new URL("./node_modules/web-ifc/", import.meta.url)), absolute: true };
importer.parseOnce = true;
importer.distanceThreshold = null;
const fd = openSync(input, "r");
const started = performance.now();
let lastProgress = 0;
let readCalls = 0;
const report = {
  input, output, inputBytes: statSync(input).size, inputSha256,
  versions: { fragments: "3.6.0", three: "0.186.1", webIfc: "0.0.78", node: process.version },
  settings: { parseOnce: true, readFromCallback: true, raw: false, distanceThreshold: null, coordinateToOrigin: true, attributes: "library default", relations: "library default" },
  startedAt: new Date().toISOString(),
};
try {
  const bytes = await importer.process({
    id: inputSha256,
    readFromCallback: true,
    readCallback(offset, size) {
      readCalls++;
      const data = new Uint8Array(size);
      const count = readSync(fd, data, 0, size, offset);
      return data.subarray(0, count);
    },
    raw: false,
    progressCallback(progress, data) {
      const elapsed = performance.now() - started;
      if (elapsed - lastProgress > 5000 || data.state === "finish") {
        console.log(JSON.stringify({ seconds: elapsed / 1000, progress, ...data, rssBytes: process.memoryUsage().rss }));
        lastProgress = elapsed;
      }
    },
  });
  report.conversionSeconds = (performance.now() - started) / 1000;
  report.conversionPeakRssBytes = process.resourceUsage().maxRSS * 1024;
  report.outputBytes = bytes.byteLength;
  report.outputSha256 = createHash("sha256").update(bytes).digest("hex");
  writeFileSync(output, bytes);
  const raw = pako.inflate(bytes);
  const model = Model.getRootAsModel(new ByteBuffer(raw));
  const meshes = model.meshes();
  const coordinates = Object.fromEntries(["position", "xDirection", "yDirection"].map(key => {
    const vector = meshes.coordinates()[key]();
    return [key, [vector.x(), vector.y(), vector.z()]];
  }));
  const guidItems = [];
  for (let i = 0; i < model.guidsLength(); i++) guidItems.push({ guid: model.guids(i), localId: model.guidsItems(i) });
  const categories = [];
  for (let i = 0; i < model.categoriesLength(); i++) categories.push(model.categories(i));
  // Mesh item references are indices into Model.localIds, not IFC express IDs.
  const geometryLocalIds = [...new Set(meshes.meshesItemsArray())].map(index => model.localIds(index));
  const localIds = [...model.localIdsArray()];
  const identity = { guidItems, geometryLocalIds, categories, localIds };
  const categoryCounts = {};
  const geometryCategoryCounts = {};
  const geometryIdSet = new Set(geometryLocalIds);
  for (let i = 0; i < categories.length; i++) {
    categoryCounts[categories[i]] = (categoryCounts[categories[i]] ?? 0) + 1;
    if (geometryIdSet.has(localIds[i])) geometryCategoryCounts[categories[i]] = (geometryCategoryCounts[categories[i]] ?? 0) + 1;
  }
  writeFileSync(`${output}.identity.json`, JSON.stringify(identity));
  report.fragment = {
    uncompressedBytes: raw.byteLength, modelId: model.guid(),
    guidCount: model.guidsLength(), localIdCount: model.localIdsLength(),
    geometryItemCount: geometryLocalIds.length,
    meshItemsLength: meshes.meshesItemsLength(), samples: meshes.samplesLength(),
    representations: meshes.representationsLength(), shells: meshes.shellsLength(),
    circleExtrusions: meshes.circleExtrusionsLength(), materials: meshes.materialsLength(),
    localTransforms: meshes.localTransformsLength(), globalTransforms: meshes.globalTransformsLength(),
    categoryCounts, geometryCategoryCounts, coordinates, metadata: JSON.parse(model.metadata()),
  };
  report.status = "converted";
} catch (error) {
  report.status = "error";
  report.elapsedSeconds = (performance.now() - started) / 1000;
  report.error = { name: error.name, message: error.message, stack: error.stack };
  process.exitCode = 1;
} finally {
  closeSync(fd);
  report.readCalls = readCalls;
  report.processPeakRssBytes = process.resourceUsage().maxRSS * 1024;
  writeFileSync(`${output}.conversion.json`, JSON.stringify(report, null, 2));
  console.log(JSON.stringify(report));
}
