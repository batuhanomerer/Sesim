"""Fetch pinned public weights, verify every file and expose the LM's hidden state."""
import hashlib
import json
import time
from pathlib import Path
import requests
import onnx
from onnx import helper, TensorProto
from locations import ROOT, MODEL, CACHE

def valid(path, item):
    if not path.is_file() or path.stat().st_size != item["bytes"]:
        return False
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest() == item["sha256"]

def fetch(path, item):
    if valid(path, item):
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    for n in range(3):
        try:
            with requests.get(item["url"] + ("?download=true" if n == 1 else ""), stream=True, timeout=(20,120)) as r:
                r.raise_for_status()
                with tmp.open("wb") as out:
                    for chunk in r.iter_content(1024*1024):
                        out.write(chunk)
            if not valid(tmp,item):
                raise ValueError("Download failed verification: "+path.name)
            tmp.replace(path)
            return
        except (requests.RequestException, ValueError):
            tmp.unlink(missing_ok=True)
            if n == 2:
                raise
            time.sleep(1+n)

def prepare():
    manifest = json.loads((ROOT/"models.json").read_text(encoding="utf8"))
    for i,(name,item) in enumerate(manifest.items(),1):
        print(f"[{i}/{len(manifest)}] {name}",flush=True)
        fetch(CACHE/name,item)
    graph = onnx.load(MODEL/"language_model_q4.onnx", load_external_data=False)
    hidden = graph.graph.node[-1].input[0]
    graph.graph.output.append(helper.make_tensor_value_info(
        hidden,TensorProto.FLOAT,["batch_size","seq_length",1024]))
    tmp = MODEL/"language_features.onnx.tmp"
    tmp.write_bytes(graph.SerializeToString())
    tmp.replace(MODEL/"language_features.onnx")
    print("Ready. Run studio.py to start Sesim.")

if __name__ == "__main__":
    prepare()
