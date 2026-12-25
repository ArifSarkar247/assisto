# CCTV behaviour-alert bench — sources and licences

Every set below is **openly licensed** and is **downloaded on the CI runner
only** (`fetch_sets.py`), checked (md5 / size + S3 ETag / pinned git commit),
used and deleted. No video, picture or annotation file is committed to this
repository. Labels are the dataset authors' own human annotations — never
our models' output. Privacy: the bench only counts person boxes, body
keypoints and pixel changes; it never identifies anyone, never uses a face.

| set | what we use it for | licence | credit (as the authors ask) | source |
|---|---|---|---|---|
| MEVA (Multiview Extended Video with Activities) | intrusion, crowd, night (simulated low light), false fight / pocket alerts per camera-hour | CC BY 4.0 | "Multiview Extended Video with Activities" (MEVA) dataset by Kitware Inc. and the Intelligence Advanced Research Projects Activity (IARPA) | videos: `https://mevadata-public-01.s3.amazonaws.com/` (12 clips listed in `sets.json`), annotations: `https://gitlab.kitware.com/meva/meva-data-repo` at commit `421841a75577b697c314e952e585aecbb1b99e17` |
| Bus Violence | fight (scuffle) | CC BY 4.0 | L. Ciampi, P. Foszner, N. Messina, M. Staniszewski, C. Gennaro, F. Falchi, G. Serao, M. Cogiel, D. Golba, A. Szczęsna, G. Amato — "Bus Violence: a large-scale benchmark for video violence detection in public transport", Zenodo, doi:10.5281/zenodo.7044203 | https://zenodo.org/records/7044203 |
| Shoplifting / normal ("Development of Dataset for Detection of Various Events") | theft (possible concealment), hand to pocket | CC BY 4.0 | the authors listed on the Zenodo record, doi:10.5281/zenodo.10149996 | https://zenodo.org/records/10149996 |
| RTMPose-t (model, not data) | body keypoints for the pocket rule | Apache-2.0 | OpenMMLab MMPose | `sets.json` → `pose_model` (SHA-256 pinned) |
| X3D-XS (model, not data) | fight: video model; cctv-c exports it to ONNX on CI for the Shop Box (`x3d_export.py`, artifact only, never committed) | Apache-2.0 | Facebook AI Research, PyTorchVideo model zoo (X3D: Feichtenhofer, CVPR 2020) | `https://dl.fbaipublicfiles.com/pytorchvideo/model_zoo/kinetics/X3D_XS.pyth` (SHA-256 pinned in `cctv-behave.yml`) |

cctv-c: the fight heads (`fight_head.json`, two small logistic regressions)
are fit on the Bus Violence **development** half only (credit above) and are
a CI artifact; the Shop Box code that uses them is `edge/shopbox/shopbox/fight.py`.

## Splits (tuning never sees the reported half)

- MEVA: by **camera** — 6 development cameras, 6 held-out cameras (no camera in both).
- Bus Violence: the authors' own train list = development, test list = held-out.
- Shoplifting: no official split; a hash of the file name puts each clip in development or held-out (50 / 50). The same actors / shop appear in both halves (cuts of one source video are kept in one half), so its held-out numbers are optimistic — said next to every number.

## Honest limits (printed with every result)

- MEVA person tracks are **activity-centric**: a person nobody annotated counts as a "false" alert here, so intrusion / crowd **precision is a lower bound**; recall is measured only against annotated people at least 6 % of the picture tall.
- Bus Violence and shoplifting are **staged by actors**; clip-level precision / recall is not the same as false alerts per camera-day. MEVA (1 hour of ordinary CCTV, with hugs, handshakes and people talking close) gives the false-alert rate per camera-hour.
- Night here is **simulated** low light (MEVA frames darkened in three steps with sensor noise); the real night clips stay in `tools/cctvacc/clips.json` (cctv-accuracy.yml, mode=clips).
