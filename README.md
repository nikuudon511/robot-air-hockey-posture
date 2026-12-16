# Robot air hockey · Does ready posture change the return?

[![Two SpaceR agents playing air hockey in MuJoCo](media/rally.gif)](reproduction/video/SpaceR_Forward_40mm.mp4)

[日本語](README.ja.md) · [Read the 14-page report](reproduction/MANIP_Furumai.pdf) · [Reproduce the study](reproduction/README.md) · [Inspect set C](reproduction/results/set_c)

*The rally shows SpaceR self-play. The results below come from a separate single-arm experiment with a fixed controller.*

**Ryosei Furumai** · Centrale Nantes · Python / MuJoCo / Robot kinematics

My badminton coach taught me to keep my elbow forward while waiting for a drive. Could a robot return more pucks by changing its ready posture while keeping the mallet in exactly the same place?

**The arm returned 295 of 300 serves, up from 263.** On all 32 serves that improved, the original posture had already made contact. The difference was what happened after the touch.

## Choosing a posture before testing it

![Five arm configurations with the same initial mallet position and elbow offsets of 0, 40, 106, 200 and 360 mm](media/ready-poses.png)

I used inverse kinematics to vary the elbow position while keeping the mallet level at the same point. For each of 397 starting configurations, I used the Jacobian to estimate the joint speeds needed to move sideways and to swing forward while correcting sideways. I chose **+106 mm** because it minimised the larger of the two demands relative to joint limits.

Earlier [sweeps A and B](reproduction/results/posture.csv) informed that rule. I then tested the [planned comparison](reproduction/results/set_c/design.txt) on 300 new, matched launches in set C. A return required contact and a crossing of the centre line towards the opponent within 1.6 s of launch.

| Set C | Baseline | Elbow +106 mm |
|---|---:|---:|
| Returns | 263/300 (87.7%) | 295/300 (98.3%) |
| Mean time under joint-rate scaling | 128.85 ms | 12.95 ms |
| Mean lateral gap at first contact¹ | 10.95 mm | 6.26 mm |
| Mean absolute contact angle¹ | 8.41° | 4.64° |

¹ On the [298 serves with contact in both postures](reproduction/results/set_c/contact_angles.csv). The angle is measured between the forward axis and the line from mallet centre to puck centre. The two baseline misses became contacts but still failed to cross the centre line.

The paired gain was **10.67 percentage points** (conservative 95% CI 5.57–15.33), with 32 gains and zero losses. The screen predicted a useful posture. A separate +200 mm comparison returned 297 pucks, so +106 mm did not maximise the observed count.

## Why did a forward swing affect sideways correction?

At the starting pose, joint 2 contributes no sideways velocity. Yet a forward swing can push it past its speed threshold. The controller then slows **every joint** by the same factor, leaving less time to correct a sideways error.

![Serve 3 in set C. Baseline, selected posture, and selected posture with the baseline slowdown imposed](media/serve3-contact.png)

On serve 3, the selected posture met the puck 9 ms earlier and reduced the lateral gap by 19.75 mm. When I [imposed the baseline slowdown](reproduction/results/set_c/cap.csv) on the new posture, the return failed again. Across the 300 launches the cap removed all 32 gains. It changed both timing and alignment, so their individual contributions remain open.

### Would more room to accelerate help?

In [exploratory replays](reproduction/results/set_c/mallet_starts.csv), starting the mallet 40 mm farther back reduced returns from 295 to 250. Mean forward speed at contact rounded to 0.984 m/s in both cases, already close to the 1 m/s command limit. Starting the stroke 40 ms earlier brought the total to 279. A longer approach might help with a higher speed command if the arm is still accelerating at contact.

## Run the comparison

From the repository root on Linux with Python 3.12, run the following. The single-arm experiment runs on CPU without ROS or learned weights.

~~~bash
cd reproduction
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python check_set_c.py
python set_c.py
~~~

The first script checks the archived data. The second selects 106 mm and replays serve 3. Expect first contact at 282, 273 and 282 ms, with a successful return only in the middle condition. Run `python set_c.py --full` for all set C comparisons. The [guide](reproduction/README.md) also covers LaTeX, A/B and video reproduction.

[![Earlier experiment, serve 34 in set A, baseline and +40 mm](media/serve34.gif)](reproduction/video/Matched_Serve_34.mp4)

*Earlier example from set A, baseline vs +40 mm. Both arms touch the puck. Playback slows around contact.*

## Scope and credits

The controller knows the initial puck state. These are simulated single returns. Match wins, hardware performance and human technique remain untested. A next step for physical AI would be to give a learned policy the estimated joint speeds for each candidate shot and measure recovery on the next puck.

Built on the [Air Hockey Challenge simulator](https://github.com/AirHockeyChallenge/air_hockey_challenge) and [SpaceR](https://github.com/AndrejOrsula/drl_air_hockey). See [source revisions](reproduction/reference.txt), the [model](reproduction/LICENSE-model.txt), [SpaceR](reproduction/LICENSE-SpaceR.txt) and [Dreamer](reproduction/LICENSE-Dreamer.txt) notices, and the [division of work and AI assistance](reproduction/README.md#division-of-work).
