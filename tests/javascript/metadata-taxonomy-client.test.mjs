import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";
import vm from "node:vm";

// Exercise the actual editor functions without introducing a DOM dependency.
const source = fs.readFileSync(new URL("../../app/static/assets/js/metadata-editor.js", import.meta.url), "utf8");
function extract(name, next) {
  return source.slice(source.indexOf(`  function ${name}(`), source.indexOf(`  function ${next}(`));
}
function draft({explicit = false, names = [], shared = true, authored = {}, ranges = []} = {}) {
  const context = vm.createContext({
    authored, isShared: shared, explicitVariation: false, driverNames: names, structuredClone,
    window:{},customisationDesigner:null,packagingDesigner:null,finishedDesigner:null,productionDesigner:null,marketEditor:null,channelValues:()=>({}),
    knownFields: new Set(["attributes", "variation_attributes", "categories", "storefront_collections"]),
    guided: {
      querySelectorAll: () => [],
      querySelector: () => ({checked: explicit}),
    },
    overrideEnabled: () => shared,
    attributeValues: () => ({}), modifierValues: () => ({}),
    listValues: (field) => field === "variation_attributes" ? names : field === "storefront_collections" ? ranges : [],
  });
  vm.runInContext(extract("guidedValues", "guidedDocument") + extract("guidedDocument", "documentPatch"), context);
  context.listValues = (field) => authored[field] || [];
  context.initialValues = vm.runInContext("guidedValues()", context);
  context.explicitVariation = explicit;
  context.listValues = (field) => field === "storefront_collections" ? ranges : [];
  return JSON.parse(JSON.stringify(vm.runInContext("guidedDocument()", context)));
}
test("missing field stays legacy; explicit empty is not pruned", () => {
  assert.deepEqual(draft(), {});
  assert.deepEqual(draft({explicit: true}), {attributes: {}, variation_attributes: []});
});
test("Storefront Collections preserve readable assignments and explicit removal without opting into drivers", () => {
  assert.deepEqual(draft({ranges: ["Paper Garden", "Legacy range"]}), {storefront_collections: ["Paper Garden", "Legacy range"]});
  assert.deepEqual(draft({authored: {storefront_collections: ["Paper Garden"]}, ranges: []}), {storefront_collections: []});
  assert.deepEqual(draft({shared: false}), {});
});
test("range registry assignment appends without replacing legacy or changing variation designation", () => {
  let click, values;
  const context = vm.createContext({
    registry: {storefront_collections: [{key: "range-garden", value: "Paper Garden"}]},
    guided: {querySelector: (selector) => selector === "[data-assign-range]" ? {addEventListener: (_, callback) => {click = callback;}} : {value: "range-garden"}},
    isShared: true, overrideEnabled: () => true, listValues: () => ["Legacy range"],
    renderList: (field, rows) => {values = {field, rows: Array.from(rows)};},
    setDirty: () => {}, renderOrganisation: () => {}, explicitVariation: false,
  });
  const start = source.indexOf('  guided.querySelector("[data-assign-range]").addEventListener');
  const end = source.indexOf('  guided.querySelector("[data-registry-attribute]")', start);
  vm.runInContext(source.slice(start, end), context);
  click();
  assert.deepEqual(values, {field: "storefront_collections", rows: ["Legacy range", "Paper Garden"]});
  assert.equal(context.explicitVariation, false);
});
test("explicit drivers preserve order, sparse override does not copy inherited attributes", () => {
  assert.deepEqual(draft({explicit: true, names: ["Size", "Finish"], shared: false}), {variation_attributes: ["Size", "Finish"]});
  assert.deepEqual(draft({shared: false, authored: {future_field: "keep"}}), {future_field: "keep"});
});
test("terms containing commas remain exact during an unrelated guided save", () => {
  const terms = ["Warm, natural", "Gloss"];
  const inputs = [{value: "Finish"}, {value: terms.join(", "), dataset: {originalText: terms.join(", "), terms: JSON.stringify(terms)}}];
  const context = vm.createContext({guided: {querySelectorAll: () => [{querySelectorAll: () => inputs}]}});
  vm.runInContext(extract("attributeValues", "renderModifiers"), context);
  assert.deepEqual(JSON.parse(JSON.stringify(vm.runInContext("attributeValues()", context))), {Finish: terms});
});
test("returning from Advanced JSON updates sparse override toggles from the actual draft", () => {
  const toggles = [{dataset: {overrideToggle: "attributes"}, checked: false}, {dataset: {overrideToggle: "categories"}, checked: true}];
  const context = vm.createContext({
    authored: {}, isShared:true,boot:{},window:{},customisationDesigner:null,packagingDesigner:null,finishedDesigner:null,productionDesigner:null,marketEditor:null, structuredClone, explicitVariation: false, resolvedVariation: false, driverNames: [], guidedValues: () => ({}),
    guided: {querySelector:()=>null,querySelectorAll: (selector) => selector === "[data-override-toggle]" ? toggles : []},
    renderProductType:()=>{},renderOrganisation:()=>{},valueFor: () => [],renderChannels:()=>{}, renderList: () => {}, renderAttributes: () => {}, renderModifiers: () => {}, setControlState: () => {}, updateCharacterCounts: () => {},
  });
  vm.runInContext(extract("euIdentifierState", "setControlState") + extract("populate", "prune"), context);
  vm.runInContext('populate({attributes: {Unknown: ["Original"]}, variation_attributes: []})', context);
  assert.equal(toggles[0].checked, false); // shared owner has no product variation override
  assert.equal(toggles[1].checked, false);
  assert.equal(context.explicitVariation, true);
});

