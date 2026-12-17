"""Compile replay and fixed-state tests for fix.md. No stepping or timing."""
from pathlib import Path
import json
here=Path(__file__).resolve().parent
results=json.loads((here/'metrics.json').read_text())
def row(*args):print('| '+' | '.join(str(k) for k in args)+' |')
def cols(*args):row(*args);row(*(['---']+['---:']*(len(args)-1)))
replays=['as_is','fixed0','base1','fixed1','base2','fixed2']
cols('Replay','Peak U₅','U₅ > limit, steps','Peak abs E₅','Peak rate J5','Peak rate all','Steps over rate, summed','Peak abs air₅')
for name in replays:
    s=results[name]
    assert s['gt12_steps_pre5']==s['gt12_steps5']
    row(name,round(s['peak_abs_U'][4],4),s['gt12_steps5'],round(s['peak_abs_desired'][4],5),round(s['max_rate'][4],4),round(max(s['max_rate']),4),sum(s['rate_gt1000_steps']),f"{s['peak_air5']:.5g}")
print()
cols('Replay','First touch s','Gap at 3.5 s, mm','Final hinge','Max hinge','Final latch','Reward','Peak J6 speed','Peak J7 speed')
for name in replays:
    s=results[name]; a=s['metrics']
    row(name,round(s['first_contact']['arm'][1],3),round(1000*s['samples']['1750']['separation'],2),
       *[round(a[k],6) for k in ['hinge_angle_rad','peak_hinge_angle_rad','latch_angle_rad','final_reward']],*[round(k,3) for k in s['peak_joint_speeds'][5:]])
print()
cols('Replay','K max, J','Mechanical, J','Net work, J','Drive power, W','Contacts max','Max overlap, mm','Handle normal max, N','Iterations max')
for name in replays:
    s=results[name]; v=s['ranges']
    bounds=lambda k:' to '.join(str(round(x,2)) for x in v[k])
    row(name,round(v['kinetic_energy'][1],3),bounds('mech_energy'),round(sum(s['actuator_work']),2),bounds('actuator_power'),v['ncon'][1],round(-v['contact_dist'][0]*1000,3),round(s['handle_normal_peak'],2),v['solver_niter'][1])
print()
cols('Seed 0 change','M55','M77','Raw J5','Air J5','Replay peak abs U₅','Final hinge','Peak J7 speed')
for k,s in json.loads((here/'ablate.json').read_text()).items():
    assert not s['warnings']
    row(k,round(s['M55'],6),round(s['M77'],6),round(s['raw'],5),round(s['air'],7),round(s['peak'][4],5),round(s['hinge_angle_rad'],8),round(s['speed'][6],4))
