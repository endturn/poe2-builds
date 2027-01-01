# Trial results: Infiltrator, Lich, Acolyte of Chayula

2026-12-31. Old and new specs were compiled with the same compiler. Nothing has been play-tested.

| | Infiltrator old | new | Lich old | new | Acolyte old | new |
|---|---|---|---|---|---|---|
| Clearing hit on a normal Tier 15 monster (24,852 life) | 4,891 | 42,175 | 57 (one swarm) | 48,153 | 1,693 (one swarm) | 51,127 |
| Time to kill that monster, from the first damage | 2.79 s | one hit | 304 s (one swarm) | one hit | 6.70 s (one swarm) | one hit |
| Time to kill a blue monster (assumed 49,704 life) | 5.59 s | 0.45 s (estimate) | 609 s (one swarm) | two hits, 0.46 s | 13.88 s (one swarm) | two hits, 0.41 s |
| Boss damage per second, level 65 | 1,981 | 21,577 (estimate) | 10,659 | 22,985 | 928 | 26,866 |
| Boss damage per second, level 90 | 9,536 | 111,578 (estimate) | 59,123 | 146,484 | 4,535 | 112,962 |
| Effective hit pool, level 65 | 4,801 | 7,388 | 9,819 | 6,019 | 7,456 | 5,063 |
| Effective hit pool, level 90 | 8,505 | 21,757 | 26,654 | 19,460 | 21,007 | 18,778 |
| Largest physical hit survived, level 90 | 2,868 | 4,155 | 12,516 | 8,260 | 10,158 | 5,161 |
| Damage / defence passives, Acts 1-2 | 17 / 1 | 26 / 0 | 14 / 4 | 16 / 1 | 6 / 15 | 19 / 0 |
| Damage / defence passives, Acts 3-6 | 21 / 10 | 24 / 8 | 22 / 9 | 20 / 10 | 1 / 15 | 36 / 5 |
| Buttons, maps / bosses | 1 / 2 | 1-2 / 2-3 | 1 / 2 | 1 / 1 | 0 / 0-1 | 2 / 2 |

The old figures leave out what Path of Building cannot compute: the Infiltrator's Impales and darts, the Lich's totem on packs and its explosions, the Acolyte's Keeper. Kill time starts at the first damage; it leaves out the throw or cast before it.

## When the new builds miss a target

| Build | Condition | Level 65 (target 20,000) | Level 90 (target 100,000) |
|---|---|---|---|
| Lich | As in the table: 4 stacks of Withered at 65, 10 at 90 | 22,985 | 146,484 |
| Lich | No Withered | **17,957** | **88,029** |
| Lich | The stacks above, but each curse takes 1.5 s to return (our sums) | **about 16,500** | **about 89,600** |
| Infiltrator | The boss stands still (estimate) | 21,577 | 111,578 |
| Infiltrator | The boss keeps moving (estimate) | **about 14,900** | **about 73,900** |

Bold figures are under the target.

- **Lich:** nobody knows how long a Blasphemy curse takes to return after Hexblast uses it up. The full level 90 figure needs each back within 0.92 s. A guild member has confirmed that Hexblast works on Blasphemy curses, without the bonus for a half-expired curse, which no figure here includes.
- **Infiltrator, pace:** a wide pack (12 monsters over a 4 metre radius) takes about 2 seconds with ordinary aim, by our simulation. The first explosion comes about 0.83 s after the press. The one-hit kill in the table does not include either.

## The other 23 builds

Verdicts on the four damage targets: **1 meets them, 9 miss, 13 are undecided.** All figures come from the compiled results, except the additions in the last column: those come from the build's own guide unless they say otherwise.

- **Misses:** at least one target is missed, and what the figures leave out does not change that.
- **Undecided:** Path of Building cannot compute a skill, a rate or a group that is large enough to change the result. The figures shown cover only a part, so a shortfall is not a failure. Each needs worked, sourced estimates.

The tree columns are damage / defence passives, wanted at 4 to 1 in Acts 1-2 and 2 to 1 in Acts 3-6. They do not count towards the verdict here, but `tools/check_targets.py` does count them: it prints `TARGETS: MISSED` for all 23 builds today.

### Meets the damage targets (1)

| Build | Normal monster (0.25 s) | Blue monster (0.5 s) | Boss, level 65 (20,000) | Boss, level 90 (100,000) | Tree, Acts 1-2 / Acts 3-6 | Not in these figures |
|---|---|---|---|---|---|---|
| spirit-walker | met | met | met (45,541) | met (191,495) | 12/7 (missed), 14/19 (missed) |  |

