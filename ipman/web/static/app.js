"use strict";
const $ = id => document.getElementById(id);
const configurations = {
  subnet: ["Subnet calculator", "Calculate network boundaries, masks and usable host ranges.", [
    ["value","IP address / CIDR","192.168.10.45/27"], ["mask","Optional dotted netmask (IPv4 only)","", "text","255.255.255.224"]
  ]],
  convert: ["IP converter", "Convert between IP, hexadecimal, unsigned decimal and binary.", [
    ["value","Address or numeric input","192.168.1.1"],
    ["family","Address family","auto","select",["auto","4","6"]],
    ["source","Input format","auto","select",["auto","ip","hex","decimal","binary"]]
  ]],
  hosts: ["List addresses", "List mathematically usable addresses; this does not detect whether an IP is assigned or online.", [
    ["value","Network / CIDR","192.168.1.0/24"],
    ["all_addresses","Address selection","false","select",["false","true"]],
    ["offset","Starting offset","0","integer"], ["limit","Page size","256","integer"]
  ]],
  contains: ["Membership", "Check whether an address or entire subnet falls inside a network.", [
    ["cidr","Network / CIDR","192.168.1.0/24"], ["value","IP address or subnet","192.168.1.25"]
  ]],
  overlap: ["Subnet overlap", "Compare two networks and identify their intersection.", [
    ["first","First network","192.168.1.0/24"], ["second","Second network","192.168.1.128/25"]
  ]],
  split: ["Split subnet", "Divide a network into smaller equal-sized subnets.", [
    ["cidr","Network / CIDR","192.168.1.0/24"], ["prefix","New prefix length","26","integer"],
    ["offset","Starting offset","0","integer"], ["limit","Page size","256","integer"]
  ]],
  range: ["Range to CIDR", "Summarize an inclusive range using the smallest exact set of CIDRs.", [
    ["first","First IP","192.168.1.32"], ["last","Last IP","192.168.1.63"]
  ]],
  aggregate: ["Aggregate networks", "Merge overlapping, adjacent and duplicate networks without adding addresses.", [
    ["values","Networks (one per line or comma-separated)","192.168.0.0/25\n192.168.0.128/25","textarea"]
  ]],
  classify: ["Address classification", "Check private, shared, loopback and other special-purpose address properties.", [
    ["value","IP address","100.64.1.1"]
  ]]
};
let active = "subnet", result = null, lastArgs = null, generation = 0;
function selectTool(name) {
  active = name; generation++; result = null; lastArgs = null;
  document.querySelectorAll("nav button").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.tool === name)));
  const [title, description, fields] = configurations[name];
  $("title").textContent = title; $("description").textContent = description;
  $("fields").replaceChildren(); $("results").hidden = true; $("error").hidden = true;
  for (const [key,label,value,type="text",options] of fields) {
    const wrap = document.createElement("div"); wrap.className = "field" + (type === "textarea" ? " wide" : "");
    const lab = document.createElement("label"); lab.htmlFor = "field-" + key; lab.textContent = label;
    const input = document.createElement(type === "select" ? "select" : type === "textarea" ? "textarea" : "input");
    input.id = lab.htmlFor; input.name = key; input.dataset.kind = type;
    if (type === "select") {
      options.forEach(choice => {
        const option = document.createElement("option"); option.value = choice;
        option.textContent = key === "all_addresses" ? (choice === "true" ? "All addresses" : "Usable hosts only") :
          key === "family" ? (choice === "auto" ? "Auto detect" : "IPv" + choice) : choice;
        input.append(option);
      });
    } else {
      input.spellcheck = false;
      input.autocomplete = "off";
      input.required = key !== "mask";
      if (type === "integer") { input.inputMode = "numeric"; input.pattern = "[0-9]+"; }
      if (key === "mask") input.placeholder = options;
    }
    input.value = value;
    wrap.append(lab,input); $("fields").append(wrap);
  }
}
function getArgs() {
  const args = {};
  for (const input of $("fields").querySelectorAll("input,textarea,select")) {
    const value = input.value.trim(), key = input.name;
    if (input.dataset.kind === "integer") {
      const n = Number(value);
      if (!Number.isSafeInteger(n) || n < 0) throw new Error("Enter a non-negative integer within JavaScript's safe integer range.");
      args[key] = n;
    } else if (key === "values") args[key] = value.split(/[\s,]+/).filter(Boolean);
    else if (key === "all_addresses") args[key] = value === "true";
    else args[key] = value;
  }
  if (active === "subnet" && args.mask) {
    if (args.value.includes("/")) throw new Error("Provide either CIDR or a separate netmask, not both.");
    args.value += "/" + args.mask;
  }
  delete args.mask;
  return args;
}
function render(data) {
  $("output").replaceChildren();
  for (const [key, val] of Object.entries(data)) {
    const row = document.createElement("div"); row.className = "row";
    const label = document.createElement("div"); label.className = "key";
    label.textContent = key.replaceAll("_"," ").replace(/^./, c => c.toUpperCase());
    const value = document.createElement("div"); value.className = "value" + (Array.isArray(val) ? " list" : "");
    value.textContent = val === null ? "N/A" : Array.isArray(val) ? val.join("\n") || "(empty)" : String(val);
    row.append(label,value); $("output").append(row);
  }
  $("next").hidden = !(Number.isSafeInteger(data.next_offset) && data.next_offset !== null);
  $("results").hidden = false; $("copy").textContent = "Copy result";
}
function error(message) { $("error").textContent = message; $("error").hidden = false; $("results").hidden = true; }
async function calculate(args) {
  const request = ++generation;
  $("error").hidden = true;
  try {
    const response = await fetch("/api/" + active, {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(args)});
    const data = await response.json();
    if (request !== generation) return;
    if (!response.ok) throw new Error(data.error || "Calculation failed");
    result = data; lastArgs = args; render(data);
  } catch (e) { if (request === generation) error(e.message); }
}
$("tools").addEventListener("click", e => { const name = e.target.dataset.tool; if (name) selectTool(name); });
$("form").addEventListener("submit", e => { e.preventDefault(); try { calculate(getArgs()); } catch(e) { error(e.message); } });
$("next").addEventListener("click", () => {
  if (result && result.next_offset !== null) {
    $("field-offset").value = result.next_offset;
    calculate({...lastArgs, offset: result.next_offset});
  }
});
$("copy").addEventListener("click", async () => {
  if (!result) return;
  try { await navigator.clipboard.writeText(JSON.stringify(result,null,2)); $("copy").textContent = "Copied"; }
  catch { $("copy").textContent = "Select text to copy"; }
});
selectTool("subnet"); calculate(getArgs());
