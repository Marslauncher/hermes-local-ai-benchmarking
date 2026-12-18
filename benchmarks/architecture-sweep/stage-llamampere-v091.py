import argparse,hashlib,json,pathlib,subprocess,zipfile
URL='https://github.com/JakeATX/llamAmpere/releases/download/v0.9.1/llamampere-v0.9.1-windows-x86_64-cuda12-server.zip'
SHA='6567f8be78880eb9b468f49da5ab0def7883a6ad7263563b3c033ff062d64177'
SIZE=1279411553
REV='eb035d1442fcf5068c5104d55a38a25d3cd510cf'
def checksum(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
p=argparse.ArgumentParser();p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args();root=a.out
root.mkdir(parents=True,exist_ok=True);archive=root/'llamampere-v0.9.1-windows-x86_64-cuda12-server.zip';part=archive.with_suffix('.zip.part')
if not archive.exists():
 subprocess.run(['curl.exe','-L','--fail','--silent','--show-error','--retry','2','-C','-','-o',str(part),URL],check=True)
 if part.stat().st_size!=SIZE or checksum(part)!=SHA:raise RuntimeError('Pinned release identity differs')
 part.replace(archive)
elif archive.stat().st_size!=SIZE or checksum(archive)!=SHA:raise RuntimeError('Pinned release identity differs')
dest=root/'runtime';dest.mkdir(exist_ok=True)
with zipfile.ZipFile(archive) as z:
 for member in z.infolist():
  path=pathlib.PurePosixPath(member.filename.replace('\\','/'))
  if path.is_absolute() or '..' in path.parts or ':' in path.parts[0]:raise RuntimeError('Unsafe archive entry')
 z.extractall(dest)
servers=list(dest.rglob('llama-server.exe'))
if len(servers)!=1:
 servers=list(dest.rglob('*server*.exe'))
if len(servers)!=1:raise RuntimeError('Unique isolated server executable not found')
exe=servers[0];version=subprocess.run([str(exe.resolve()),'--version'],cwd=exe.parent,text=True,capture_output=True,timeout=30,check=True)
help_result=subprocess.run([str(exe.resolve()),'--help'],cwd=exe.parent,text=True,capture_output=True,timeout=30,check=True);(root/'help.private.txt').write_text(help_result.stdout+help_result.stderr,encoding='utf-8')
record={'release':'v0.9.1','revision':REV,'asset_url':URL,'asset_bytes':SIZE,'asset_sha256':SHA,'exe_sha256':checksum(exe),'relative_executable':str(exe.relative_to(root)),'version':(version.stdout+version.stderr).strip()};(root/'runtime-pins.json').write_text(json.dumps(record,indent=2),encoding='utf-8');print('Pinned Windows CUDA 12 runtime staged',flush=True);print(json.dumps(record),flush=True)