test("unrelated form edit preserves numeric types, modifiers, images and hidden metadata", () => {
  const authored = {price: 6.5, dimensions: {length: 100}, variation_modifiers: {"Size=Large": {price: 9.5}},
    image_attributes: ["Size"], future: {empty: [], value: null}, shipping_class: "old", description: "Before"};
  const view = {price: "6.5", dimensions: {length: "100"}, description: "Before"};
  const context = vm.createContext({authored, initialValues: view, structuredClone,
    guidedValues: () => ({...view, description: "After"})});
  vm.runInContext(extract("guidedDocument", "documentPatch") + extract("documentPatch", "clearErrors"), context);
  const result = JSON.parse(JSON.stringify(vm.runInContext("guidedDocument()", context)));
  assert.deepEqual(result, {...authored, description: "After"});
  context.after = result; context.before = authored;
  assert.deepEqual(JSON.parse(JSON.stringify(vm.runInContext("documentPatch(before, after)", context))),
    {data: {description: "After"}, remove_paths: []});
});

test("explicit empty and nested removals remain intentional patch operations", () => {
  const context = vm.createContext({before: {tags: ["old"], customisation: {fields: {name: {type: "text", label: "Old"}}}},
    after: {tags: [], customisation: {fields: {}}}});
  vm.runInContext(extract("documentPatch", "clearErrors"), context);
  assert.deepEqual(JSON.parse(JSON.stringify(vm.runInContext("documentPatch(before, after)", context))),
    {data: {tags: []}, remove_paths: [["customisation","fields","name"]]});
});

test("unknown literal prototype key survives a reviewed JSON patch", () => {
  const context = vm.createContext({before: {}, after: JSON.parse('{"__proto__":{"retained":true}}')});
  vm.runInContext(extract("documentPatch", "clearErrors"), context);
  assert.equal(JSON.stringify(vm.runInContext("documentPatch(before, after).data", context)), '{"__proto__":{"retained":true}}');
});

function variationContext({explicit = false, resolved = false, drivers = [], simple = false} = {}) {
  const context = vm.createContext({explicitVariation: explicit, resolvedVariation: resolved, driverNames: drivers,
    simpleProduct: () => simple, attributeValues: () => ({Size: ["Small"], Occasion: ["Birthday"]})});
  context.attributeDriverNames=()=>context.simpleProduct()?[]:Object.keys(context.attributeValues());
  vm.runInContext(extract("changeVariation", "renderVariationState"), context);
  return context;
}
test("unchecking a legacy row explicitly adopts remaining drivers, not all attributes again", () => {
  const ctx = variationContext();
  vm.runInContext('changeVariation("Occasion", false)', ctx);
  assert.equal(ctx.explicitVariation, true);
  assert.deepEqual(Array.from(ctx.driverNames), ["Size"]);
  vm.runInContext('changeVariation("Size", false)', ctx);
  assert.deepEqual(Array.from(ctx.driverNames), []);
  assert.deepEqual(draft({explicit: ctx.explicitVariation, names: Array.from(ctx.driverNames)}), {attributes: {}, variation_attributes: []});
});
test("checking adds one driver without duplicates and inherited designation remains sparse until changed", () => {
  const ctx = variationContext({resolved: true, drivers: ["Size"]});
  assert.equal(ctx.explicitVariation, false);
  vm.runInContext('changeVariation("Occasion", true); changeVariation("Occasion", true)', ctx);
  assert.deepEqual(Array.from(ctx.driverNames), ["Size", "Occasion"]);
  assert.equal(ctx.explicitVariation, true);
});
test("Simple informational opt-in retains an empty driver array", () => {
  const ctx = variationContext({simple: true});
  vm.runInContext('changeVariation("Occasion", false)', ctx);
  assert.deepEqual(Array.from(ctx.driverNames), []);
});
test("registry recognition is scoped, preserves legacy and never matches an ambiguous definition", () => {
  const context = vm.createContext({});
  vm.runInContext(extract("registryMatch", "recognition"), context);
  context.rows = [{value: "Finish", aliases: ["Surface"]}];
  assert.equal(vm.runInContext('registryMatch("Surface", rows).value', context), "Finish");
  assert.equal(vm.runInContext('registryMatch("Legacy", rows)', context), null);
  context.rows.push({value: "Other", aliases: ["Surface"]});
  assert.equal(vm.runInContext('registryMatch("Surface", rows)', context), null);
});
