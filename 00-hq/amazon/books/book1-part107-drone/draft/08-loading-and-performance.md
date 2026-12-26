# Chapter 8: Loading, Weight and Balance, and Aerodynamic Performance

Loading and Performance accounts for 7% to 11% of the Part 107 exam (roughly 4 to 7 questions), and almost every question comes from three clean concepts: **weight and center of gravity (CG)**, **load factor in banked turns**, and **density altitude / aerodynamic stalls** [S2][S16]. Master the exact numbers in this chapter and you will score 100% on this section.

## Weight and Center of Gravity (CG)

Every aircraft—whether a fixed-wing mapping drone or a heavy-lift hexacopter—has a manufacturer-specified **maximum gross takeoff weight** and an allowable **center of gravity (CG) range** [S16].

### Effects of Excess Weight (Overloading)
Adding extra batteries, thermal cameras, or strobe mounts above manufacturer limits degrades **every** aspect of performance [S16]:
- Higher takeoff and landing speeds (fixed-wing) and longer takeoff/landing distances.
- Lower rate of climb and lower maximum operating ceiling.
- Higher **stall speed** (a heavier wing must fly faster to generate enough lift).
- Shorter flight time and faster motor/ESC overheating.
- Higher structural stress during maneuvers or turbulence.

### Effects of Center of Gravity (CG) Shifts
- **Nose-heavy (forward CG) aircraft:** More stable, harder to flare/raise the nose on landing, higher stall speed, slower cruise speed (more tail downforce = more drag), and requires higher control forces.
- **Tail-heavy (aft CG) aircraft (the MOST dangerous condition!):** **Less stable**, easier to stall unintentionally, and **much harder—or impossible—to recover from a stall or spin** [S16].
- **Multirotor CG shift:** Mounting a heavy LiDAR or spotlight off-center forces the motors on the heavy side to run at much higher RPM just to hover level. Those motors hit 100% throttle early during wind gusts, causing sudden loss of yaw or roll control. Always secure every payload rigidly so it cannot shift in flight!

## Aerodynamic Stalls and Angle of Attack

Even if you only fly quadcopters, the FAA tests **fixed-wing aerodynamics** on Part 107 [S3][S16]. Lock in this single rule:
- **An aircraft ALWAYS stalls at the same Critical Angle of Attack (AOA)**—regardless of airspeed, weight, bank angle, or pitch attitude [S16].
- Angle of attack is the angle between the **chord line** of the wing and the **relative wind**.
- Increasing weight or banking steeply does **not** change the critical angle of attack—instead, it increases the **stall speed** (the airspeed at which the wing hits that critical angle of attack).

## Load Factor in Banked Turns (Exact FAA Table)

**Load factor (G-load)** is the ratio of total lift produced by the wings (or rotors) to the actual weight of the aircraft: `Load Factor = Lift / Weight` [S16].
- In straight-and-level unaccelerated flight, load factor = **1.0 G** (lift equals weight).
- In a **level, coordinated banked turn**, part of the lift tilts sideways to turn the aircraft, so total lift must increase to keep altitude constant: `Load Factor = 1 / cos(bank angle)` [S16].

Memorize this exact table—the FAA tests these exact bank angles and prints a Load Factor Chart in the Testing Supplement [S16][S19]:

| Bank Angle (Level Turn) | Load Factor (G) | Stall Speed Increase |
|---|---|---|
| **0°** (straight & level) | **1.00 G** | 0% (1.00×) |
| **30°** | **1.15 G** | +7% (1.07×) |
| **45°** | **1.41 G** | +19% (1.19×) |
| **60°** | **2.00 G** | **+41%** (1.41×) |
| **70°** | **2.92 G** | +71% (1.71×) |
| **80°** | **5.76 G** | +140% (2.40×) |

**Two exam formulas you will actually use:**
1. **Effective weight in a level turn:** `Effective Weight = Actual Weight × Load Factor`
2. **New stall speed in a level turn:** `New Stall Speed = Level Stall Speed × √(Load Factor)` [S16]

Notice why a **60° bank** is the FAA's favorite question:
- Load factor doubles to **2.00 G** (an 18-lb drone effectively weighs **36 lb** structurally!).
- Stall speed multiplies by `√2 = 1.414` (a **41% increase** in stall speed!).
- Above 45°–60°, load factor climbs **exponentially**, risking both an **accelerated stall** and structural failure.

## Worked Examples: Load Factor, Stall Speed, and CG

