"""Export actual post-run fixture inputs and previously selected output files."""
import argparse
import base64
from pathlib import Path
import zipfile

root=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument("run")
p.add_argument("model")
p.add_argument("case")
a=p.parse_args()
if not all(x.isascii() and all(c.isalnum() or c in "-_" for c in x) for x in (a.run,a.model,a.case)):
    raise ValueError("Unexpected benchmark identifier")
model=root/a.run/a.model
case=model/a.case/"case"
source_zip=model/(a.case+".zip")
final=model/(a.case+".export.b64")
if not source_zip.is_file():
    raise FileNotFoundError("Case receipt not yet exported")
dest=model/(a.case+".export.zip")
with zipfile.ZipFile(source_zip) as source, zipfile.ZipFile(dest,"w",zipfile.ZIP_DEFLATED) as output:
    for info in source.infolist():
        if not info.is_dir() and info.file_size <= 1048576:
            output.writestr(info.filename, source.read(info))
    for expected in sorted((root/"suite/cases"/a.case).glob("*")):
        if not expected.is_file(): continue
        actual=case/expected.name
        if actual.is_file() and not actual.is_symlink() and actual.stat().st_size<=1048576 and actual.resolve().is_relative_to(case.resolve()):
            output.write(actual,"case/"+actual.name)
raw=base64.b64encode(dest.read_bytes()).decode("ascii")
temp=final.with_suffix(".tmp")
temp.write_text("\n".join(raw[i:i+2000] for i in range(0,len(raw),2000))+"\n",encoding="ascii")
temp.replace(final)
print(f"EXPORT_READY {a.model} {a.case} {len(raw)}",flush=True)
