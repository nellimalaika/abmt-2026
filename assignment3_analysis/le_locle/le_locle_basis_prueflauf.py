from pathlib import Path
from datetime import datetime
import json
import re
import subprocess
import xml.etree.ElementTree as ET

basis = Path.home() / "Desktop/ETH/Agentbased/neuchatel-data/Neuchatel_10pct"
jar = Path.home() / "Desktop/ETH/Agentbased/abmt2026-projectcode/switzerland/target/switzerland-2.0.0.jar"
quelle = basis / "simulation_output/output_config.xml"
text = quelle.read_text(encoding="utf-8")
wurzel = ET.fromstring(text)
for e in wurzel.iter():
    e.tag = e.tag.rsplit("}", 1)[-1]
module = {m.get("name"): m for m in wurzel.findall("module")}

def wert(m, k):
    return next(p.get("value", "") for p in module[m].findall("param") if p.get("name") == k)

def setzen(m, k, v):
    p = next((p for p in module[m].findall("param") if p.get("name") == k), None)
    if p is None:
        p = ET.SubElement(module[m], "param", name=k)
    p.set("value", str(v))

if float(wert("eqasim", "sampleSize")) != 0.1:
    raise SystemExit("Angehalten: unerwartete Modellskalierung.")
if wert("eqasim:alphaCalibration", "activate").lower() != "false":
    raise SystemExit("Angehalten: globale Kalibrierung war aktiv; finale Parameterdatei zuerst klaeren.")

alter_output = Path(wert("controller", "outputDirectory"))
alter_ordner = str(alter_output.parent) + "/" if alter_output.is_absolute() and alter_output.parent != Path("/") else None
for p in wurzel.iter("param"):
    v = p.get("value", "")
    if alter_ordner:
        v = v.replace(alter_ordner, str(basis) + "/")
    k = p.get("name", "").lower()
    if k.endswith(("file", "files", "path", "directory")) and not any(x in k for x in ("output", "cache", "optimizer")):
        teile = v.split(";")
        for i, teil in enumerate(teile):
            kandidat = basis / teil
            if teil and teil not in ("null", "undefined") and not Path(teil).is_absolute() and kandidat.exists():
                teile[i] = str(kandidat.resolve())
        v = ";".join(teile)
    p.set("value", v)

eingaben = {"network": ("inputNetworkFile", "output_network.xml.gz"),
            "plans": ("inputPlansFile", "output_plans.xml.gz"),
            "vehicles": ("vehiclesFile", "output_vehicles.xml.gz")}
for m, (k, name) in eingaben.items():
    setzen(m, k, basis / "simulation_output" / name)
setzen("eqasim", "modeParametersPath", basis / "calibrated_dmc_parameters.yml")
setzen("eqasim", "costParametersPath", basis / "cost_parameters.yml")
for m in module.values():
    if "calibration" in m.get("name", "").lower():
        for p in m.iter("param"):
            if p.get("name", "").lower() in ("activate", "runcalibration"):
                p.set("value", "false")

lesemodule = {"network", "plans", "vehicles", "transit", "facilities", "households", "ptZones", "eqasim"}
for name in lesemodule & module.keys():
    for p in module[name].findall("param"):
        k, v = p.get("name", ""), p.get("value", "")
        if k.lower().endswith(("file", "path")) and v.lower() not in ("", "null", "undefined", "true", "false"):
            pfad = Path(v)
            if not pfad.is_absolute() or not pfad.is_file():
                raise SystemExit(f"Angehalten: Eingabepfad pruefen: {name}.{k} = {v}")
if not jar.is_file():
    raise SystemExit("Angehalten: die gebaute Schweiz-JAR fehlt.")
java = Path(subprocess.check_output(["/usr/libexec/java_home", "-v", "25"], text=True).strip()) / "bin/java"

arbeit = Path.home() / "Desktop/ETH/Agentbased/le_locle_shuttle" / ("B0_prueflauf_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
setzen("controller", "firstIteration", 0)
setzen("controller", "lastIteration", 0)
setzen("controller", "outputDirectory", arbeit / "output")
setzen("controller", "overwriteFiles", "failIfDirectoryExists")
arbeit.mkdir(parents=True, exist_ok=False)
konfig = arbeit / "config_B0_prueflauf.xml"
doctype = re.search(r"<!DOCTYPE[^>]*>", text)
dtd = doctype.group(0) if doctype else '<!DOCTYPE config SYSTEM "http://www.matsim.org/files/dtd/config_v2.dtd">'
ET.indent(wurzel, space="  ")
with konfig.open("x", encoding="utf-8") as f:
    f.write('<?xml version="1.0" encoding="utf-8"?>\n' + dtd + '\n' + ET.tostring(wurzel, encoding="unicode"))
with (arbeit / "vorbereitung.json").open("x", encoding="utf-8") as f:
    json.dump({"typ": "technischer Prueflauf, noch kein abgeschlossener Basisvergleich", "quelle": str(quelle),
               "jar": str(jar), "iteration": 0, "kalibrierung": False, "sampleSize": 0.1}, f, indent=2)
print("Konfiguration:", konfig, flush=True)
print("Ausgabeordner:", arbeit / "output", flush=True)
print("Start: genau eine Iteration, ohne Shuttle-Aenderungen.", flush=True)
subprocess.run([str(java), "-Xmx4g", "-cp", str(jar), "org.eqasim.switzerland.ch_cmdp.RunSimulation",
                "--config-path", str(konfig)], cwd=arbeit, check=True)
print("B0-PRUEFLAUF ERFOLGREICH:", arbeit, flush=True)
