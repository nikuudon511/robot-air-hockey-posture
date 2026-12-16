# Reproducing the robot air hockey study

Ryosei Furumai · MANIP · Centrale Nantes

[Read the report](MANIP_Furumai.pdf) · [English overview](../README.md) · [日本語](../README.ja.md)

Part I (pp. 1–5) covers the ROS 2 laboratory. Part II (pp. 6–14) starts with a badminton coaching cue, uses a Jacobian to select a ready posture, then tests it in MuJoCo. All measurements below concern single returns with a fixed controller. The SpaceR demonstration is separate.

## Quick start

Run these commands from the **reproduction** directory with Python 3.12 on Linux. Check the original file hashes before regenerating outputs.

~~~bash
sha256sum --check SHA256SUMS --quiet
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python check_set_c.py
python set_c.py
~~~

[check_set_c.py](check_set_c.py) verifies the archived observations, paired statistics and contact angles. It only needs NumPy, pandas and SciPy. [set_c.py](set_c.py) evaluates 397 initial configurations with MuJoCo, selects 106 mm and simulates serve 3 from Figure 6. The controller does not need a GPU, ROS, a display or learned weights.

| Serve 3, set C | First contact | Lateral gap | Return |
|---|---:|---:|---|
| Baseline | 282 ms | 46.82 mm | No |
| Elbow +106 mm | 273 ms | 27.07 mm | Yes |
| +106 mm with baseline slowdown | 282 ms | 47.20 mm | No |

For the full set C replay and the report checks, run

~~~bash
python set_c.py --full --workers 4
python verify.py
~~~

The simulator writes to `rerun_c/` and checks each CSV against [results/set_c](results/set_c). Rerunning replaces the generated files in that directory. The supplied model is shared with A/B. Solver or dependency changes may affect borderline contacts. The default tests take the archived target values as regression checks.

## Set C data map

A and B informed the [selection rule](results/set_c/design.txt). The comparison of 0 and 106 mm was chosen before generating the 300 launches of C with NumPy seed 20261216. It was an internal prediction. The other three offsets are descriptive. All five conditions replay the same 300 launches for 1,500 trials. The cap and starting-position tests reuse these launches.

| Report | Inputs and records | What to check |
|---|---|---|
| pp. 7–9 | [screen.csv](results/set_c/screen.csv), [local.py](local.py), [sweep.py](sweep.py) | At the initial pose compute the largest joint demand relative to 97% of the nominal bound for each of two planar velocity commands, (0, 1.72) and (1, 1) m/s. Minimise the larger value. |
| p. 10, Table 2 | [0](results/set_c/C_0.csv), [40](results/set_c/C_40.csv), [106](results/set_c/C_106.csv), [200](results/set_c/C_200.csv), [360](results/set_c/C_360.csv) mm | Match by serve ID. Returns at 0 and 106 mm were 263 and 295. All 32 gains were contacts at baseline. Baseline misses 79 and 117 became contacts but remained failed returns. |
| p. 11, Figure 6 | [contact_angles.csv](results/set_c/contact_angles.csv) | Coordinates are in metres. Compute atan2(abs(py − my), px − mx) in degrees for the line from mallet to puck. Compare only the 298 paired contacts. The angle describes contact geometry, not the outgoing trajectory. |
| p. 11, Table 3 | [cap.csv](results/set_c/cap.csv) | Three rows per serve. Before either first contact, cap the selected posture's scale by the recorded baseline scale. Every capped return outcome matched baseline. |
| p. 12, Figure 7 | [posture.csv](results/posture.csv), [limits.csv](results/limits.csv) | The earlier A/B sweeps use 600 distinct launches and 9,900 posture trials. |
| p. 13 | [mallet_starts.csv](results/set_c/mallet_starts.csv) | Explore relative start positions with the elbow 106 mm forward. No active backswing is commanded. |

In [results/set_c](results/set_c), `runX_Y.csv` moves the initial mallet position and pre-swing target X mm back and starts the swing Y ms earlier. The launch, success criterion and speed limits stay fixed. The added fields are the pre-impact mallet velocity along the line of centres (`normal`) and forward axis (`vx`) in m/s, its x position in metres (`mx`), and the absolute lateral separation between the puck and the intended target in mm (`sep`). The time integral still uses the nominal final 120 ms window. Positive delay in the summary means later contact than the unshifted +106 mm condition.

## Report sources

Run `python assemble.py` from this directory with pdfLaTeX installed to build [report/main.tex](report/main.tex) twice and replace MANIP_Furumai.pdf. Then run `python verify.py`. The [Overleaf file list](report/README.txt) specifies all inputs. The original RViz images and KR16 path vertices are included. The historical ROS measurement log and C++ workspace are unavailable.

