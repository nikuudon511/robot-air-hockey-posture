# Robot air hockey · Does ready posture change the return?

[![SpaceR self-play in MuJoCo](media/rally.gif)](reproduction/video/SpaceR_Forward_40mm.mp4)

[日本語](README.ja.md) · *SpaceR self-play. The return rates below come from a separate single-arm experiment.*

**Ryosei Furumai** · Centrale Nantes · Python / MuJoCo

My badminton coach taught me to keep my elbow forward while waiting for a drive. Can a robot benefit from a similar adjustment even when its mallet starts at exactly the same point?

[Read the report](reproduction/MANIP_Furumai.pdf) · [Watch the matched serve](reproduction/video/Matched_Serve_34.mp4) · [Reproduction guide](reproduction/README.md) · [Browse results](reproduction/results)

![Same launch, two joint configurations. Only the second arm returns the puck.](media/serve34.gif)

*Serve 34 from set A. Both arms make contact. Playback slows around impact. This example was selected from serves that changed outcome.*

## What changed?

I fixed the initial mallet position and varied the starting joint configuration using inverse kinematics. The orange marker tracks the elbow. The wrist compensates as the elbow moves forward.

![Side views at 0, 40, 200 and 360 mm of elbow displacement](media/postures.png)

The experiment used **600 distinct simulated serves**. Repeating each launch at 22 postures in A and 11 in B produced 9,900 trials. A return required the puck to cross the centre line within 1.6 seconds of launch after contact.

| Matched launches | Baseline | Elbow +40 mm | Gain in percentage points (95% CI) |
|---|---:|---:|---:|
| A · 300 | 261 (87.0%) | 277 (92.3%) | +5.33 [1.38, 9.01] |
| B · 300 | 261 (87.0%) | 283 (94.3%) | +7.33 [2.89, 11.43] |

[Paired comparisons](reproduction/results/paired_statistics.csv) · [First contacts](reproduction/results/gained_contacts.csv) · [Posture sweep](reproduction/results/posture.csv)

## Why did a forward swing affect sideways correction?

The controller scales **all joint commands** together when one joint exceeds its speed budget. At swing onset, joint 2 triggered scaling on 289 of 300 launches at baseline and 90 at +40 mm in set A. A less demanding posture left more time for lateral correction.

Applying the baseline slowdown as an extra cap to the +40 mm arm brought the total back to **261 returns**. Two individual outcomes differed from baseline. The cap affected both forward timing and lateral motion, so the test cannot isolate either effect alone. Advancing the elbow far enough introduced a new bottleneck at joint 1.

## Run one matched pair

From the repository root with Python 3.12 on Linux, run these commands. The demo needs no GPU, ROS installation or learned weights.

~~~bash
cd reproduction
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python quick_demo.py --physics
~~~

Expect first contact at 306 ms (baseline, failed return) and 302 ms (+40 mm, successful return). See the [guide](reproduction/README.md) for a data-only check, full sweeps and report sources.

## Scope and credits

The single-arm controller knows the initial puck state. Results apply to this launch distribution and control law. They do not establish an increase in match wins or a benefit for human athletes. The [SpaceR self-play video](reproduction/video/SpaceR_Forward_40mm.mp4) illustrates a separate experiment using a pretrained policy.

This project builds on the [Air Hockey Challenge simulator](https://github.com/AirHockeyChallenge/air_hockey_challenge) and [SpaceR](https://github.com/AndrejOrsula/drl_air_hockey). See [source revisions](reproduction/reference.txt), the [model](reproduction/LICENSE-model.txt), [SpaceR](reproduction/LICENSE-SpaceR.txt) and [Dreamer](reproduction/LICENSE-Dreamer.txt) notices, and the [division of work and AI assistance](reproduction/README.md#division-of-work).
