"""Run in a clean Windows virtual environment with PyInstaller and requirements installed."""
import subprocess, sys
from pathlib import Path
from desktop import logo, QApplication
app=QApplication([])
Path("build").mkdir(exist_ok=True)
logo().save("build/Tini.ico")
cmd=[sys.executable,"-m","PyInstaller","--noconfirm","--windowed","--name","Tini",
     "--icon","build/Tini.ico","--collect-all","imageio_ffmpeg","--collect-all","onnxruntime",
     "--collect-all","faster_whisper","--copy-metadata","faster-whisper","--copy-metadata","tokenizers",
     "--copy-metadata","onnx","--hidden-import","scipy.signal","--hidden-import","onnx.onnx_cpp2py_export",
     "--exclude-module","torch","--exclude-module","matplotlib","--exclude-module","IPython",
     "--exclude-module","tkinter"]
for file in ("prompts.json","models.json","Chatterbox-LICENSE.txt"):
    cmd+=["--add-data",file+";."]
subprocess.run(cmd+["desktop.py"],check=True)
