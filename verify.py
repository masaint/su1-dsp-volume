"""Check saved files without running build.py or accessing the DAC."""
from pathlib import Path
import hashlib, struct, argparse, zipfile
P=Path(__file__).resolve().parent
def require(x):
    if not x:
        raise ValueError("Verification failed")
def sha(b):
    return hashlib.sha256(b).hexdigest()
def decode(b):
    return bytes((x>>4) + (x%16)*16 for x in b)
def u(b,i):
    return int.from_bytes(b[i:i+4],"little")

# Independent shift-register implementation (no zlib).
def advance(x):
    for _ in range(8):
        x=(x>>1) ^ (0xedb88320 if x&1 else 0)
    return x
lookup=list(map(advance,range(256)))
def crc(payload):
    r=0xffffffff
    for (word,) in struct.iter_unpack("<I",payload+b"\x00"*4):
        for _ in range(4):
            r=(r>>8)^lookup[r&255]
        r^=word
    return r^0xffffffff

def test(d):
    verified=[]
    for i in (0,0x20000,0x5e000,0x79000,0xae000,0xe4000,0x102000):
        end=i+u(d,i+16)
        require(u(d,i+4)==crc(d[i+12:i+256]))
        require(u(d,i+8)==crc(d[i+12:end]))
        offsets=[i+128,i+u(d,i+64),i+u(d,i+96),end]
        for a,b in zip(offsets,offsets[1:]):
            count=(b-a-4)//4
            require(crc(count.to_bytes(4,"little")+d[a:b-4])==u(d,b-4))
        verified.append((i,u(d,i+4),u(d,i+8),*(u(d,p-4) for p in offsets[1:])))
    return verified

def parse(blob):
    pos=0
    while pos<len(blob):
        n=blob[pos]
        require(n>=2 and pos+n<=len(blob))
        yield blob[pos:pos+n]
        pos+=n

def report(d):
    first=d.index(bytes.fromhex("0683ff000022000009010000"),0x20000,0x5c288)
    out=b""
    for ptr, in struct.iter_unpack("<I",d[first-164:first]):
        a=0x225ac+ptr-0x80000
        require(0x225ac<=a<0x5c284)
        out+=d[a:a+(1,2,3,5)[d[a]&3]]
    return out

def verify(path):
    with zipfile.ZipFile(path) as z:
        f,=[m for m in z.infolist() if m.filename.endswith(".bin")]
        require(f.file_size==1167360)
        raw=z.read(f)
    candidate=(P/"SU1-DSP-815-EXPERIMENTAL-DO-NOT-FLASH.candidate").read_bytes()
    require(sha(candidate)=="db620b620fcf39b4318691dec9c5087e829d9af83b4ca4d95504eb6057414758")
    require(sha(raw)=="c3fbc4d17fc247c8d044df07907659b6fd3f8530c9548f215c175873ba6ba424")
    require(len(raw)==len(candidate))
    print("Stock SHA256     ",sha(raw))
    print("Experiment SHA256",sha(candidate))
    old,d=decode(raw),decode(candidate)
    require(decode(d)==candidate)
    original=test(old)
    new=test(d)
    print("All 35 stored CRCs passed in each file. Decoded candidate values")
    print("offset    page      image     bootstrap tile0     tile1")
    for r in new:
        print("  ".join(f"{x:08X}" for x in r))
    require([(j,k) for j in range(7) for k in range(6) if original[j][k]!=new[j][k]]==[(1,4)])
    restored=bytearray(candidate)
    changes=[i for i in range(len(raw)) if raw[i]!=candidate[i]]
    require(changes==[0x5b1ed,0x5b1f1,0x5b1f5,0x5b30a,0x5b30b,*range(0x5c284,0x5c288)])
    print("Offset    File       Decoded")
    for i in changes:
        print(f"{i:08X}  {raw[i]:02X} -> {candidate[i]:02X}   {old[i]:02X} -> {d[i]:02X}")
        restored[i]=raw[i]
    require(restored==raw)
    print("Reversed 9 edits in memory. Original restored byte for byte.")
    live=bytearray(old[0x5b1a4:0x5b1a4+309])
    live[300]=83
    require(sha(live)=="79dcecd64b91333002a5c79ca23c5bd3b7d0cf28861e0b106efca4255214d39d")
    hid=report(d)
    require(len(hid)==83 and report(old)==hid)
    predicted=bytearray(d[0x5b1a4:0x5b1a4+309])
    predicted[300:302]=len(hid).to_bytes(2,"little")
    require(len(live)==len(predicted)==309)
    require([i for i in range(309) if predicted[i]!=live[i]]==[73,77,81])
    entries=list(parse(predicted))
    require([e for e in entries if e[1:3]==b"\x24\x06"]==[bytes.fromhex("1224060a02")+bytes(13)])
    require(any(e[:8]==bytes.fromhex("0c2403140103000a") for e in entries))
    # UAC1 is a static prefix. Do not interpret bytes beyond the two endpoint descriptors.
    fallback=list(parse(d[0x5b2dc:0x5b35c]))
    require([e for e in fallback if e[1:3]==b"\x24\x06"]==[bytes.fromhex("0a24060a010100000000")])
    print("UAC2 prediction differs from reconstructed stock only at 73, 77, 81. HID report identical.")
    print("UAC1 static prefix checked. No live fallback configuration captured.")
    table=raw[0x5063c:0x5063c+37280]
    require(sha(decode(table))=="e2ded32b8b8a20cdd1d0051eafa024007d1681743779b01625826fa47195b7ab")
    require(all(candidate[p:p+37280]==table for p in [0x5063c,0xa26ec,0xd76fc]))
    print("Three factory EQ tables match stock.")
    changed=bytearray(d)
    changed[0x5b1ed]=15
    try:
        test(bytes(changed))
    except ValueError:
        print("Negative control passed. Unrepaired single-byte edit rejected.")
    else:
        raise ValueError("Damaged image accepted")
    print("Offline checks only. Boot selection, USB behavior, user settings and recovery unverified.")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,default=Path.home()/"Downloads"/"SU1DSPUSBDFUV8015261030.zip")
    verify(p.parse_args().archive)

