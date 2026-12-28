# Sources of the benchmarks

`registry/benchmarks/` holds the **launch set**: five open simulated robot-evaluation benchmarks,
one candidate pool (the Robocurve task corpus: no licence, engines that differ by task) and one
benchmark listed as an exception to the rule below (robosuite), each with the full list of its
cases (each case is one simulation to verify): **2,332 cases**.
Only names, ids, one-line descriptions and links are stored here, no benchmark code or assets; for
the Robocurve corpus only ids, names, categories and a link to each task, no task text.

## How they were chosen
The maintainers surveyed 39 open simulated benchmarks (table below) and chose six by this rule:
**unsaturated benchmarks that current models are far from solving, in active use**. The choice is
the maintainers' judgment, not the output of a formula: other surveyed benchmarks also fit the rule
in part and were not selected. The last column of the survey says, for each benchmark that is not
in the launch set, the main reasons: saturated; not updated in 2026; best reported score above 60 %;
a training suite without a standard score; no recent score found; not in the launch set for now; or
simply not selected.

**One exception: robosuite.** robosuite does not meet the rule: it has had no release in 2026, and
as a training suite it has no standard score. It is listed because it is the simulator underneath
RoboCasa and LIBERO-PRO, and because the first verified correction (robosuite Lift, robosuite pull
request 876) was made in it; not because it is an unsaturated benchmark. Its file says so in
`selection_exception`.

**Proposals to add a benchmark are welcome**: open an issue with the "Propose a benchmark"
template, or a pull request adding its file (in the shape of
[`schema/benchmark.schema.json`](schema/benchmark.schema.json), with the full case list and its
`saturation` and `activity` objects).

