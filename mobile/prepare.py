"""Prepare only public resources. Build the Android arm64 library with --ndk ROOT."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request
import zipfile

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
BUILD = BASE / "build"
ASSETS = BUILD / "Assets"

def public_file(name, url, digest):
    target = BUILD / name
    if not target.exists():
        with urllib.request.urlopen(url, timeout=90) as resp, target.open("wb") as fp:
            shutil.copyfileobj(resp, fp)
    if hashlib.sha256(target.read_bytes()).hexdigest() != digest.lower():
        target.unlink()
        raise ValueError(f"Bad download: {name}. Please retry.")
    return target

def resources():
    ASSETS.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((ROOT/"models.json").read_text("utf8"))
    tok = manifest["tts/tokenizer.json"]
    j = json.loads(public_file("tokenizer.json",tok["url"],tok["sha256"]).read_text("utf8"))["model"]
    lines = [f"{i}\t{t}" for t,i in j["vocab"].items() if t.isprintable() and i < 6564]
    lines += [f"m{n}\t{v}" for n,v in enumerate(j["merges"])]
    (ASSETS/"tokens.tsv").write_text("\n".join(lines)+"\n",encoding="utf8",newline="\n")
    m = {name[4:]: item for name,item in manifest.items() if name.startswith("tts/") and name!="tts/tokenizer.json"}
    (ASSETS/"weights.json").write_text(json.dumps(m),encoding="utf8")
    for name in ("prompts.json","Chatterbox-LICENSE.txt"):
        shutil.copyfile(ROOT/name, ASSETS/name)

def android(ndk):
    aar = public_file("ort.aar","https://repo.maven.apache.org/maven2/com/microsoft/onnxruntime/onnxruntime-android/1.23.2/onnxruntime-android-1.23.2.aar",
                      "82048d1f462218adae4ba76477089ab0ba76093d84f733540066db1a8ba6b827")
    dest = BUILD/"jniLibs/arm64-v8a"
    dest.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(aar) as z:
        for f in z.namelist():
            if f.startswith("headers/"):
                z.extract(f, BUILD)
        (dest/"libonnxruntime.so").write_bytes(z.read("jni/arm64-v8a/libonnxruntime.so"))
    clang = next((ndk/"toolchains/llvm/prebuilt").glob("*/bin/aarch64-linux-android26-clang++"+(".cmd" if sys.platform=="win32" else "")))
    subprocess.run([str(clang),"-O2","-std=c++17","-fPIC","-shared","-static-libstdc++","-I"+str(BUILD/"headers"),
                    "-I"+str(BASE/"core"),str(BASE/"core/speech.cpp"),str(BASE/"android/bridge.cpp"),
                    "-Wl,-z,max-page-size=16384","-Wl,--no-undefined","-L"+str(dest),"-lonnxruntime","-o",str(dest/"libtini.so")],check=True)

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--ndk",type=Path)
    args=ap.parse_args()
    resources()
    if args.ndk: android(args.ndk)