## Earlier A/B and video examples

- [Paired comparisons](results/paired_statistics.csv) and [original outcomes](results/paired_pairs.csv) cover the earlier +40 mm comparison. A gained 16 returns and B gained 22, with no losses.
- [Intervention](results/intervention.csv) and [paired outcomes](results/intervention_pairs.csv) show the A cap experiment. [First contacts](results/gained_contacts.csv) and the [summary](results/contact_summary.csv) describe the 16 gains in A.
- [Matched serve 34](video/Matched_Serve_34.mp4) is a selected A example, baseline versus +40 mm. Run `python quick_demo.py --physics` to rebuild the A/B summary files, verify the report and simulate this pair. Expect contact at 306 ms (failed return) and 302 ms (successful return).
- [SpaceR self-play](video/SpaceR_Forward_40mm.mp4) uses the balanced policy, seed 490000, a stationary puck and six simulated seconds. The left arm starts 40 mm forward, the right at baseline. Five hits and no goal were recorded. Playback is 0.36 times real speed.

## Optional SpaceR weights

The main study, paired video and archived results work without the SpaceR checkpoint. To run live self-play or regenerate its video, obtain the original [tournament_balanced.ckpt](https://drive.google.com/drive/folders/1bfj0VCm7wbGKBh5i_-Oso3XCcJbNZ_8E) listed in reference.txt. Save it here as balanced.ckpt. Use only the trusted upstream file. The extractor checks its SHA-256 before deserialization.

    python extract_policy.py
    python verify.py

## Replaying A/B and SpaceR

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

The first line redraws the paired video from saved trajectories. The second regenerates those two traces with MuJoCo. The last line saves the episode states, three still images and the self-play MP4. Add --stills to skip encoding that MP4.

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

A return requires contact followed by crossing x = 0 with positive forward velocity within 1.6 s of launch, before x reaches −0.94 m. Further hits and wall rebounds are allowed. A miss means no contact. hit_ms is zero for a miss in the sweep files. gap_mm uses the absolute lateral separation of the two centres at first contact. In the earlier A intervention, the mean lateral error at predicted arrival instead compares the tool with its target. The velocity after contact refers to the end of the first consecutive burst of contact samples. Later contacts may change the result. The earlier A contact summary uses MuJoCo's oriented contact normal. Set C uses the line of centres defined above.

The 4 ms controller acts on a 1 ms model. It uses cached kinematics from the previous step after initialisation. The commanded scale multiplies all nine joint rates. The columns j1 through j9 count 1 ms steps attributed to each limiting joint through first contact, including the contact step, or through termination for a miss. effective_ms integrates the common scale across the nominal 120 ms swing. It is an explanatory approximation. The inner torque limiter can still slow tracking.

speed_ratio is the maximum simulated joint speed relative to its nominal bound. command_fraction is the peak after rate scaling. angle_ratio is the maximum absolute joint angle divided by the positive joint bound. applied_fraction uses the peak actuator torque relative to the XML motor control range. torque_limited_ms counts steps in which the pre-limit request triggered torque reduction. overload_if_limited records the peak requested fraction only on those steps and is zero if no such step occurred. tau2 is the absolute actuator torque at first contact in N m. No energy or physical endurance measurement was made.

analyse.py uses a two-sided exact binomial test conditional on discordant pairs (McNemar). The reported 95% interval bounds the paired probability difference by combining 97.5% exact marginal intervals on the two discordant cells. The union bound protects joint coverage even with a zero cell. It is conservative. Neither calculation corrects an exploratory search for the best of 22 postures. Results apply to the given simulated launch distribution.

## Provenance

See reference.txt for model and checkpoint sources, revisions and checksums. The MIT notices in LICENSE-model.txt, LICENSE-SpaceR.txt and LICENSE-Dreamer.txt accompany the assets and code. The optional policy.npz is excluded from distribution. When present its hash is checked in verify.py. The supplied model files are local adaptations. The repository revision in the report is the identifier recorded with those assets.

The report credits ChatGPT for assistance with code, execution, drafting, editing, references and figures. The numerical claims are tied to the archived logs. The individual course rules, the exact version of the original lecture slides and the ROS installation on the laboratory machine were not independently available.

## Division of work

The research question arose from the student's badminton experience and MANIP practical. The student directed the comparison of ready postures, requested the additional tests and reviewed earlier report versions. ChatGPT drafted and revised the English extension, helped design the analyses, produced and ran Python code, checked results against the supplied archives and publications, and built the LaTeX layout and visualisations. The figures use archived lab data, analytic calculations, rendered robot poses and simulated puck trajectories. No physical air hockey trial was conducted. External models, agent code and literature results are credited separately.
