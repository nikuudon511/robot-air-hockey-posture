# Initial Posture and Joint Limits in Robot Air Hockey

Ryosei FURUMAI · MANIP · CORO IMARO (M1) · Centrale Nantes

Start with **MANIP_Furumai.pdf**. The first five pages cover the laboratory work. Pages 6–9 develop the question and kinematic prediction. Pages 10–12 report the tests. Page 13 discusses what the evidence supports. Page 14 gives sources, methods and a disclosure of AI assistance.

The independent variable is the **initial forward displacement of the elbow in millimetres**. The baseline posture is denoted by 0 mm or S0. Only the starting configuration is set. The earlier series of swivel-angle games is excluded. The code still uses a zero-swivel reference to construct the baseline and a few legacy functions can compute a swivel angle.

## Inspect without installing anything

- [Two paired comparisons](results/paired_statistics.csv) and [all original serve outcomes](results/paired_pairs.csv) correspond to Table 4. In set A, +40 mm gained 16 returns and lost none. In B it gained 22 and lost none.
- [Intervention](results/intervention.csv) and [paired outcomes](results/intervention_pairs.csv) correspond to Table 5. Serve 128 stayed successful under the added cap. Serve 200 was lost.
- [First contacts](results/gained_contacts.csv) has both observations for each of the 16 gains. [Contact summary](results/contact_summary.csv) gives both the whole sample and the selected subset.
- [Posture sweep](results/posture.csv) and [limit checks](results/limits.csv) underlie Fig. 6 and the engineering discussion.
- [Matched_Serve_34.mp4](video/Matched_Serve_34.mp4) replays the lowest numbered gained serve in A. The two panels have identical time coordinates. Playback slows during contact. A finished panel holds its last sampled state. Only the defending end and the centre line are shown.
- [SpaceR_Forward_40mm.mp4](video/SpaceR_Forward_40mm.mp4) shows a different experiment. The left arm starts 40 mm forward, the right at baseline. Balanced self-play, seed 490000, stationary puck, five detected hits, six seconds, no goal. Physics samples saved 12 ms apart are played at 30 fps (0.36 times real speed). The images in Fig. 3 are from 0, 1200 and 1680 ms of this episode.

## Quick Demo

Use a terminal in the directory containing this README. Tested with Python 3.12 on Linux. Python files and CSVs use UTF-8. To verify the original files before regenerating outputs, run the optional command below on Linux.

    sha256sum --check SHA256SUMS

For a saved-data check without MuJoCo, a graphics device or LaTeX, run the following.

    python3.12 -m venv .venv
    source .venv/bin/activate
    python -m pip install numpy==2.3.5 scipy==1.17.0 pandas==2.2.3 PyMuPDF==1.26.6
    python quick_demo.py

The script rebuilds the results CSVs and checks the archived PDF, numeric comparisons, hashes and tables. Run it before editing the report. For a live physics check, install the remaining packages and simulate just the two versions of serve 34.

    python -m pip install -r requirements.txt
    python quick_demo.py --physics

Expected first contact times are 306 ms (baseline, failed after contact) and 302 ms (+40 mm, successful). The simulator runs locally. No training, network, GPU or ROS installation is needed for these single-arm calculations. The numerical results are deterministic for the supplied environment. Differences in dependencies, solver versions or floating-point arithmetic can change near-boundary trials.

## Rebuild the document and figures

The report folder is a standalone pdfLaTeX project. In Overleaf, zip and upload the contents of report/ and choose main.tex. The original practical is included as a five-page PDF. The title and the explanatory graph at the bottom of page 5 have editable LaTeX sources. The other laboratory text, RViz views and measured KR16 plot are embedded in the supplied front matter. The raw ROS recording and original C++ workspace were unavailable, so these two figures and the historic laboratory measurements cannot be independently regenerated here.

    cd report
    pdflatex -halt-on-error main.tex
    cd ..

For the exact submission layout with PDF bookmarks and clickable bibliography entries, compile the continuation and combine it with the practical.

    cd report
    pdflatex -halt-on-error english.tex
    cd ..
    python assemble.py
    python verify.py

To regenerate the data plots, use a TeX Live installation with pdfLaTeX, Latin Modern, PGF, microtype, caption, booktabs, geometry, amsmath, amssymb and pdfpages. Matplotlib uses its PGF backend for the text. Run from the project root.

    python analyse.py
    python history.py
    python sweep_plot.py
    python diagrams.py
    python timing.py

