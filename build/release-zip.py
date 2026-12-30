from pathlib import Path
import os,sys,json
m=Path(__file__).resolve().parent
p=m/'public'
t=Path('tools/PeakLab')
import struct
def macho(b):
 if b[:4]==b'\xca\xfe\xba\xbe':
  count=struct.unpack_from('>I',b,4)[0]
  for i in range(count):
   cpu,_,off,size,_=struct.unpack_from('>5I',b,8+i*20)
   if cpu==0x100000c:return macho(b[off:off+size])
  raise ValueError("No Apple Silicon slice in universal file")
 if b[:4]!=b'\xcf\xfa\xed\xfe':return None
 cpu,sub,kind,n,_,_,_=struct.unpack_from('<7I',b,4)
 if cpu!=0x100000c:raise ValueError("Not an ARM64 slice")
 sig=False
 linked=[]
 paths=[]
 i=32
 for j in range(n):
  cmd,size=struct.unpack_from('<2I',b,i)
  if cmd==0x1d:sig=True
  if cmd in (0xc,0x80000018,0x8000001c,0x8000001f):
   start=struct.unpack_from('<I',b,i+8)[0]
   s=b[i+start:i+size].split(b'\0')[0].decode()
   (paths if cmd==0x8000001c else linked).append(s)
  i+=size
 return sig,linked,paths
import zipfile,plistlib,hashlib,stat
folder=Path(os.environ['MAC_SIGN'])
app=folder/'PeakLab.app/Contents'
modes=json.loads((m/'modes.json').read_text('utf8'))
name='PeakLab-2.7.2-AppleSilicon.zip'
target=m/'download'
target.mkdir(exist_ok=True)
out=target/name
code='PeakLab.app/Contents/_CodeSignature/CodeResources'
main='PeakLab.app/Contents/MacOS/PeakLab'
runner='PeakLab.app/Contents/Resources/python/bin/python3.12'
modes[code]=0o100644
info=plistlib.loads((app/'Info.plist').read_bytes())
a=plistlib.loads((folder/code).read_bytes())
assert info['CFBundleExecutable']=='PeakLab'
assert a['files2'] and not any('\\' in k for k in a['files2'])
assert all(k.startswith('Resources/') for k in a['files2'])
unexpected=set()
n=0
with zipfile.ZipFile(out,'x') as dest,zipfile.ZipFile(m/'PeakLab-2.7.2-macOS-arm64.zip') as before:
 for k,mode in sorted(modes.items()):
  assert (folder/k).resolve().is_relative_to(folder.resolve())
  raw=(folder/k).read_bytes()
  if k not in [code,main] and raw!=before.read(k):unexpected.add(k)
  if k.startswith('PeakLab.app/Contents/Resources/'):
   entry=a['files2'].get(k[len('PeakLab.app/Contents/'):])
   assert entry is not None,k
   assert entry.get('hash2')==hashlib.sha256(raw).digest(),(k,list(entry))
  if raw[:4] in (bytes.fromhex('cffaedfe'),bytes.fromhex('cafebabe')):
   assert macho(raw)[0],k
   n+=1
  zi=zipfile.ZipInfo(k,(2026,12,30,12,0,0))
  zi.create_system=3
  zi.external_attr=mode<<16
  dest.writestr(zi,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
assert not unexpected,list(unexpected)[:4]
with zipfile.ZipFile(out) as z:
 assert z.testzip() is None
 for fn in (main,runner):
  assert stat.S_IMODE(z.getinfo(fn).external_attr>>16)==0o755
  assert macho(z.read(fn))[0]
 assert len(z.infolist())==len(modes)
print('verified macOS',n,'native files,',len(a['files2']),'sealed resources,',out.stat().st_size,'bytes')
assert out.stat().st_size<100*1024**2
sha=hashlib.file_digest(out.open('rb'),'sha256').hexdigest()
(target/'SHA256SUMS.txt').write_text(sha+'  '+name+'\n','utf8',newline='\n')
print(sha)