### Worked Example 1: Effective Weight at 60° Bank
An sUAS weighs **22 pounds** at takeoff. What is the total load (effective weight) placed on the airframe during a level, coordinated **60° banked turn**?
- From the table, 60° bank = **2.00 G**.
- `Effective Weight = 22 lb × 2.00 = 44 pounds` [S16].

### Worked Example 2: Stall Speed at 60° Bank
A fixed-wing mapping drone has a straight-and-level stall speed of **20 knots**. What is its stall speed in a level **60° banked turn**?
- Load factor at 60° = `2.00`.
- `√2.00 ≈ 1.414`.
- `New Stall Speed = 20 kt × 1.414 = 28.3 knots` (about **28 knots**) [S16].

### Worked Example 3: Weight and Balance Arm/Moment Calculation
Suppose a small fixed-wing UAS has:
- Empty airframe: **8.0 lb** at arm **10.0 in** → Moment = `8.0 × 10.0 = 80.0 lb-in`
- Battery: **2.0 lb** at arm **5.0 in** → Moment = `2.0 × 5.0 = 10.0 lb-in`
- Camera payload: **2.0 lb** at arm **15.0 in** → Moment = `2.0 × 15.0 = 30.0 lb-in`
- **Total weight:** `8.0 + 2.0 + 2.0 = 12.0 lb` (well under 55 lb)
- **Total moment:** `80.0 + 10.0 + 30.0 = 120.0 lb-in`
- **Center of Gravity (CG):** `Total Moment / Total Weight = 120.0 / 12.0 = 10.0 inches` from datum [S16].
If the manufacturer's CG envelope is **9.0 to 11.0 inches**, this aircraft is balanced right in the center!

## Loading & Performance Preflight Checklist

- Weigh the fully configured aircraft (airframe + battery + camera + strobe + Remote ID module) to confirm it is under both manufacturer max takeoff weight and 55.0 lb.
- Check physical balance (CG) with battery and payload locked in; verify zero loose cables or shifting mounts.
- Account for **high density altitude** (hot/high/humid): reduce mission leg length and set conservative return-to-home battery thresholds.
- Avoid steep bank angles (> 45°) on fixed-wing sUAS near stall speed or in gusty turbulence.

## Chapter 8 Summary

- **Aft (tail-heavy) CG** is the most dangerous loading condition—reduced stability and difficult/impossible stall recovery [S16].
- An airfoil **always stalls at the same critical angle of attack**, regardless of weight or airspeed [S16].
- Level turn load factors: **30° = 1.15G**, **45° = 1.41G**, **60° = 2.00G** (effective weight doubles; stall speed jumps **41%**) [S16].
- `CG = Total Moment / Total Weight`, where `Moment = Weight × Arm` [S16].

## Chapter 8 Quiz

1. Which center-of-gravity (CG) condition is the MOST hazardous because it reduces longitudinal stability and makes stall recovery difficult or impossible?
   - A) Forward (nose-heavy) CG
   - B) Aft (tail-heavy) CG
   - C) Balanced mid-range CG
2. A 15-pound small UAS enters a level, coordinated **60° banked turn**. What is the total load (effective weight) on the aircraft structure?
   - A) 15 pounds
   - B) 21.2 pounds
   - C) 30 pounds
3. Under what condition does an aircraft wing ALWAYS stall?
   - A) Whenever groundspeed drops below 15 knots
   - B) Whenever the critical angle of attack is exceeded
   - C) Only when flying nose-high
4. A fixed-wing drone stalls at 30 knots in level flight. Approximately what is its stall speed in a level 60° banked turn?
   - A) 30 knots
   - B) 42.4 knots
   - C) 60 knots
5. How does high density altitude affect a multirotor drone's hover and climb performance?
   - A) Propellers produce less thrust, requiring higher RPM and reducing battery flight time
   - B) Propellers produce more thrust because the air is warmer
   - C) Density altitude affects only fixed-wing aircraft, not multirotors

### Answers

1. **B** — An aft CG reduces stability and can make stall/spin recovery impossible [S16].
2. **C** — At 60° bank, load factor is 2.00G: `15 lb × 2.00 = 30 lb` [S16].
3. **B** — A wing always stalls when it exceeds its critical angle of attack, regardless of airspeed or attitude [S16].
4. **B** — `30 kt × √2 (1.414) = 42.4 knots` [S16].
5. **A** — Thinner air (high density altitude) reduces propeller thrust, raising power draw and cutting endurance [S16].
