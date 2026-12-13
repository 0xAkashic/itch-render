# VIDEO-PLAN — চুলকালে চুলকানি আরও বাড়ে কেন? (Sakibulu, science-body)

STEP 0 (answered): kind=science-body interior explainer; brand=**Sakibulu**
(FRONT print only); topic=itch/serotonin loop (WashU Neuron 2014, mice;
no Zack-owned itch version found); script=`script_FINAL_60s.txt`
(101 words, 6 beats, fact fixes বহুগুণ->অনেক, মুহূর্তেই->অনেক কমে);
voice=ElevenLabs Sabbir `voice/vo_60s_sabbir.mp3`;
render=Blender 5.2.5 Cycles (local build+gate stills; Kaggle pack for
full render). Old 39.7s plan/script/voice superseded.

## Locked format
720×1280, 30 fps, Cycles 16 samples, OpenImageDenoise ON.
Probe: `SETUP OK CYCLES 16 DENOISE True 720 1280 FPS 30`

## Timing (MEASURED from final voice, not proportional)
ffprobe: **52.846 s** → voice frames ceil(52.846×30)=**1586**, settle
tail 45 → **TOTAL 1631 frames**. Sentence boundaries from ffmpeg
silencedetect (noise=-35dB, d=0.18) long pauses (silence_start
3.74/10.46/14.50/20.52/25.37/32.20/36.97/45.46), cuts at midpoints:

| Line | Frames | Beat | Bangla (short) |
|---|---|---|---|
| S1 | 1–123 | B1 hook | আপনি যখন চুলকান, চুলকানি আরও বেড়ে যায় |
| S2 | 124–320 | B2 pain | প্রথমে আরাম, নখের আঁচড়ে সামান্য ব্যথা |
| S3 | 321–442 | B2 pain | ব্যথার সংকেত মস্তিষ্কে যায় |
| S4 | 443–629 | B3 serotonin | মস্তিষ্ক সেরোটোনিন নিঃসরণ করে |
| S5 | 630–772 | B3 trap | মেরুদণ্ডে নেমে ভুল পথে যায় |
| S6 | 773–983 | B4 neuron | চুলকানির নিউরন জাগিয়ে তোলে |
| S7 | 984–1129 | B4 neuron | অনুভূতি অনেক বেড়ে যায় |
| S8 | 1130–1385 | B5 cycle | আরও জোরে চুলকান, আরও সেরোটোনিন, আরও চুলকানি |
| S9 | 1386–1586 | B6 mice | ইঁদুরে সংযোগ আটকালে চুলকানি অনেক কমে |
| TAIL | 1587–1631 | settle | no narration |

Captions later from measured voice timing only.

## Cast / set
ONE new MPFB man (late 20s, South-Asian phenotype mix, short black
hair), maroon tee with **Sakibulu** front print, dark shorts, barefoot,
seated on sofa in living-room set (Window 360 / Ceiling 80 / Front 45 /
Lamp 22 / world 0.13). He scratches his LEFT forearm with his RIGHT
hand; speed/amplitude escalates S1→S8, stops exhausted in S9.
Face readable in exterior shots. Hand must be visibly ON forearm.

## Interiors (real tissue context, no void/diagram/icons/labels)
- `skin` (x=40): forearm tissue block — epidermis/dermis, fat, muscle,
  cream nerve fibre with pain beads travelling up, small vessels,
  scratch-reddened surface.
- `brain` (x=60): folded cerebrum + cerebellum + brainstem in dark
  cranial context; pale serotonin beads released at brainstem.
- `cord` (x=80): spinal cord in dark canal, vertebra arcs + muscle/fat;
  white/grey matter, dorsal-horn itch neurons with dendrites; beads
  descend, neurons pulse/fire (tissue-coloured, not neon); S9 blocked:
  beads stop, neurons dim.
Anti-candy clamp: base×0.68, rough≥0.52, coat≤0.05, SSS≤0.25, alpha≥0.85.

## Shot table (20 shots, avg 82 f ≈ 2.7 s; gate key per shot)
| # | Frames | Key | Kind | Beat | Camera |
|---|---|---|---|---|---|
| 1 | 1–123 | 70 | ext | seated scratching, annoyed to camera | slow push wide→medium |
| 2 | 124–220 | 175 | ext | relief face, scratching eases | arc, face close |
| 3 | 221–320 | 275 | ext | right hand ON left forearm, nails drag, red | macro push contact |
| 4 | 321–442 | 390 | int skin | pain beads up nerve fibre | track up fibre |
| 5 | 443–540 | 500 | int brain | signal arrives brain/brainstem | orbit push |
| 6 | 541–629 | 590 | int brain | serotonin beads released downward | push brainstem |
| 7 | 630–705 | 675 | int cord | beads descend cord in canal | dolly down |
| 8 | 706–772 | 745 | int cord | beads turn to dorsal horn (wrong path) | push-in |
| 9 | 773–880 | 835 | int cord | itch neurons wake | slow orbit close |
| 10 | 881–983 | 940 | int cord | neurons firing/pulsing | push closer |
| 11 | 984–1060 | 1025 | ext | face: itch worse | handheld-ish push |
| 12 | 1061–1129 | 1100 | ext | scratching harder, arm red | low arc arm+face |
| 13 | 1130–1200 | 1170 | ext | cycle: fast hard scratch | arc |
| 14 | 1201–1270 | 1240 | int cord | loop firing faster | pull+push |
| 15 | 1271–1330 | 1305 | int skin | pain beads faster | track up |
| 16 | 1331–1385 | 1360 | int brain | more serotonin released | orbit |
| 17 | 1386–1460 | 1430 | ext | hand stops, exhausted | slow pull-out |
| 18 | 1461–1540 | 1505 | int cord | connection blocked, neurons dim | push, settle |
| 19 | 1541–1586 | 1570 | ext | tired look at camera | slow push |
| 20 | 1587–1631 | 1615 | ext | settle tail, head shake | pull-out wide |

## Package / gates
`package/common.py` + stages 00–07. Gate stills (stage 05) FINAL
quality, one per shot (20), viewed + QC'd per shot before approval.
Stages 06/07 refuse without `gate_stills/APPROVED.txt`.
NO full render / captions / upload in this stage.
