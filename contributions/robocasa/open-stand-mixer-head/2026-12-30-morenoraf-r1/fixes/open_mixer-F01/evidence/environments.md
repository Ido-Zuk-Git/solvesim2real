## Transitions of the lock (CloseStandMixerHead; head angle as share of its range; pin 1 = holds)

| step | StandMixer015 20 Hz | StandMixer009 20 Hz | StandMixer007 20 Hz | StandMixer004 20 Hz | StandMixer012 10 Hz | StandMixer012 5 Hz | StandMixer012 50 Hz | StandMixer006 20 Hz | StandMixer009 20 Hz |
|---|---|---|---|---|---|---|---|---|---|
| 1 reset, head open | 1.000 (max 1.000), pin [0], button 0.0 | 1.000 (max 1.000), pin [], button -0.0 | 1.000 (max 1.000), pin [0], button 0.0 | 1.000 (max 1.000), pin [0], button -0.11 | 1.000 (max 1.000), pin [0], button -0.083 | 1.000 (max 1.000), pin [0], button -0.083 | 1.000 (max 1.000), pin [0], button -0.083 | 1.000 (max 1.000), pin [0], button -0.147 | 1.000 (max 1.000), pin [], button -0.0 |
| 2 closed by hand | -0.000 (max 0.987), pin [1], button 0.0 | -0.002 (max 0.972), pin [], button -0.0 | -0.000 (max 0.986), pin [1], button 0.0 | -0.000 (max 0.963), pin [1], button -0.11 | -0.000 (max 0.908), pin [1], button -0.083 | -0.000 (max 0.701), pin [1], button -0.083 | -0.000 (max 0.996), pin [1], button -0.083 | -0.000 (max 0.934), pin [1], button -0.147 | -0.002 (max 0.972), pin [], button -0.0 |
| 3 let go | -0.000 (max 0.000), pin [1], button 0.0 | -0.001 (max 0.000), pin [], button -0.0 | -0.000 (max 0.000), pin [1], button 0.0 | -0.000 (max 0.000), pin [1], button -0.11 | -0.000 (max 0.000), pin [1], button -0.083 | -0.000 (max 0.000), pin [1], button -0.083 | -0.000 (max 0.000), pin [1], button -0.083 | -0.000 (max 0.000), pin [1], button -0.147 | -0.001 (max 0.000), pin [], button -0.0 |
| 4 lifted, 40 N m, button free | 0.000 (max 0.000), pin [1], button 0.0 | 1.007 (max 1.059), pin [], button -0.0 | 0.000 (max 0.000), pin [1], button 0.0 | 0.000 (max 0.000), pin [1], button -0.11 | 0.000 (max 0.000), pin [1], button -0.083 | 0.000 (max 0.000), pin [1], button -0.083 | 0.000 (max 0.000), pin [1], button -0.083 | 0.000 (max 0.000), pin [1], button -0.147 | 1.007 (max 1.059), pin [], button -0.0 |
| 5 button 5 N, no lift | -0.001 (max 0.000), pin [0], button 4.489 | 1.000 (max 1.002), pin [], button 1.014 | -0.001 (max 0.000), pin [0], button 2.675 | -0.000 (max 0.000), pin [0], button 0.527 | -0.000 (max 0.000), pin [0], button 1.445 | -0.000 (max 0.000), pin [0], button 1.452 | -0.000 (max 0.000), pin [0], button 1.457 | -0.001 (max 0.000), pin [0], button 1.067 | 1.000 (max 1.002), pin [], button 1.014 |
| 6 button 5 N and 25 N m lift | 1.002 (max 1.052), pin [0], button 4.489 | 1.004 (max 1.004), pin [], button 1.014 | 1.002 (max 1.037), pin [0], button 2.676 | 1.004 (max 1.079), pin [0], button 0.527 | 1.004 (max 1.049), pin [0], button 0.708 | 1.004 (max 1.004), pin [0], button 0.711 | 1.004 (max 1.077), pin [0], button 0.712 | 1.006 (max 1.073), pin [0], button 1.067 | 1.004 (max 1.004), pin [], button 1.014 |
| 7 recorded with the pin, restored open | 1.002 (max 1.002), pin [0], button 1.002 | 1.004 (max 1.004), pin [], button 1.0 | 1.002 (max 1.002), pin [0], button 1.001 | 1.004 (max 1.004), pin [0], button -0.097 | 1.004 (max 1.004), pin [0], button 0.598 | 1.004 (max 1.004), pin [0], button 0.62 | 1.004 (max 1.004), pin [0], button 0.601 | 1.006 (max 1.006), pin [0], button -0.138 | 1.004 (max 1.004), pin [], button 1.0 |
| 8 recorded without the pin: closed, then lifted 25 N m | 1.002 (max 1.002), pin [], button 0.981 | 1.004 (max 1.004), pin [], button 1.0 | 1.002 (max 1.002), pin [], button 0.982 | 1.004 (max 1.004), pin [], button -0.097 | 1.004 (max 1.004), pin [], button -0.07 | 1.004 (max 1.004), pin [], button -0.07 | 1.004 (max 1.004), pin [], button -0.07 | 1.006 (max 1.006), pin [], button -0.138 | 1.004 (max 1.004), pin [], button 1.0 |

