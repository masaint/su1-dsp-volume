# SMSL SU-1 DSP · experimental Windows volume firmware patch

**High risk. This is an unofficial, source-only experiment for one exact V8.15 package. Applying modified firmware could permanently brick your DAC, prevent USB recovery, erase presets, affect warranty coverage or cause unexpected full-scale output. Hearing, amplifier and speaker damage are possible. No recovery procedure is guaranteed.**

Use entirely at your own risk. You are responsible for deciding whether to use this project, checking compatibility, making backups and managing playback levels. The software is provided as is, without warranty. To the fullest extent permitted by law, the authors, maintainers and contributors accept no liability for damage, loss, injury or expenses arising from its use. See [LICENSE](LICENSE).

For an offline Windows EQ editor, see [OpenSMSL](https://github.com/masaint/opensmsl). The EQ app is independent of this patch. Neither project is affiliated with SMSL, XMOS, Thesycon or AKM.

## Purpose

On one SU-1 DSP, the USB device advertised writable volume and mute but changing them did not attenuate the RCA output. This offline builder clears those control masks so Windows can apply its own shared-mode volume and mute. It leaves the Feature Unit in the signal graph. It does not implement gain inside the DAC. ASIO and exclusive mode may still deliver full output. It is not a fix for USB disconnects.

**Only the 32-band SU-1 DSP was tested.** Do not use on a non-DSP SU-1, SU-3, other models, other firmware or unverified board revisions. A matching archive cannot identify the hardware in front of you.

## Reproduce the offline experiment

The repository contains no firmware, updater, driver or vendor source. Obtain your own legitimate [SMSL V8.15 package](https://www.smsl-audio.com/portal/product/downlist/id/13.html). The original image must be 1,167,360 bytes with the SHA-256 below. The expected archive name is SU1DSPUSBDFUV8015261030.zip. Python 3.10+ standard library suffices.

~~~text
python -B build.py --archive "path/to/SU1DSPUSBDFUV8015261030.zip"
python -B verify.py --archive "path/to/SU1DSPUSBDFUV8015261030.zip"
~~~

The tools only work on files. The .candidate output is deliberately excluded from version control. Keep it private. The verifier compares every byte, independently recomputes all 35 CRCs for both images, reconstructs the HID descriptor, checks the three EQ tables against stock, reverses the patch in memory and tests rejection of a corrupted image. These checks cannot establish bootability or safety. No flashing instructions or firmware binaries are distributed.

| SHA-256 | Image |
|---|---|
| `c3fbc4d17fc247c8d044df07907659b6fd3f8530c9548f215c175873ba6ba424` | Stock update_hf87611_v8.1.5.bin |
| `db620b620fcf39b4318691dec9c5087e829d9af83b4ca4d95504eb6057414758` | Experimental image |

Read [technical notes and test evidence](TESTING.md) before evaluating the idea. Preserve the original archive, export all user slots and keep amplification off during any hardware work. A stock file alone cannot recover hardware that no longer enumerates. Contact the manufacturer for a supported fix.