**Which to work on first** is a separate question: see
[Priority](README.md#priority-which-benchmark-to-suggest-first).

## The launch set

| Benchmark | Id | Year | Engine (physics) | Licence | Cases | Best reported score | Case list source |
|---|---|---|---|---|---|---|---|
| [BEHAVIOR-1K (OmniGibson) incl. BEHAVIOR Challenge](https://behavior.stanford.edu/) | `behavior-1k` | 2022 | PhysX 5 (Omniverse/Isaac Sim; incl. particles/cloth/fluids) | MIT | 1,016 | q_score 0.260 / task SR 12.4% (hidden test) - Robot Learning Collective, BEHAVIOR Challenge 2025; best task SR 14.4% (Comet, NVIDIA Researc… ([source](https://github.com/StanfordVL/BEHAVIOR-1K/tree/main/docs/challenge_submissions)) | https://github.com/StanfordVL/BEHAVIOR-1K/tree/main/bddl3/bddl/activity_definitions (one dir per activity) + docs/challenge/task_data.json (2026, 100) + docs/c… |
| [RoboDojo (simulation track)](https://robodojo-benchmark.com/) | `robodojo` | 2026 | PhysX 5 (Isaac Sim) | MIT | 42 | 14.88% SR (score 20.23) - X G0.5, RoboDojo sim leaderboard snapshot 2026-08-04; later claims up to 22.5% (GPT-6 Astra) / 35.67% (RoboDawn,… ([source](https://arxiv.org/abs/2608.09892)) | https://robodojo-benchmark.com/doc/sim-tasks/ (42 tasks by capability dimension) mapped to https://github.com/RoboDojo-Benchmark/RoboDojo/tree/main/task/RoboDo… |
| [Isaac Lab-Arena (built-in evaluation environments)](https://isaac-sim.github.io/IsaacLab-Arena/) | `isaac-lab-arena` | 2025 | PhysX 5 (Isaac Sim) and Newton (MuJoCo Warp) for deformable… | Apache-2.0 | 121 | 38.6% avg SR over 67 kitchen_bench tasks - pi0.5 (pi05_droid_jointpos), Oct-Dec 2026 ([source](https://github.com/isaac-sim/IsaacLab-Arena/blob/main/docs/pages/example_workflows/kitchen_bench_catalog.rst)) | https://github.com/isaac-sim/IsaacLab-Arena/tree/main/isaaclab_arena_environments (kitchen_bench/*.yaml, robolab/tasks/*.yaml) + docs/pages/example_workflows/p… |
| [RoboCasa / RoboCasa365](https://robocasa.ai/) | `robocasa` | 2024 | MuJoCo | MIT | 365 | 57.4% overall on Target50, Xiaomi-Robotics-1, 2026 (official RoboCasa365 leaderboard as quoted) ([source](https://arxiv.org/pdf/2611.01112)) | https://github.com/robocasa/robocasa/blob/main/docs/composite_tasks/task_attributes.json (365 tasks) + robocasa/utils/dataset_registry.py TARGET_TASKS |
| [LIBERO-PRO](https://github.com/Zxy-MLlab/LIBERO-PRO) | `libero-pro` | 2025 | MuJoCo | MIT | 200 | pi0.5 macro-average 53.35% across LIBERO-PRO perturbations (cited 2026); position/task perturbations collapse to ~0-0.38 (pi0.5 0.38 on lib… ([source](https://arxiv.org/pdf/2609.25558)) | https://github.com/Zxy-MLlab/LIBERO-PRO/blob/main/libero/libero/benchmark/libero_suite_task_map.py (suites <base>_{object,swap,lan,task,env}); README 'Five Cor… |
| [Robocurve Benchmarking Program tasks](https://tasks.robocurve.org) | `robocurve-tasks` | 2026 | mostly PhysX 5 (Isaac Sim); a few MuJoCo; some undetected | NOASSERTION (no LICENSE file in the repo; inspect-robots harness is MIT) | 569 | mean 0.053 rubric score over 537 tasks with a Dream-1 score (532 scored 0.0) - Dream-1, task.json 'scores', Nov 2026 ([source](https://github.com/robocurve/benchmark-tasks/tree/main/tasks)) | https://github.com/robocurve/benchmark-tasks/tree/main/tasks (*/task.json at commit of 2026-11-30) |
| [robosuite (standard manipulation environments)](https://robosuite.ai/) | `robosuite` | 2020 | MuJoCo | MIT | 19 | n/a: a training suite without a standard score (listed as an exception, see above) | https://github.com/ARISE-Initiative/robosuite/tree/v1.5.2/robosuite/environments/manipulation (every registered environment class) |

- **No LICENSE file:** robocurve-tasks (the task corpus; its Inspect Robots harness is MIT). Its
  task text is therefore not copied: each case links to its task folder.
- The five benchmarks and robosuite run on open physics engines (PhysX 5 through Isaac Sim,
  OmniGibson or Isaac Lab; MuJoCo through robosuite). The Robocurve tasks mostly import Isaac Sim / Isaac Lab (PhysX 5),
  two import MuJoCo, and for 84 the engine could not be determined from their code. On the site, a closed engine would be marked "engine closed: corrections can
  only go to the benchmark's own code".
- **Which can be run today** depends on the frameworks' simulator adapters: the site's benchmark
  pages say, per framework, whether an adapter serves the benchmark's simulator.
- **The first run.** The Physicist–Judge Loop was developed on robosuite Lift. That run is an
  ordinary progress record, [`progress/robosuite/lift.json`](progress/robosuite/lift.json), and
  counts like any other.

## How the case lists were produced
For each benchmark, a small builder script parsed the benchmark's task registry from a shallow,
blob-less clone of its repository (environment class definitions, task config files, registered
gym ids, BDDL problem files, task tables in the docs), without importing or running any benchmark
code, and wrote the JSON; a validator checked ids, counts and fields. The builders depend on the
clones (about 730 MB) and are not part of this repository; the `case_list_source` of each file says
exactly what was parsed, so a list can be rebuilt or checked by hand. Each file's `saturation`
object (`status`, `best_reported`, `source`, `note`) records the best reported score found for its
standard protocol, with the source. Dates: collected 2026-12-14.

## The survey: all 39 candidates

Bold: in the launch set (robosuite as an exception). "Last update": the latest release or push date found on the benchmark's
repository. Scores are as reported by their sources, under each benchmark's own protocol, and are
not comparable across benchmarks.

| Benchmark | Year | Simulator | Engine | Cases | Best reported score | Last update | Not in the launch set because |
|---|---|---|---|---|---|---|---|
| [ARNOLD](https://arnold-benchmark.github.io) | 2023 | NVIDIA Isaac Sim 2022.1 | PhysX 5 (incl. PhysX particle fluids for water… | 8 | 43.36% avg success (Test split), 4.10% Novel State - PerAct with state supervision, ICCV 2023 ([source](https://ar5iv.labs.arxiv.org/html/2304.04321)) | 2024-04 | not updated in 2026 |
| **[BEHAVIOR-1K (OmniGibson) incl. BEHAVIOR Challenge](https://behavior.stanford.edu/)** | 2022 | OmniGibson (on NVIDIA Isaac Sim) | PhysX 5 (Omniverse/Isaac Sim; incl. particles/c… | 1,016 | q_score 0.260 / task SR 12.4% (hidden test) - Robot Learning Collective, BEHAVIOR Challenge 2025; best task S… ([source](https://github.com/StanfordVL/BEHAVIOR-1K/tree/main/docs/challenge_submissions)) | 2026-12-14 | in the launch set |
| [BiGym](https://chernyadev.github.io/bigym/) | 2024 | BiGym (MuJoCo + dm_control/mojo wrapper… | MuJoCo | 40 | CQN-AS (NeurIPS 2025) beats ACT on most tasks but 'still struggles to achieve meaningful success rate on some… ([source](https://arxiv.org/abs/2411.12155)) | 2026-05-06 | not selected |
| [THE COLOSSEUM](https://robot-colosseum.github.io/) | 2024 | PyRep / CoppeliaSim 4.1 | CoppeliaSim 4.1 (Bullet 2.78 default; ODE/Vorte… | 20 | Success degrades 30-50% per perturbation factor and >=75% under combined perturbations for SOTA policies (RVT… ([source](https://arxiv.org/abs/2402.08191)) | 2025-03-02 | not updated in 2026 |
| [DexArt](https://www.chenbao.tech/dexart/) | 2023 | SAPIEN 2.2.1 | PhysX 4 (via SAPIEN 2) | 4 | ~69% average success over the 4 tasks (aggregator SOTA; method not named), bucket 67.7% ([source](https://www.wizwand.com/dataset/dexart)) | 2026-05-10 | best score above 60 % |
| [DexMimicGen](https://dexmimicgen.github.io/) | 2024 | robosuite | MuJoCo | 12 | 66.5% avg over 9 DexMG tasks at 100 demos/task, GR00T-N1-2B, 2025 (DP 56.1%) ([source](https://arxiv.org/pdf/2503.14734)) | 2025-12-06 | not updated in 2026; best score above 60 % |
| [Franka Kitchen (Gymnasium-Robotics FrankaKitchen-v1 / D4RL kitchen)](https://robotics.farama.org/envs/franka_kitchen/) | 2019 | Gymnasium-Robotics MuJoCo env (D4RL leg… | MuJoCo | 10 | D4RL normalized score: kitchen-complete 84.0, kitchen-mixed 62.6 (Diffusion-QL, as reported in 2025 tables) ([source](https://arxiv.org/pdf/2506.07822)) | 2026-12 | best score above 60 % (D4RL normalized 84.0) |
| [FurnitureBench (FurnitureSim)](https://clvrai.com/furniture-bench/) | 2023 | FurnitureSim (Isaac Gym Preview) | PhysX (Isaac Gym) | 9 | one_leg low 0.98 (ResiP, 2024) / 0.95 residual PPO, lamp low 0.98, round_table low 0.93 (IN-RIL table, 2025);… ([source](https://arxiv.org/abs/2505.10442)) | 2024-11 | not updated in 2026; best score above 60 % (0.98 on low randomness) |
| [GemBench](https://www.di.ens.fr/willow/research/gembench/) | 2024 | PyRep / CoppeliaSim 4.1 | CoppeliaSim 4.1 (Bullet 2.78 default; ODE/Vorte… | 92 | 3D-LOTUS++ avg 48.0% (L1 68.7 / L2 64.5 / L3 41.5 / L4 17.4); 3D-LOTUS L1 94.3% (ICRA 2025) ([source](https://hyper.ai/de/sota/tasks/robot-manipulation-generalization/benchmark/robot-manipulation-generalization-on-gembench)) | 2026-05-26 | not selected |
| [gym-aloha (ALOHA sim)](https://github.com/huggingface/gym-aloha) | 2023 | dm_control (MuJoCo) via gym-aloha | MuJoCo | 2 | TransferCube 87.6% (LeRobot ACT checkpoint, 500 episodes); Insertion ~50% target per ACT README ([source](https://huggingface.co/lerobot/act_aloha_sim_transfer_cube_human)) | 2026-10 | best score above 60 % |
| [gym-pusht (Push-T)](https://github.com/huggingface/gym-pusht) | 2023 | pymunk + pygame (2D) | pymunk (Chipmunk2D) | 1 | 93% max success / 88% avg last-5 checkpoints, Diffusion Policy (2026-05 board; flow/drifting policies 92%) ([source](https://sota2.com/research/sota/robotics-manipulation-on-pusht-2d-image-based)) | 2026-10 | best score above 60 % |
| [gym-xarm (simxarm)](https://github.com/huggingface/gym-xarm) | 2024 | MuJoCo via gymnasium-robotics MujocoRob… | MuJoCo | 1 | n/a ([source](https://github.com/huggingface/gym-xarm)) | 2026-09 | training suite, no standard score |
| [Habitat rearrangement (HAB / Habitat 3.0)](https://aihabitat.org/habitat3/) | 2021 | Habitat-Sim | Bullet (via Habitat-Sim) | 16 | No current headline score found; original HAB (2021): monolithic RL 'abysmal' on long-horizon tasks, sense-pl… ([source](https://papers.neurips.cc/paper_files/paper/2021/file/021bbc7ee20b71134d53e20206bd6feb-Paper.pdf)) | 2026-05 | no recent score found |
| [HumanoidBench](https://humanoid-bench.github.io/) | 2024 | HumanoidBench (dm_control/Gymnasium on… | MuJoCo | 82 | n/a - per-task returns vs per-task success thresholds; FastTD3 (2025) 'solves a range of HumanoidBench tasks'… ([source](https://arxiv.org/abs/2505.22642)) | 2025-09-17 | not updated in 2026; training suite, no standard score |
| **[Isaac Lab-Arena (built-in evaluation environments)](https://isaac-sim.github.io/IsaacLab-Arena/)** | 2025 | Isaac Lab-Arena on Isaac Lab 3.0 / Isaa… | PhysX 5 (Isaac Sim) and Newton (MuJoCo Warp) fo… | 121 | 38.6% avg SR over 67 kitchen_bench tasks - pi0.5 (pi05_droid_jointpos), Oct-Dec 2026 ([source](https://github.com/isaac-sim/IsaacLab-Arena/blob/main/docs/pages/example_workflows/kitchen_bench_catalog.rst)) | 2026-12-14 | in the launch set |
| [Isaac Lab (built-in task environments)](https://isaac-sim.github.io/IsaacLab/) | 2023 | Isaac Lab (on Isaac Sim 6.2 / kit-less… | PhysX 5 (Isaac Sim / OVPhysX) and Newton (MuJoC… | 171 | n/a - RL training suite; papers report per-task return curves (e.g. FastTD3 2025 on 6 Isaac Lab tasks) ([source](https://arxiv.org/abs/2505.22642)) | 2026-10-20 | training suite, no standard score |
| [LIBERO-Plus](https://sylvestf.github.io/LIBERO-plus/) | 2025 | robosuite 1.4.0 (pinned in LIBERO requi… | MuJoCo | 10,030 | 79.5% total over 10,030 perturbed tasks, OpenVLA-OFT+ (fine-tuned on LIBERO-Plus data), 2025/2026 (CVPR 2026)… ([source](https://arxiv.org/html/2510.13626v3)) | 2026-01-21 | best score above 60 % |
| **[LIBERO-PRO](https://github.com/Zxy-MLlab/LIBERO-PRO)** | 2025 | robosuite 1.4.0 (pinned in LIBERO requi… | MuJoCo | 200 | pi0.5 macro-average 53.35% across LIBERO-PRO perturbations (cited 2026); position/task perturbations collapse… ([source](https://arxiv.org/pdf/2609.25558)) | 2026-07-17 | in the launch set |
| [ManiSkill-HAB (MS-HAB)](https://arth-shukla.github.io/mshab/) | 2024 | ManiSkill3 (SAPIEN 3) | PhysX 5 (GPU, via SAPIEN 3) | 11 | Baselines cannot solve the full long-horizon tasks; subtask pick ~15-17% (TidyHouse/PrepareGroceries), SetTab… ([source](https://arxiv.org/abs/2412.13211)) | 2026-05-09 | not selected |
| [ManiSkill3](https://www.maniskill.ai/) | 2024 | ManiSkill3 (SAPIEN 3) | PhysX 5 (GPU, via SAPIEN 3) | 68 | n/a - per-task RL/IL baselines only (e.g. 7-task PPO study, 2025) ([source](https://arxiv.org/abs/2410.00425)) | 2026-08-04 | training suite, no standard score |
| [Meta-World / Meta-World+](https://metaworld.farama.org/) | 2019 | Meta-World (Gymnasium + MuJoCo python b… | MuJoCo | 50 | ~80% avg success: Evo-1 VLA 80.6% (2025); TOPPO 79.3 IQM success on MT50 (2026-05) ([source](https://arxiv.org/abs/2511.04555)) | 2026-11-30 | best score above 60 % |
| [MimicGen (CoRL 2023 task variants)](https://mimicgen.github.io/) | 2023 | robosuite | MuJoCo | 28 | 39.3% Three Piece Assembly / 25.3% Stack Three success, FGO, 2026 (sota2 MimicGen board) ([source](https://sota2.com/research/sota/visuomotor-control-on-mimicgen)) | 2026-10-21 | not selected |
| [MuJoCo Playground](https://playground.mujoco.org/) | 2025 | MuJoCo Playground (MJX/JAX for rss2025… | MuJoCo (MJX / MuJoCo Warp) | 63 | n/a - RL training/sim-to-real suite; papers report returns (e.g. FastTD3 2025 on 4 Playground humanoid tasks) ([source](https://arxiv.org/abs/2505.22642)) | 2026-11-23 | training suite, no standard score |
| [RLBench (incl. RLBench-18 PerAct subset)](https://sites.google.com/view/rlbench) | 2019 | PyRep / CoppeliaSim 4.1 | CoppeliaSim 4.1 (Bullet 2.78 default; ODE/Vorte… | 109 | 86.8% avg success on RLBench-18 (249 variations) - SAM2Act (ICML 2025) ([source](https://arxiv.org/abs/2501.18564)) | 2025-01-25 | not updated in 2026; best score above 60 % |
| [RoboCasa GR-1 Tabletop Tasks](https://github.com/robocasa/robocasa-gr1-tabletop-tasks) | 2025 | robosuite (RoboCasa fork) | MuJoCo | 24 | 54.6% avg over 24 tasks, TwinBrainVLA + Qwen3-VL, 2026 (GR00T N1.5 48.2%, N1.6 47.6%) ([source](https://arxiv.org/html/2601.14133v2)) | 2025-08-09 | not updated in 2026 |
| **[RoboCasa / RoboCasa365](https://robocasa.ai/)** | 2024 | robosuite (v1.5) | MuJoCo | 365 | 57.4% overall on Target50, Xiaomi-Robotics-1, 2026 (official RoboCasa365 leaderboard as quoted) ([source](https://arxiv.org/pdf/2611.01112)) | 2026-12-03 | in the launch set |
| **[Robocurve Benchmarking Program tasks](https://tasks.robocurve.org)** | 2026 | per-task scenes, mostly Isaac Sim/Isaac… | mostly PhysX 5 (Isaac Sim); a few MuJoCo; some… | 569 | mean 0.053 rubric score over 537 tasks with a Dream-1 score (532 scored 0.0) - Dream-1, task.json 'scores', N… ([source](https://github.com/robocurve/benchmark-tasks/tree/main/tasks)) | 2026-11-30 | in the launch set |
| **[RoboDojo (simulation track)](https://robodojo-benchmark.com/)** | 2026 | Isaac Sim 5.1 / Isaac Lab 2.3 (RoboDojo… | PhysX 5 (Isaac Sim) | 42 | 14.88% SR (score 20.23) - X G0.5, RoboDojo sim leaderboard snapshot 2026-08-04; later claims up to 22.5% (GPT… ([source](https://arxiv.org/abs/2608.09892)) | 2026-12-13 | in the launch set |
| [RoboLab (RoboLab-120)](https://github.com/NVlabs/RoboLab) | 2026 | Isaac Lab 2.2-3.0 / Isaac Sim 5.0-6.0 | PhysX 5 (Isaac Sim) | 120 | 89.2% SR on RoboLab-120 - silos-0 (agentic LM), leaderboard Dec 2026; best VLA TG-WGI-RSI 61.0%; GR00T N1.7 8… ([source](https://research.nvidia.com/labs/srl/projects/robolab/leaderboard.html)) | 2026-12-11 | best score above 60 % |
| [robomimic (v0.1 simulated tasks)](https://robomimic.github.io/) | 2021 | robosuite | MuJoCo | 5 | Diffusion Policy (PH, max/avg): Lift 1.00/1.00, Can 1.00/1.00, Transport 1.00/0.84, Tool Hang 1.00/0.87; 2026… ([source](https://arxiv.org/pdf/2303.04137)) | 2025-06-27 | not updated in 2026; best score above 60 % |
| [RoboMME](https://github.com/RoboMME/robomme_benchmark) | 2026 | ManiSkill3 (SAPIEN 3) | PhysX 5 (via SAPIEN 3) | 16 | 92.9% success (743/800 episodes) - ReflexMem (2026, protocol unverified); paper best 44.5% (FrameSamp+Modul),… ([source](https://arxiv.org/abs/2611.38435)) | 2026-12-14 | best score above 60 % |
| **[robosuite (standard manipulation environments)](https://robosuite.ai/)** | 2020 | robosuite | MuJoCo | 19 | n/a ([source](https://robosuite.ai/)) | 2025-12-24 | in the launch set as an exception (see "One exception"): not updated in 2026; training suite, no standard score |
| [RoboTwin 2.0](https://robotwin-platform.github.io/) | 2025 | SAPIEN 3.0.0b1 | PhysX 5 (via SAPIEN 3) | 50 | 94.3% avg (94.6 clean / 94.0 randomized) over 50 tasks - Riemann-1.0 (2026, self-reported, with randomized-sc… ([source](https://arxiv.org/abs/2608.27033)) | 2026-12-01 | best score above 60 % |
| [RoboVerse (MetaSim) 1.0](https://roboverse.wiki/) | 2025 | MetaSim (RoboVerse) – handlers for MuJo… | MuJoCo and PhysX 5 (Isaac Sim 6) are the gated… | 53 | learned policy: OpenVLA-7b 0.000 on tabletop-mujoco (provisional, 2026-11-27); scripted privileged baseline 0… ([source](https://github.com/RoboVerseOrg/RoboVerse/blob/main/docs/source/dataset_benchmark/benchmark/leaderboard.md)) | 2026-11-28 | not selected |
| [SimplerEnv](https://simpler-env.github.io/) | 2024 | ManiSkill2_real2sim (SAPIEN 2) | PhysX 4 (via SAPIEN 2.x) | 25 | Google Robot 85.5% visual matching / 74.7% variant aggregation; WidowX 79.2% avg success - Xiaomi-Robotics-0… ([source](https://arxiv.org/html/2602.12684v1)) | 2026-09-30 | best score above 60 % |
| [VIMA-Bench](https://vimalabs.github.io) | 2022 | Ravens-style PyBullet tabletop | Bullet (PyBullet) | 17 | L1 85.5 / L2 85.0 avg success - CAICL (2026); L4 novel-task ~48.8 (aggregator) ([source](https://arxiv.org/abs/2603.15134)) | 2023-09 | not updated in 2026; best score above 60 % (L1 85.5) |
| [VLABench](https://vlabench.github.io/) | 2024 | VLABench (dm_control / MuJoCo) | MuJoCo | 96 | 51.2% Track 1 (in-distribution, 10 primitive tasks) - pi0-FAST fine-tuned (delta chunk), 2025; pi0.5 40.6% ([source](https://github.com/OpenMOSS/VLABench)) | 2025-11-11 | not in the launch set for now |
| [CALVIN](http://calvin.cs.uni-freiburg.de/) | 2021 | calvin_env (PyBullet) | Bullet (PyBullet) | 34 | 4.75 avg len ABC->D and 4.80 ABCD->D, Xiaomi-Robotics-0, 2026 ([source](https://arxiv.org/html/2602.12684v1)) | 2025-09-08 | saturated; not updated in 2026 |
| [LIBERO](https://libero-project.github.io/) | 2023 | robosuite 1.4.0 (pinned in LIBERO requi… | MuJoCo | 130 | 98.7% avg success over the 4 standard suites (Spatial 98.8, Object 100.0, Goal 98.8, Long 97.2), Xiaomi-Robot… ([source](https://arxiv.org/html/2602.12684v1)) | 2025-03-15 | saturated; not updated in 2026 |

## Removed as saturated

Rule: top current models reach roughly >=95% of the maximum on the benchmark's standard protocol (e.g. average success >=95%, CALVIN average chain length >=4.75 of 5), so it no longer separates models. They are listed in [`removed.json`](removed.json), and the site shows them under "Removed as saturated".

| Benchmark | Cases | Best reported | Source | Harder derivative still in the set |
|---|---|---|---|---|
| CALVIN (`calvin`) | 34 | 4.75 avg len ABC->D and 4.80 ABCD->D, Xiaomi-Robotics-0, 2026 | https://arxiv.org/html/2602.12684v1 | none in the set |
| LIBERO (`libero`) | 130 | 98.7% avg success over the 4 standard suites (Spatial 98.8, Object 100.0, Goal 98.8, Long 97.2), Xiaomi-Robotics-0, 2026; AgiBot GO-2 98.5% (2026), MolmoAct2-Think 98.1% (2026) | https://arxiv.org/html/2602.12684v1 | `libero-pro` - not_saturated (pi0.5 macro-average 53.35% across LIBERO-PRO perturbations (cited 2026); position/task perturbations collapse to ~0-0.38 (pi0.5 0.38 on libero-goal position), https://arxiv.org/pdf/2609.25558); `libero-plus` - not_saturated (79.5% total over 10,030 perturbed tasks, OpenVLA-OFT+ (fine-tuned on LIBERO-Plus data), 2025/2026 (CVPR 2026); best off-the-shelf OpenVLA-OFT 69.6%, https://arxiv.org/html/2510.13626v3) |

Notes: **calvin**: Exactly at the >=4.75 threshold on the hardest standard split (borderline). An aggregator lists VAMPO (2026-03) at 97% task-1 success and an implausible 6.73 avg length (https://sota2.com/research/sota/long-horizon-robot-manipulation-on-calvin-abc-d-long-horizon) - unverified. **libero**: All four standard suites incl. LIBERO-Long are >=97%; LIBERO-90 is rarely reported for current VLAs, so no standard harder split remains. Roundup: https://www.roboticscenter.ai/rc-index/2026/evaluation

## Not surveyed as candidates (excluded before the survey)

| Candidate | Decision | Reason |
|---|---|---|
| Kinetix (FLAIROx) | excluded (borderline) | Jax2D abstract 2D rigid-body sandbox, not a robot model. Note: Physical Intelligence's real-time-chunking paper (NeurIPS 2025, https://arxiv.org/abs/2506.07339) used 12 Kinetix levels for policy eval - add back if 2D physics is in scope. |
| SPOC / CHORES (AI2-THOR) | excluded | Grasping is a discrete `PickupObject` action (spoc `environment/stretch_controller.py`), so no contact physics to verify; navigation-centric; repo inactive since 2024-10. |
| ManipulaTHOR (AI2-THOR) | excluded | Attach-style grasp abstraction (2021), no current use found. |
| Genesis-based suites | excluded | Genesis is an engine, not a benchmark. Open Genesis benchmarks found (HARP-Bench, CoRL 2026, https://github.com/UMass-Embodied-AGI/harp; DexSuite, https://arxiv.org/abs/2610.37799) are too new to show adoption. |
| ManiSkill2 (legacy) | excluded (dead / superseded) | Repo archived into ManiSkill3; its physics survives only in SimplerEnv's ManiSkill2_real2sim fork (covered by `simplerenv`). |
| RoboArena | excluded (not sim) | Distributed real-world DROID evaluation. |
| Open X-Embodiment / OpenVLA / Octo / pi0 / GR00T "sim eval suites" | not separate benchmarks | They evaluate on benchmarks listed here; recorded in `used_by` (pi0/pi0.5: LIBERO, ALOHA sim; GR00T N1.7: LIBERO, SimplerEnv, RoboCasa, RoboCasa-GR1, RoboLab; OpenVLA/-OFT: LIBERO; Octo/RT-1-X: SimplerEnv). |
| D4RL kitchen | merged | Same FrankaKitchen scenes; folded into `franka-kitchen`. |
| RoboCasa v0.2 (100 tasks), RoboTwin 1.0, BEHAVIOR-100 (iGibson) | superseded | Replaced by RoboCasa365, RoboTwin 2.0, BEHAVIOR-1K. |
| robomimic MoMaRT (iGibson), robomimic real tasks, FurnitureBench real | excluded | Dead simulator / not simulation. |
| RoboCerebra | not built | Long-horizon tasks on LIBERO scenes (same robosuite/MuJoCo engine); task list lives only in the Hugging Face dataset, not the repo. In LeRobot's env configs. |
| Robocurve (company, YC S26 PBC; https://www.ycombinator.com/companies/robocurve) | partly included | Its only simulated eval is the task corpus https://github.com/robocurve/benchmark-tasks -> `robocurve-tasks` (569 submitted tasks, mostly Isaac Sim; no licence; not yet used outside Robocurve: a candidate pool rather than an established benchmark). Excluded as real-robot only: WorldEvals catalog https://github.com/robocurve/worldevals (StationeryBench, RoboDojo-RC Tier 1 = 6 RoboDojo real-world tasks https://github.com/robocurve/robodojo-rc, RoboHarm, DataCenterBench), ClapboardBench. Inspect Robots (https://github.com/robocurve/inspect-robots, MIT) is a harness with an Isaac Lab plugin, not a benchmark. "RoboCurve" spelling variants found nothing else. |
| RoboDojo real-world track (18 tasks) | excluded (not sim) | Only the 42-task Isaac Sim track is in `robodojo`. |
| LIBERO-Pro2.0, RMBench, LW-BenchHub, X2Real, mjlab, Genie Sim 3.0 | not checked | Found late or too new; candidates for a second pass. |
