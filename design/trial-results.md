# Trial results: Infiltrator, Lich, Acolyte of Chayula

2026-12-31. Old and new specs were compiled with the same compiler. Nothing has been play-tested.

| | Infiltrator old | new | Lich old | new | Acolyte old | new |
|---|---|---|---|---|---|---|
| Clearing hit on a normal Tier 15 monster (24,852 life) | 4,891 | 42,175 | 57 (one swarm) | 48,153 | 1,693 (one swarm) | 51,127 |
| Boss damage per second, level 65 | 1,981 | 21,577 (estimate) | 10,659 | 22,985 | 928 | 26,866 |
| Boss damage per second, level 90 | 9,536 | 111,578 (estimate) | 59,123 | 146,484 | 4,535 | 112,962 |
| Effective hit pool, level 65 | 4,801 | 7,388 | 9,819 | 6,019 | 7,456 | 5,063 |
| Effective hit pool, level 90 | 8,505 | 21,757 | 26,654 | 19,460 | 21,007 | 18,778 |
| Largest physical hit survived, level 90 | 2,868 | 4,155 | 12,516 | 8,260 | 10,158 | 5,161 |
| Damage / defence passives, Acts 1-2 | 17 / 1 | see checker | 14 / 4 | 16 / 1 | 6 / 15 | 19 / 0 |
| Buttons, maps / bosses | 1 / 2 | 1-2 / 1-3 | 1 / 2 | 1 / 1 | 0 / 0-1 | 2 / 2 |

The old figures leave out what Path of Building cannot compute: the Infiltrator's Impales and darts, the Lich's totem on packs and its explosions, the Acolyte's Keeper.

Conditions: the Lich's level 90 boss figure needs 10 stacks of Withered (88,029 with none) and Hexblast working on Blasphemy curses, which nobody has confirmed in 1.0. The Infiltrator's boss figures assume a boss that stands still (73,900 moving).

## The other 23 builds

Computed figures only. "kill s" is one skill or one minion alone, so groups of minions read too slow, and builds Path of Building cannot compute read far too low.

```
build | hit | /s | kill s | boss65 | boss90 | ehp | acts1-2 | acts3-6 | buttons | main
shaman | 8716 | 0.89 | 2.25 | 63815 | 210381 | 20389 | [12, 6] | [17, 15] | 0/0 | Skeletal Sniper Minion
spirit-walker | 135479 | 1.00 | 0.00 | 45541 | 191495 | 17847 | [12, 7] | [14, 19] | 0/0 | Companion: Mighty Silverfist
pathfinder | 23989 | 0.65 | 1.54 | 31440 | 120290 | 24203 | [6, 7] | [11, 20] | 0/0 | Skeletal Brute Minion
tactician | 5763 | 1.80 | 2.22 | 23091 | 112809 | 45891 | [4, 3] | [16, 16] | 0/0 | Ravenous Swarm
disciple-of-varashta | 67623 | 1.44 | 0.00 | 13606 | 91832 | 31434 | [9, 13] | [21, 12] | 1/1 | Reap
gemling-legionnaire | 14960 | 5.63 | 0.18 | 17623 | 89266 | 27761 | [20, 8] | [6, 21] | 1/1 | Oil Barrage
blood-mage | 48872 | 1.80 | 0.00 | 16098 | 88106 | 16645 | [18, 5] | [13, 24] | 1/1 | Detonate Dead
stormweaver | 16466 | 5.00 | 0.20 | 19399 | 87958 | 19762 | [17, 8] | [19, 11] | 1/1 | Firestorm
amazon | 24066 | 2.80 | 0.36 | 15233 | 80255 | 25777 | [16, 0] | [29, 5] | 1/1-2 | Spear Throw
titan | 49790 | 1.06 | 0.00 | 7956 | 66938 | 41491 | [18, 1] | [14, 27] | 1/1 | Furious Slam
deadeye | 20435 | 2.93 | 0.34 | 13696 | 61670 | 14706 | [22, 2] | [18, 9] | 1/1 | Bow Shot
witchhunter | 6163 | 8.44 | 0.47 | 10386 | 59438 | 24981 | [19, 7] | [12, 25] | 1/1-2 | Galvanic Rounds
chronomancer | 7484 | 5.00 | 0.60 | 7834 | 56937 | 35200 | [15, 10] | [26, 6] | 1/1 | Ball Lightning
master-at-arms | 62084 | 0.93 | 0.00 | 12176 | 55260 | 21034 | [19, 4] | [17, 14] | 1/1 | Earthquake
smith-of-kitava | 12644 | 4.19 | 0.24 | 7196 | 51651 | 22769 | [19, 4] | [17, 14] | 1/1 | Cyclone
martial-artist | 13265 | 2.07 | 0.48 | 7807 | 30301 | 16885 | [17, 6] | [22, 5] | 1/1 | Falling Thunder
invoker | 23929 | 0.81 | 1.23 | 3154 | 19300 | 19129 | [12, 4] | [14, 18] | 0-1/0-1 | Comet
warbringer | 8473 | 1.29 | 1.55 | 6884 | 15521 | 51583 | [15, 6] | [6, 28] | 1/1-2 | Resonating Shield
ritualist | 19167 | 0.77 | 1.30 | 2268 | 13044 | 22015 | [15, 0] | [28, 1] | 1/1 | Thunderous Leap
assassin | 2722 | 3.01 | 2.99 | 2945 | 11219 | 20267 | [9, 6] | [14, 23] | 1/1 | Shadow Assault
infernalist | 1388 | 1.49 | 11.41 | 118 | 1789 | 16162 | [10, 12] | [2, 26] | 0/0-1 | Summon Infernal Hound
knight | 364 | 1.59 | 42.77 | 63 | 452 | 31637 | [7, 19] | [3, 23] | 0/0-2 | Resonating Shield
oracle | 0 | 1.29 | inf | 0 | 0 | 10733 | [17, 3] | [18, 8] | 1/1 | Ancestral Warrior Totem
```
