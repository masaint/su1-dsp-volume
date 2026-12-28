# Technical notes

The package consists of seven inferred page-aligned regions. The decoded byte order swaps the two nibbles within each file byte. The region at 0x20000 matched the live 0815 device revision, EQ data and 309-byte configuration after filling the 83-byte HID length at runtime. No identifier, USB routing, HID data, signature or boot policy changes are involved.

| Decoded offsets | Change |
|---|---|
| 0x5B1ED, 0x5B1F1, 0x5B1F5 | UAC2 Feature Unit 10 master, left and right masks 0x0F to zero |
| 0x5B30A, 0x5B30B | UAC1 fallback left and right masks 0x03 to zero |
| 0x5C284–0x5C287 | First tile CRC 0x8F35693B to 0xD4969BA2 |

The XMOS [tools guide](https://www.xmos.com/documentation/XM-014363-PC/pdf/xtc_tools_guide_v15.3.pdf#page=46) describes the general flash layout. We inferred the specific CRC ranges from this package. Both region CRCs start at offset 12. One ends at 256, the other at the declared image end. The three segment CRCs use the segment's payload word count followed by payload bytes. Once the tile CRC is updated, the region CRC recomputes to the original value. Only nine file bytes change. The source-level fix would ideally come from SMSL, with [output volume control](https://github.com/xmos/lib_xua/blob/57c48ae0c008ed5c13e5f5d8375051894c0fe412/lib_xua/api/xua_conf_default.h#L1286-L1293) configured consistently with the DSP path.

## One physical test

The vendor utility reported a successful transfer. The live high-speed descriptor differed only at offsets 73, 77 and 81. Initially Windows reused its hardware capability mask 3 and the volume OSD stopped responding. After reboot, on the same endpoint, port and XMOS 6.20 driver, the mask was 0 and the software range was −96 to 0 dB. The owner reported working control. A previous driver test had a pending restart, so the observations cannot isolate all causes. [Windows software controls apply to shared-mode playback](https://learn.microsoft.com/en-us/windows/win32/coreaudio/endpoint-volume-controls).

The companion EQ project subsequently authenticated and read all ten slots, changed a user band, observed persistence across USB power loss and restored the bank. No conclusions about other devices, acoustic performance, optical playback, full-speed UAC1, long-term reliability, failed-update recovery or support from the vendor follow from this test.

