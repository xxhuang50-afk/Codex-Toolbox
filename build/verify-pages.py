"""Check bundled Mach-O page digests and entry-point resource slots. Not Gatekeeper or Apple codesign."""
import struct,hashlib,zipfile,sys,plistlib
from pathlib import Path
dest=Path(sys.argv[1])
root='PeakLab.app/Contents/'
def arm(b):
 if b[:4]==bytes.fromhex('cafebabe'):
  for j in range(struct.unpack_from('>I',b,4)[0]):
   cpu,_,off,size,_=struct.unpack_from('>5I',b,8+j*20)
   if cpu==0x100000c:return b[off:off+size]
  raise RuntimeError('missing arm64')
 return b
def verify(data,is_main):
 b=arm(data)
 assert struct.unpack_from('<I',b,4)[0]==0x100000c
 i=32
 for j in range(struct.unpack_from('<I',b,16)[0]):
  cmd,sz=struct.unpack_from('<II',b,i)
  if cmd==0x1d:
   start,size=struct.unpack_from('<II',b,i+8)
   break
  i+=sz
 else: raise RuntimeError('missing signature')
 magic,full,n=struct.unpack_from('>3I',b,start)
 assert magic==0xfade0cc0 and full<=size
 items={}
 for l in range(n):
  slot,off=struct.unpack_from('>II',b,start+12+l*8)
  key,length=struct.unpack_from('>2I',b,start+off)
  items[slot]=b[start+off:start+off+length]
 cd=items[0]
 assert cd[:4]==bytes.fromhex('fade0c02')
 ver,flags,h,id_pos,n_sp,count,end,length,method,_,power=struct.unpack_from('>7I4B',cd,8)
 digest={1:hashlib.sha1,2:hashlib.sha256,3:hashlib.sha256,4:hashlib.sha384}[method]
 block=1<<power
 assert count==(end+block-1)//block and end==start,(end,start,count)
 for j in range(count):
  assert digest(b[j*block:min(end,(j+1)*block)]).digest()[:length]==cd[h+j*length:h+(j+1)*length],j
 if is_main:
  assert flags&2 and n_sp>=3
  for j,raw in ((1,z.read(root+'Info.plist')),(2,items[2]),(3,z.read(root+'_CodeSignature/CodeResources'))):
   assert digest(raw).digest()[:length]==cd[h-j*length:h-j*length+length],j
  print('bundle entry',cd[id_pos:].split(b'\0')[0].decode(),'ad-hoc, entry slots 1-3 checked')
 return count
with zipfile.ZipFile(dest) as z:
 assert z.testzip() is None
 paths=z.namelist()
 files=plistlib.loads(z.read(root+'_CodeSignature/CodeResources'))['files2']
 assert {root+k for k in files}=={k for k in paths if k.startswith(root+'Resources/')}
 count,blocks=0,0
 for k in paths:
  raw=z.read(k)
  if k.startswith(root+'Resources/'):
   assert hashlib.sha256(raw).digest()==files[k[len(root):]]['hash2']
  if raw[:4] in (bytes.fromhex('cffaedfe'),bytes.fromhex('cafebabe')):
   try:blocks+=verify(raw,k==root+'MacOS/PeakLab')
   except Exception as err:print('failed',k);raise
   count+=1
 for k in ['MacOS/PeakLab','Resources/python/bin/python3.12']:
  assert z.getinfo(root+k).external_attr>>16&0o111==0o111
 print('Verified ARM64',count,'files,',blocks,'pages,',len(files),'sealed resources')
print('SHA-256',hashlib.sha256(dest.read_bytes()).hexdigest())
