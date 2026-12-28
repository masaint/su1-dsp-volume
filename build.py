"""Offline only. No device I/O and no updater. Python 3.10+."""
from pathlib import Path
import struct, hashlib, zipfile, zlib, argparse

ROOT = Path(__file__).resolve().parent
ARCHIVE = Path.home()/"Downloads"/"SU1DSPUSBDFUV8015261030.zip"
FILENAME = "SU1-DSP-815-EXPERIMENTAL-DO-NOT-FLASH.candidate"
ORIGINAL = "c3fbc4d17fc247c8d044df07907659b6fd3f8530c9548f215c175873ba6ba424"
CONFIG = "79dcecd64b91333002a5c79ca23c5bd3b7d0cf28861e0b106efca4255214d39d"
SWAP = bytes(((i & 15)<<4) | (i>>4) for i in range(256))
TARGET = 0x20000
UAC2 = 0x5b1a4
UAC1 = 0x5b2dc
EDITS = {0x5b1ed:15,0x5b1f1:15,0x5b1f5:15,0x5b30a:3,0x5b30b:3}
MASK = 0xffffffff

def check(test,message):
    if not test:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def stock(path):
    with zipfile.ZipFile(path) as z:
        entry, = [m for m in z.infolist() if m.filename.endswith(".bin")]
        check(entry.file_size==1167360,"Wrong image length")
        data=z.read(entry)
    check(sha(data)==ORIGINAL,"Wrong firmware SHA-256")
    return data

def crc(buf):
    # Exact recurrence inferred from the stock file, expressed with IEEE CRC32.
    return zlib.crc32(b"\xff"*4+buf,MASK)

def checksums(data):
    pos = 0
    records = []
    while pos<len(data):
        w=struct.unpack_from("<32I",data,pos)
        check(w[0]==0x0ca7fa11 and w[3]==64 and w[4]==w[6] and w[7]==2,"Header mismatch")
        end=pos+w[4]
        check(pos+256<end<=len(data),"Bad length")
        check(w[1]==crc(data[pos+12:pos+256]) and w[2]==crc(data[pos+12:end]),"Bad page/image CRC")
        p=pos+128
        sums=[]
        for start,length in [(w[14],w[15]),(w[16],w[18]),(w[24],w[26])]:
            stop=p+4*length
            check(p==pos+start and p+4<stop<=end,"Bad segment")
            stored=struct.unpack_from("<I",data,stop-4)[0]
            check(stored==crc(struct.pack("<I",length-1)+data[p:stop-4]),f"Bad CRC at {stop-4:#x}")
            sums.append(stored)
            p=stop
        check(p==end,"Segment gap")
        records.append((pos,w[1],w[2],*sums))
        pos=(end+4095)&~4095
        check(data[end:pos]==b"\xff"*(pos-end),"Unexpected padding")
    check(pos==len(data) and len(records)==7,"Bad region count")
    return records

def build(raw):
    data=bytearray(raw.translate(SWAP))
    check(sha(raw)==ORIGINAL, "Wrong input")
    live=bytearray(data[UAC2:UAC2+309])
    live[300]=83
    check(sha(live)==CONFIG, "Unexpected USB configuration")
    checksums(data)
    check(data[UAC2-12:UAC2-10]==b"\x15\x08","Wrong bcdDevice")
    expected=bytearray(live)
    expected[300]=0
    check(data[UAC2:UAC2+309]==expected,"UAC2 template mismatch")
    check(data[UAC1+39:UAC1+49]==bytes.fromhex("0a24060a010100030300"),"UAC1 template mismatch")
    for offset,old in EDITS.items():
        check(data[offset]==old,"Control mismatch")
        data[offset]=0
    words=struct.unpack_from("<32I",data,TARGET)
    start=TARGET+words[16]
    pos=TARGET+words[24]-4
    check(start<min(EDITS)<max(EDITS)<pos==0x5c284,"Wrong tile")
    value=crc(struct.pack("<I",words[18]-1)+data[start:pos])
    struct.pack_into("<I",data,pos,value)
    checksums(data)
    return bytes(data.translate(SWAP))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",type=Path,default=ARCHIVE)
    args=parser.parse_args()
    image=build(stock(args.archive))
    check(sha(image)=="db620b620fcf39b4318691dec9c5087e829d9af83b4ca4d95504eb6057414758","Unexpected output")
    out=ROOT/FILENAME
    if not out.exists():
        with out.open("xb") as f:
            f.write(image)
    check(out.read_bytes()==image,"Destination differs. Refusing to overwrite it.")
    print("Offline experiment only. DO NOT FLASH.",sha(image))