## Other environments, 100 control steps of random actions

| environment | seed | mixer | head at the end | pin present / on | stand-in = real fix | fix = as is | solver warnings as is / fix |
|---|---|---|---|---|---|---|---|
| CloseStandMixerHead | 0 | StandMixer007 | [1.0004] | 1 / 0 | True | True | 0 / 0 |
| CloseStandMixerHead | 1 | StandMixer027 | [1.0003] | 1 / 0 | True | True | 0 / 0 |
| Door | 0 | - | [] | 0 / 0 | True | True | 0 / 0 |
| Door | 1 | - | [] | 0 / 0 | True | True | 0 / 0 |
| Lift | 0 | - | [] | 0 / 0 | True | True | 0 / 0 |
| Lift | 1 | - | [] | 0 / 0 | True | True | 0 / 0 |
| MakeCheesecakeFilling | 0 | StandMixer019 | [1.0001] | 1 / 0 | True | True | 0 / 0 |
| MakeCheesecakeFilling | 1 | StandMixer009 | [1.0003] | 0 / 0 | True | True | 0 / 0 |
| MixCakeFrosting | 0 | StandMixer027 | [1.0003] | 1 / 0 | True | True | 0 / 0 |
| MixCakeFrosting | 1 | StandMixer027 | [1.0003] | 1 / 0 | True | True | 0 / 0 |
| OpenDrawer | 0 | - | [] | 0 / 0 | True | True | 0 / 0 |
| OpenDrawer | 1 | - | [] | 0 / 0 | True | True | 0 / 0 |
| OpenElectricKettleLid | 0 | - | [] | 0 / 0 | True | True | 0 / 0 |
| OpenElectricKettleLid | 1 | - | [] | 0 / 0 | True | True | 0 / 0 |
| OpenStandMixerHead | 0 | StandMixer007 | [-0.0] | 1 / 1 | True | False | 0 / 0 |
| OpenStandMixerHead | 1 | StandMixer027 | [-0.0] | 1 / 1 | True | False | 0 / 0 |
| PickPlaceCounterToStandMixer | 0 | StandMixer007 | [1.0004] | 1 / 0 | True | True | 0 / 0 |
| PickPlaceCounterToStandMixer | 1 | StandMixer027 | [1.0003] | 1 / 0 | True | True | 0 / 0 |
| TurnOnSinkFaucet | 0 | - | [] | 0 / 0 | True | True | 0 / 0 |
| TurnOnSinkFaucet | 1 | - | [] | 0 / 0 | True | True | 0 / 0 |