These use archived CSVs, joint coordinates and robot views. The scripts rebuild Fig. 5, Fig. 6, Fig. 4, the ideal disc diagram and the illustrative timing plot, respectively. Fig. 5 has one update per serve per 4 ms bin. Fig. 6 shades the gaps between sampled regions at the midpoints 190 and 350 mm. These are graphic boundaries. The solid line joins observations in A only.

To change the lab title or timing graph, rebuild these components before recompiling the report. The lab.py replacement targets only the bundled lab_input.pdf, an earlier five-page PDF. Its historical ROS distribution label was removed from the submitted text because only ROS 2 could be confirmed from the practical handout.

    cd report
    pdflatex -halt-on-error title.tex
    pdflatex -halt-on-error lower.tex
    cd ..
    python lab.py

The optional source of the four rendered views is arms.py. Run Blender 4.3.2 before diagrams.py if you change the meshes or joint angles. The script reads the recorded angles and validates the joint anchors. It uses one orthographic camera for all four poses.

    blender -b --factory-startup -t 6 --python arms.py
    python diagrams.py

## Optional SpaceR weights

The main study, paired video and archived results work without the SpaceR checkpoint. To run live self-play or regenerate its video, obtain the original [tournament_balanced.ckpt](https://drive.google.com/drive/folders/1bfj0VCm7wbGKBh5i_-Oso3XCcJbNZ_8E) listed in reference.txt. Save it here as balanced.ckpt. Use only the trusted upstream file. The extractor checks its SHA-256 before deserialization.

    python extract_policy.py
    python verify.py

## Full Reproduction

The commands below replay the archived experiments. On a multicore Linux machine their runtime is considerably longer than the Quick Demo. Runs use 4–7 CPU workers. Output goes into rerun and rerun_matches, leaving the archived raw inputs intact. Reusing these directories overwrites earlier replay outputs. Use a fresh extraction for a clean run.

    python reproduce.py
    python reproduce.py --matches

- The first command runs forward.py, holdout.py, measure.py, pacing.py, replay.py, local.py, check.py and sweep.py. The main sweep verifies each simulated row against the archived inputs and outputs, then checks the extended actuator logs. The original launches in A are regenerated from seed 20261213 by holdout.py before the sweep reads them from the contact records. The shorter command python reproduce.py --interventions stops before the two sweeps.
- The second command replays all 168 forward-offset games with the locally extracted policy and compares their outcomes and recorded metrics. The internal string S1040 is a dispatch code for a 40 mm forward offset. The stored trial label is F40. This is a local implementation of a control interface around SpaceR. It does not reproduce the official tournament.
- The code deliberately checks agreement with the archived study. For new experiments use a copy and modify the regression checks alongside the design. Array comparisons allow small numerical differences. A changed binary return or contact time fails validation.
- For videos install FFmpeg with libx264 and DejaVu Sans. An EGL-capable OpenGL setup is needed for the 3D replay. The comparison can be drawn without OpenGL from the included XY data.

    python compare_video.py
    python compare_video.py --simulate
    MUJOCO_GL=egl python match_video.py

The first line redraws the paired video from saved trajectories. The second regenerates those two traces with MuJoCo. The last line saves the episode states, the three images used in Fig. 3 and the self-play MP4. Add --stills to skip encoding that MP4.

## Experimental records

| Stage | Files | Design |
|---|---|---|
| Initial geometry | sagittal.py, sweep.py, data/forward_geometry.csv, data/coefficients.json | Solve for joints 2, 4, 6 and 8. The extended branch uses continuation. The shoulder and mallet stay fixed. |
| Pilot | data/forward_trials.csv, results/pilot.csv | Seed 20261212. 108 launches per condition from 18 lateral magnitudes, their mirrored copies and three speeds. Eleven shifts from −40 through +160 mm in 20 mm steps, each at waits 0 and 80 ms. 2,376 runs. The zero-wait fast stratum selected +40 mm. |
| A | data/paired_*.csv | Seed 20261213. 300 serves at 22 postures from 0 to 380 mm in 20 mm steps, plus 390 and 396 mm. |
| B | data/20261214_*.csv | Seed 20261214. 300 new serves at 0, 40, 160, 180, 200, 240, 280, 320, 340, 360 and 396 mm. |
| Contact and delay checks | data/holdout.csv, data/contacts.csv, sensor.py | Four offsets in A at two delays, 2,400 rows. The 1,200 detailed observations are the zero-wait subset. |
| Intervention | pacing.py, data/pacing.csv | A, three conditions of 300. The additional cap uses the smaller scale at each 4 ms update before either first contact. The last command is held until the next update. |
| Bias check | replay.py, data/ablation.csv, data/history.csv.gz | 600 ordinary runs and 600 without posture bias. The 4 ms history file covers the ordinary runs. One zero-bias trial exceeded nominal speed after impact. |
| Limit audit | audit/*.csv | 9,900 matched replays with extended torque and rate measurements. These are checks on the same observations. |
| Self-play | data/forward_matches.csv, video/replay.csv | 24 seeds, 490000–490023. S0/S0 plus F40, F80 or F160 on either side against S0. Goal opening 250 mm, initially stationary puck. Six-second cutoff. |

The seed integers are identifiers. A serve ID is meaningful only within its set. The pilot, delay checks, intervention, sensitivity checks and repeated logs must not be added to the 9,900 observations to inflate sample size.

## Definitions and limitations

A return requires contact followed by crossing x = 0 with positive forward velocity within 1.6 s of launch, before x reaches −0.94 m. Further hits and wall rebounds are allowed. A miss means no contact. hit_ms is zero for a miss in the sweep files. gap_mm uses the absolute lateral separation of the two centres at first contact. The mean lateral error at predicted arrival in Table 5 instead compares the tool with its target. The velocity after contact refers to the end of the first consecutive burst of contact samples. Later contacts may change the result. The angle in Table 6 is the absolute planar angle of MuJoCo's oriented contact normal.

The 4 ms controller acts on a 1 ms model. It uses cached kinematics from the previous step after initialisation. The commanded scale multiplies all nine joint rates. The columns j1 through j9 count 1 ms steps attributed to each limiting joint through first contact, including the contact step, or through termination for a miss. effective_ms integrates the common scale across the nominal 120 ms swing. It is an explanatory approximation. The inner torque limiter can still slow tracking.

speed_ratio is the maximum simulated joint speed relative to its nominal bound. command_fraction is the peak after rate scaling. angle_ratio is the maximum absolute joint angle divided by the positive joint bound. applied_fraction uses the peak actuator torque relative to the XML motor control range. torque_limited_ms counts steps in which the pre-limit request triggered torque reduction. overload_if_limited records the peak requested fraction only on those steps and is zero if no such step occurred. tau2 is the absolute actuator torque at first contact in N m. No energy or physical endurance measurement was made.

analyse.py uses a two-sided exact binomial test conditional on discordant pairs (McNemar). The reported 95% interval bounds the paired probability difference by combining 97.5% exact marginal intervals on the two discordant cells. The union bound protects joint coverage even with a zero cell. It is conservative. Neither calculation corrects an exploratory search for the best of 22 postures. Results apply to the given simulated launch distribution.

## Provenance

See reference.txt for model and checkpoint sources, revisions and checksums. The MIT notices in LICENSE-model.txt, LICENSE-SpaceR.txt and LICENSE-Dreamer.txt accompany the assets and code. The optional policy.npz is excluded from distribution. When present its hash is checked in verify.py. The supplied model files are local adaptations. The repository revision in the report is the identifier recorded with those assets.

The report credits ChatGPT for assistance with code, execution, drafting, editing, references and figures. The numerical claims are tied to the archived logs. The individual course rules, the exact version of the original lecture slides and the ROS installation on the laboratory machine were not independently available.

## Division of work

The research question arose from the student's badminton experience and MANIP practical. The student directed the comparison of ready postures, requested the additional tests and reviewed earlier report versions. ChatGPT drafted and revised the English extension, helped design the analyses, produced and ran Python code, checked results against the supplied archives and publications, and built the LaTeX layout and visualisations. The graphics on pages 5–12 use an analytic example, MuJoCo replay states, robot meshes, an idealised contact construction or measured simulation quantities. None is evidence of a physical hardware trial. The first five pages derive from an existing laboratory report. Historic laboratory values were retained and their original measurement process could not be rerun here. External models, agent code and literature results are credited separately.
