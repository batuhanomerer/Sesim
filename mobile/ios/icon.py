"""Build the app icon from the same six rounded strokes used by the desktop studio."""
import json
import struct
from pathlib import Path
import zlib

out = Path("../build/Tini.xcassets/AppIcon.appiconset")
out.mkdir(parents=True,exist_ok=True)
info={"info":{"author":"xcode","version":1}}
(out.parent/"Contents.json").write_text(json.dumps(info))
info["images"]=[{"filename":"Tini.png","idiom":"universal","platform":"ios","size":"1024x1024"}]
(out/"Contents.json").write_text(json.dumps(info))
def chunk(name,data):
    return struct.pack(">I",len(data))+name+data+struct.pack(">I",zlib.crc32(name+data))
rows=bytearray()
for y in range(1024):
    row=bytearray(b"\x14\x2f\x31"*1024)
    for i,h in enumerate((62,178,290,120,214,70)):
        center=202+i*124
        d=max(0,abs(512-y)-h)
        if d>37:continue
        r=round((37**2-d**2)**.5)
        row[3*(center-r):3*(center+r+1)]=(b"\xff\xac\x7f" if i==4 else b"\xab\xf4\xd5")*(2*r+1)
    rows.append(0)
    rows+=row
(out/"Tini.png").write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",1024,1024,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(bytes(rows),9))+chunk(b"IEND",b""))