### Misses (9)

| Build | Normal monster (0.25 s) | Blue monster (0.5 s) | Boss, level 65 (20,000) | Boss, level 90 (100,000) | Tree, Acts 1-2 / Acts 3-6 | Not in these figures |
|---|---|---|---|---|---|---|
| disciple-of-varashta | met | met | 13,606, 32% under | 91,832, 8% under | 9/13 (missed), 21/12 (missed) | Ruzhan's Exposure would add about 10% on a boss (guide) |
| gemling-legionnaire | met | 0.53 s, 0.03 s over | 17,623, 12% under | 89,266, 11% under | 20/8 (missed), 6/21 (missed) | Assumes a volley pace nobody has timed; at the slowest pace about 28,000 at level 90 (guide) |
| blood-mage | met | met | 16,098, 20% under | 88,106, 12% under | 18/5 (missed), 13/24 (missed) | With a skeleton exploding on every cast; about 56,000 over a long fight at level 90 (guide) |
| amazon | 0.36 s, 0.11 s over | 0.71 s, 0.21 s over | 15,233, 24% under | 80,255, 20% under | 16/0, 29/5 | Open weak points would bring the level 90 boss to about 100,000 (guide's estimate) |
| titan | met | met | 7,956, 60% under | 66,938, 33% under | 18/1, 14/27 (missed) |  |
| witchhunter | 0.47 s, 0.22 s over | 0.95 s, 0.45 s over | 10,386, 48% under | 59,438, 41% under | 19/7 (missed), 12/25 (missed) | Bolts only; beams and explosions are not counted, and explosions do nothing to a lone boss |
| smith-of-kitava | met | 0.72 s, 0.22 s over | 7,196, 64% under | 51,651, 48% under | 19/4, 17/14 (missed) | Cyclone only; the Manifest Weapon adds about 12,900 at level 90 (guide) |
| invoker | 1.23 s, 0.98 s over | 2.47 s, 1.97 s over | 3,154, 84% under | 19,300, 81% under | 12/4 (missed), 14/18 (missed) | Held Comet only. Triggered Comets add up to about 16,800 at level 90 (guide), still far short |
| warbringer | 1.55 s, 1.30 s over | 3.88 s, 3.38 s over | 6,884, 66% under | 15,521, 84% under | 15/6 (missed), 6/28 (missed) | Shockwave only. With slashes and sprays the guide estimates 52,000 to 69,000 at level 90, still short |

### Undecided (13)

| Build | Normal monster (0.25 s) | Blue monster (0.5 s) | Boss, level 65 (20,000) | Boss, level 90 (100,000) | Tree, Acts 1-2 / Acts 3-6 | Not in these figures |
|---|---|---|---|---|---|---|
| shaman | 2.25 s, 2.00 s over | 5.62 s, 5.12 s over | met (63,815) | met (210,381) | 12/6 (missed), 17/15 (missed) | Kill time is one Sniper of nineteen. Path of Building does not add up a group's hits on one monster |
| pathfinder | 1.54 s, 1.29 s over | 3.08 s, 2.58 s over | met (31,440) | met (120,290) | 6/7 (missed), 11/20 (missed) | Kill time is one Brute of five, without the other skeletons |
| tactician | 2.22 s, 1.97 s over | 4.44 s, 3.94 s over | met (23,091) | met (112,809) | 4/3 (missed), 16/16 (missed) | Kill time is one swarm of five, without the wolves and Brutes |
| stormweaver | not proven | not proven: 0.4 s if three bolts hit and the Ignite finishes it | 19,399, 3% under | 87,958, 12% under | 17/8 (missed), 19/11 (missed) | One Firestorm with every bolt hitting; how many really hit is unknown (the guide guesses one in three on a lone boss). One Elemental Storm adds about 7,200 at 65 and 33,000 at 90 (guide), which would pass both boss targets |
| ritualist | met, about 0.12 s with bleeding | 0.63 s on a monster that stands still, 0.13 s over; about 0.31 s if it moves | met (20,324) | met (151,727) | 15/0, 28/1 | Hits plus Path of Building's bleeding figure, with the key held on a boss that stands still. The checker does not read bleeding and prints 2,268 and 13,044, which are the size of one hit and not damage per second |
| deadeye | 0.34 s, 0.09 s over | 0.68 s, 0.18 s over | 13,696, 32% under | 61,670, 38% under | 22/2, 18/9 | Bow Shot only, one arrow. The Mirage's Ice Shot is up about 95% of the time, but its attack rate is unknown. At your own rate with everything hitting it adds up to 10,450 at 65 and 54,700 at 90 (Path of Building, read for this table), which would pass both boss targets |
| chronomancer | 0.60 s, 0.35 s over | 1.20 s, 0.70 s over | 7,834, 61% under | 56,937, 43% under | 15/10 (missed), 26/6 | One orb. Several overlap; if all strike the same boss the guide estimates 21,900 at 65 and 225,116 at 90 |
| master-at-arms | not proven: impact about 10,000, Aftershock 2.4 s later | not proven, same reason | 12,176, 39% under | 55,260, 45% under | 19/4, 17/14 (missed) | The Aftershock alone, which lands after a delay. With the blades the guide's sum is 37,900 at 65 and 177,000 at 90 if all 16 are charged |
| martial-artist | 0.48 s, 0.23 s over | 1.45 s, 0.95 s over | 7,807, 61% under | 30,301, 70% under | 17/6 (missed), 22/5 | Falling Thunder used by hand. How often the images appear, and the bells, cannot be computed |
| assassin | 2.99 s, 2.74 s over | 5.98 s, 5.48 s over | 2,945, 85% under | 11,219, 89% under | 9/6 (missed), 14/23 (missed) | Own strikes only. Path of Building cannot count Shades; with seven the guide estimates about 100,000 at 90 |
| infernalist | 11.41 s, 11.16 s over | 23.49 s, 22.99 s over | 118, over 99% under | 1,789, 98% under | 10/12 (missed), 2/26 (missed) | One hound's bite. The burn, the Magus and the explosions cannot be computed; what can be is about 6,000 at 65 and 50,000 at 90 (guide) |
| knight | 42.77 s, 42.52 s over | 85.53 s, 85.03 s over | 63, over 99% under | 452, over 99% under | 7/19 (missed), 3/23 (missed) | The character's own shield. Path of Building cannot compute the Squire; the guide estimates about 47,000 per Sunder hit |
| oracle | no figure | no figure | no figure | no figure | 17/3, 18/8 | Nothing computed for the totems. By hand, at most about 25,600 at 65 and 105,000 at 90 if every Aftershock lands, 2.4 s after the slam (guide) |

### Raw figures

"kill s" is one skill or one minion alone, so groups of minions read too slow, and builds Path of Building cannot compute read far too low. Ritualist's boss columns show the size of one hit, not damage per second.

```
build | hit | /s | kill s | boss65 | boss90 | ehp | acts1-2 | acts3-6 | buttons | main
shaman | 8716 | 0.89 | 2.25 | 63815 | 210381 | 20389 | [12, 6] | [17, 15] | 0/0 | Skeletal Sniper Minion
spirit-walker | 135479 | 0.65 | 0.00 | 45541 | 191495 | 17847 | [12, 7] | [14, 19] | 0/0 | Companion: Mighty Silverfist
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

## Second batch: Knight and Warbringer

Reworked after this table was made, so their rows above show the old builds. Reviewed, not play-tested.

| | Knight old | new | Warbringer old | new |
|---|---|---|---|---|
| Clearing hit on a normal Tier 15 monster (24,852 life) | 364 (without the Squire) | 48,855 | 8,473 | 41,635 |
| Boss damage per second, level 65 | 63 (without the Squire) | 48,618 | 6,884 (shockwave only) | 35,555 (estimate) |
| Boss damage per second, level 90 | 452 (without the Squire) | 161,157 | 15,521 (shockwave only) | 108,364 (estimate) |
| Spread pack of 12, level 90 (simulated) | not worked out | 1.9-2.7 s | not worked out | 1.1-2.4 s, up to 2.9 s if they stand still |
| Effective hit pool, level 90 | 31,637 | 22,276 | 51,583 | 33,042 |
| Buttons, maps / bosses | 0 / 0-2 | 1-2 / 1-2 | 1 / 1-2 | 2 / 2-3 |

Below target: the Knight's boss damage at 90 is 84,376 if no Aftershock lands. The Warbringer's is about 65,000 on a moving boss and about 61,000 if neither the Shield Wave nor the doubled wall works as inferred.

## Third batch: Invoker, Witchhunter and Smith of Kitava

| | Invoker old | new | Witchhunter old | new | Smith old | new |
|---|---|---|---|---|---|---|
| Build | Bonefire Comet | Perfect Storm | Chain-Reaction Inquisitor | Fire Hose | Living Forge | Anvil Song |
| Normal at 90 | 1.23 s | one dash | 0.47 s | 0.17 s | 0.24 s | one hit |
| Blue at 90 | 2.47 s | one or two dashes | 0.95 s | 0.40 s | 0.72 s | two hits at most |
| Boss 65 | 3,154 | 22,874 (estimate) | 10,386 | 46,532 | 7,196 | 40,147 (estimate) |
| Boss 90 | 19,300 | 109,152 (estimate) | 59,438 | 276,054 | 51,651 | 164,109 (estimate) |
| Spread pack of 12 at 90 | - | 1.9-2.2 s | - | 1.8-2.0 s | - | 1.9 s |
| Hit pool 90 | 19,129 | 21,614 | 24,981 | 23,989 | 22,769 | 26,925 |
| Buttons, maps / bosses | 0-1 / 0-1 | 1 / 2 | 1 / 1-2 | 1-2 / 1-2 | 1 / 1 | 2 / 2 |

- **Invoker:** one release in four is counted as mistimed. Without War Banner 83,902, without Elemental Conflux 94,603, with a dash cycle 0.2 s longer 89,584, never on time 41,419.
- **Witchhunter:** without the Fresh Clip bonus 22,825 at 65 and 111,469 at 90. With Rapid Shot alone the pack takes 2.3 s.
- **Smith of Kitava:** Mace Strike alone does 26,074 at 65 and 106,147 at 90. If Earthshatter does not set off Combust at range, the pack takes 3.3 s.

## Later builds, one at a time

Old figure, then new. Pack: 12 monsters spread over a 4 metre radius at level 90, from the key press.

| Build | Normal at 90 | Blue at 90 | Boss 65 | Boss 90 | Pack | Hit pool 90 | Buttons, maps / bosses |
|---|---|---|---|---|---|---|---|
| Amazon: Weak Point Javelin, now Lucky Javelin | 0.36 s, one throw | 0.71 s, two throws at most | 15,233, 29,507 | 80,255, 130,795 | 2.2 s | 25,777, 24,619 | 1 / 1-2, 1-2 / 1-2 |
| Blood Mage: Blood for Bones | one hit, one hit | two hits, one hit | about 8,500, 21,584 (estimates) | about 47,000, 109,885 (estimates) | 2.2 s, or 3.5 s walking in | 16,645, 15,828 | 1 / 1, 1-2 / 1 |
| Titan: Hungry Bear | one slam, one slam | two slams, one or two | 7,956, 29,942 | 66,938, 152,543 | 1.8-2.1 s from the edge, 0.9 s from inside | 41,491, 27,828 | 1 / 1, 1-2 / 1-2 |
| Disciple of Varashta: Free Reaper | one hit, one hit | one hit, one or two | 13,606, 31,325 | 91,832, 214,518 | 0.9 s beside you, 2.0-2.6 s from 6 m | 31,434, 26,084 | 1 / 1, 1 / 1 |
| Master at Arms: Stampede and Aftershock | about 10,000 at once and 62,084 after 2.4 s, one charge | not measured, two charges | 12,176, 25,642 | 55,260, 115,818 (estimate) | 1.7-2.3 s | 21,034, 22,574 | 1 / 1, 1 / 1-3 |
| Gemling Legionnaire: Breach Loader | 0.18 s at best, one bolt | 0.53 s at best, two bolts | 17,623 at best, 23,100 (estimate) | 89,266 at best, 107,900 (estimate) | 1.7-2.1 s | 27,761, 22,131 | 1 / 1, 1 / 4 |
| Stormweaver: Comet Season | about 0.2 s at best, one Comet | 0.4 s at best, one Comet | 19,399 at best, 22,372 | 87,958 at best, 102,172 | 1.75 s standing, 1.4-2.2 s walking | 19,762, 19,612 | 1 / 1, 1 / 2 |
| Ritualist: Stormblood Leaper | 0.13 s, 0.15 s (estimates) | 0.69 s, 0.44 s (estimates) | 16,121, 23,608 | 125,105, 122,113 | 1.8 s standing, 2.8 s walking | 22,015, 21,112 | 1 / 1, 1 / 1 |
| Martial Artist: Shatterbell | 0.48 s, one hit | 1.45 s, one or two hits | 7,807, 31,400 (estimate) | 30,301, 109,900 (estimate) | 2.9-3.2 s standing, 1.5-1.6 s walking | 16,885, 22,370 | 1 / 1, 2 / 2-4 |
| Infernalist: Kindled Arc | not computable (one hound 11.41 s), one hit | one hound 23.49 s, two hits | about 6,000, 21,900 (estimates) | about 50,000, 117,500 (estimates) | 1.9 s standing, 1.7 s walking | 16,162, 19,511 | 0 / 0-1, 1 / 2 |
| Oracle: Ember Wyrm | not computable, one hit | not computable, two hits | about 25,600 at best, 21,772 (estimates) | about 105,000 at best, 111,302 (estimates) | 1.9-2.6 s standing, 1.2 s walking | 10,733, 19,522 | 1 / 1, 1 / 1-2 |
| Chronomancer: Sundial | one orb 0.60 s, one hit | one orb 1.20 s, one hit | 7,834, 43,527 (estimate) | 56,937, 138,541 (estimate) | 1.8 s with the orb, 1.5 s walking | 35,200, 34,395 | 1 / 1, 2 / 3 |
| Tactician: Fire Mission | one swarm 2.22 s, one volley | one swarm 4.44 s, two volleys at most | 23,091, 56,500 (estimate) | 112,809, 180,000 (estimate) | 1.6-2.3 s for a fresh command, 2.0-2.4 s for packs every 3 s | 45,891, 18,861 | 0 / 0, 1 / 1 |

- **Amazon:** with an ordinary spear 88,872 to 98,799 on a level 90 boss, and 121,600 to 135,400 with War Banner over a minute standing still, or 83,000 to 93,000 throwing 70% of the time.
- **Blood Mage:** with 1 and 2 s of skeleton running per round 20,134 and 18,866 at 65, 101,188 and 93,766 at 90. The old page printed 16,098 and 88,106, which assumed a corpse for every cast.
- **Titan:** 21,769 at 65 and 112,484 at 90 without Rageforged; about 85,000 on a level 90 boss that leaves every Aftershock. A first pack with no Rage takes 2.8 s at 90 with the roar.
- **Disciple of Varashta:** 22,595 at 65 without full Mana; 126,153 at 90 without full Mana or a recent critical hit. With Reap 18 on the level 90 staff 145,609, or 85,446 without both.
- **Master at Arms:** 95,157 at 90 without War Banner. A moving boss takes 55,982 with Leap Slam from within 1 m, 30,000 to 48,000 with Stampede. Without the Conviction mastery the hit is 43,023.
- **Gemling Legionnaire:** at 90 holding Explosive Shot alone 64,100, three buttons 98,900. One step weaker crossbow: hit 35,413, boss 94,500. The old Oil Barrage figure could have been as low as 28,122; the data does not settle its pace.
- **Stormweaver:** the old figures assume every Firestorm bolt hits; simulated, its pack took 9.4 s. Living Bomb adds about 8% at 90 (estimate, not printed). Plain staff 18,561 at 65 and 88,828 at 90; ordinary amulet 82,098. A Shock version gives 111,090 with one Shock, 86,306 without.
- **Ritualist:** both figure sets leave out bleeding bonuses that only work on critical hits; the old page printed 20,325 and 151,727 with them. 22,889 at 65 and 118,093 at 90 with 0.1 s lost per leap. A respec at 90 gives 0.10 / 0.34 s for slower standing packs.
- **Martial Artist:** 87,200 at 90 without War Banner, 100,300 on a moving boss, 117,700 if Glory fills while the banner stands (the game text allows it). Without one ice explosion per boss loop about 98,400. Quarterstaff instead of empty hands.
- **Infernalist:** Arc alone 16,504 at 65 and 89,719 at 90. If the Orb's bolts take no mana bonuses 18,325 and 93,666, or 20,408 and 105,301 with the Lightning Infusion counted. About 18% of normal monsters survive the first hit at 90.
- **Oracle:** with Rend between breaths 25,667 and 130,605. Out of the fire 1 s in 4: 16,329 and 83,477 with Flame Breath alone. Without Rage a hit at 90 is 33,622. The Multishot gain in Acts 1 and 2 needs each ball to hit the same monster, which is unproven.
- **Chronomancer:** one blast in four lost 32,645 at 65 and 103,906 at 90; 39,686 and 126,317 if each stage is worth less. Hit pool without Phased Form 10,112 at 65 and 23,994 at 90. Cast Speed raises Flameblast's cost, which Path of Building leaves out.
- **Tactician:** the command returns every 3.7 s from Act 5 on. Ten packs met every 3 s: 1.9-2.1 s at 65, 2.2-2.6 at 78, 2.0-2.4 at 90, if they walk at you; 2.5-3.2 s if they stand still. Boss at 90 without overlap 180,000, with it 196,587, moving 125,600-142,000. Weaker gear: volley 40,602.
