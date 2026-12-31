# Chapter 9: Airport Operations, Radio Communications, Maintenance, and Human Factors

Remember from Chapter 1 that **Operations accounts for 35% to 45% of the entire Part 107 exam** [S2]. This chapter covers the four operational pillars the FAA tests most heavily: airport traffic patterns and runway numbering, aviation radio communications, Aeronautical Decision Making (ADM) and human factors, and preflight maintenance/battery safety [S3][S15][S16][S18].

## Runway Numbering and Airport Traffic Patterns

Every runway is numbered according to its **magnetic heading rounded to the nearest 10 degrees**, with the last zero dropped [S15]:
- **Runway 27** = Magnetic heading **270°** (aircraft taking off or landing on Runway 27 are flying **west**!).
- **Runway 09** (written `9`) = Magnetic heading **090°** (opposite end of Runway 27, flying **east**). Opposite runway ends always differ by **18** (180°).
- **Runway 36** = Magnetic heading **360° (North)** (`00` is never used).
- **Wind and runway choice:** Manned aircraft almost always take off and land **into the wind** (headwind). If the wind is from 260° at 14 knots, expect airplanes to use **Runway 27** (not Runway 09).

### Standard Traffic Pattern Legs
Unless a sectional chart or Chart Supplement prints **`RP` (Right Pattern)** for a specific runway, **all turns in an airport traffic pattern are to the LEFT** [S15]. Know the five legs so you can understand manned pilot radio calls:
1. **Upwind leg:** Parallel to the runway in the direction of takeoff.
2. **Crosswind leg:** 90° turn from upwind.
3. **Downwind leg:** Parallel to the runway, flying **opposite** the landing direction (typically at 1,000 ft AGL for light aircraft).
4. **Base leg:** 90° turn from downwind toward the extended runway centerline.
5. **Final approach:** Aligned with the runway centerline, descending to land [S15].

### Right-of-Way Rule (§ 107.37)
This is absolute: **a small UAS MUST yield the right-of-way to ALL manned aircraft**—airplanes, helicopters, gliders, balloons, and airships—and **may never pass over, under, or ahead of a manned aircraft unless well clear** [S18]. Even if you hold a valid LAANC authorization, a manned aircraft always has priority.

## Aviation Radio Communications (Listen, Rarely Transmit)

Remote pilots are **not required** to carry a VHF aviation radio, and you should **never** transmit on an ATC tower frequency or chatter unnecessarily on a busy frequency. However, monitoring the local **CTAF** with a handheld VHF receiver near a non-towered airport gives you priceless early warning of incoming traffic [S15].

Know the key frequencies:
- **CTAF (Common Traffic Advisory Frequency):** The single frequency used by pilots for self-announce position reports at a non-towered airport (or towered airport when the tower is closed). Marked with a circled **`C`** on sectional charts [S15][S19].
- **UNICOM:** Non-government air/ground advisory station (often shares the CTAF frequency, e.g., `122.7`, `122.8`, `122.95`, `123.0`).
- **MULTICOM (`122.9 MHz`):** Used at non-towered airports that have no tower, no FSS, and no UNICOM [S15].
- **ATIS / AWOS / ASOS:** Recorded automated weather/runway information (listen-only).
- **Emergency frequency:** **`121.5 MHz`** (VHF Guard).

**Exam scenario:** You monitor CTAF near a non-towered airport and hear: *"Podunk Traffic, Skyhawk 123AB turning left base Runway 18, Podunk."* Where is the airplane?
- Runway 18 faces **south (180°)**.
- In a **left** traffic pattern for Runway 18, downwind is to the **east** of the runway, and turning **left base** puts the airplane **northeast/north** of the runway heading **west** before turning left onto final (heading south) to land! Always sketch the runway arrow on your scratch paper—it takes 5 seconds and eliminates orientation errors [S15].

## Aeronautical Decision Making (ADM), PAVE, and IMSAFE

**Aeronautical Decision Making (ADM)** is a systematic approach to risk assessment and sound judgment [S16]. The FAA tests three structured mnemonics:

1. **PAVE (Risk Assessment Checklist):**
   - **P — Pilot:** Current recency, rested, no alcohol/meds, experienced with this aircraft?
   - **A — Aircraft:** Registered, Remote ID working, batteries healthy, firmware tested?
   - **V — enVironment:** Airspace, TFRs, weather, obstacles, people, electromagnetic interference?
   - **E — External Pressures:** Client rushing you, sunset deadline, "get-there-itis"? (External pressures are a leading cause of avoidable crashes!)
2. **IMSAFE (Personal Fitness Self-Check):**
   - **I**llness · **M**edication · **S**tress · **A**lcohol (8 hr / < 0.04% BAC) · **F**atigue · **E**motion/Eating [S16].
3. **Crew Resource Management (CRM):** Using all available resources—Remote PIC, Visual Observer, checklists, telemetry, and local observers—to detect errors early and avoid single-pilot tunnel vision [S16].

### The Five Hazardous Attitudes and Their Exact Antidotes (Guaranteed Exam Questions!)

Memorize **every** attitude and its exact FAA antidote word-for-word [S16]:

| Hazardous Attitude | Typical Thought | Official FAA Antidote |
|---|---|---|
| **Anti-Authority** | "Don't tell me what to do—those rules don't apply to me." | **"Follow the rules. They are usually right."** |
| **Impulsivity** | "Do it quickly—no time to check!" | **"Not so fast. Think first."** |
| **Invulnerability** | "It won't happen to me." | **"It could happen to me."** |
| **Macho** | "I can do it—watch this!" | **"Taking chances is foolish."** |
| **Resignation** | "What's the use? I can't do anything about it." | **"I'm not helpless. I can make a difference."** |

## Preflight Inspection, Maintenance, and Lithium-Polymer (LiPo) Battery Care

Under **14 CFR § 107.49**, before every flight the Remote PIC must [S18]:
1. Assess the operating environment (weather, airspace, flight restrictions, location of persons/property, ground hazards).
2. Ensure all persons directly participating in the operation are informed about operating conditions, emergency procedures, contingency procedures, roles, and potential hazards.
3. Ensure all control links between ground control station and aircraft are working properly.
4. Ensure there is enough available power for the sUAS to operate for the intended operational time.
5. Ensure any object attached or carried is secure and does not adversely affect flight characteristics or controllability.

**Scheduled maintenance & inspections:** Follow the **manufacturer's maintenance schedule** first; if the manufacturer does not provide one, the Remote PIC should establish and log a regular inspection program (propellers for nicks/cracks, motor bearings, frame screws, antennas, compass/IMU calibration, firmware test hover after any update) [S3].

**Lithium-Polymer (LiPo) battery safety (tested on the exam):**
- Never fly a **swollen, puffed, punctured, or overheated** LiPo battery—risk of thermal runaway and fire.
- Store LiPo batteries at manufacturer **storage voltage** (typically ~3.8 V per cell, ~40%–60% charge), not 100% full or 0% empty.
- Keep batteries in fire-resistant LiPo bags during transport; cold weather sharply reduces usable LiPo capacity (pre-warm batteries before cold-weather flights).

## Worked Example: Spotting Hazardous Attitudes & Runway Traffic

Suppose Leo (an invented pilot) is filming a construction site 1.5 miles south of a non-towered airport with Runway 18/36. His client demands one more shot before sunset. Leo thinks, *"My battery is at 24% and I haven't checked the props since that hard landing yesterday, but I've flown 200 times and nothing bad has ever happened to me."*

- **Hazardous attitude:** **Invulnerability** (*"It won't happen to me"*).
- **Correct antidote:** **"It could happen to me."**
- **PAVE hazard:** **External Pressure** (client rushing before sunset) + **Aircraft** (uninspected hard landing + low battery).
- **Traffic check:** If wind is from 350° at 10 kt, airplanes are taking off and landing on **Runway 36** (heading north), meaning approaching aircraft on **final for Runway 36** are descending right over Leo's site 1.5 miles **south** of the runway! Leo must land immediately, swap to a fresh inspected battery, and wait for clear skies [S15][S16][S18].

## Operations & Human Factors Checklist

- Run **IMSAFE** (personal fitness) and **PAVE** (pilot, aircraft, environment, external pressures) before every job.
- Inspect propellers, arms, motors, antennas, and LiPo battery condition (zero swelling/damage); confirm secure payload.
- Brief all crew and Visual Observers on emergency lost-link / flyaway / manned-aircraft-avoidance procedures.
- Near airports, identify active runway from wind direction, check for `RP` right traffic, monitor CTAF if equipped, and yield immediately to all manned aircraft.

## Chapter 9 Summary

- Runways are numbered by **magnetic heading ÷ 10** (`27` = 270° west); standard traffic is **left turns** unless `RP` is charted; drones **always yield** to manned aircraft [S15][S18].
- **CTAF** = common frequency at non-towered airports; **MULTICOM** = `122.9 MHz`; **Guard** = `121.5 MHz` [S15].
- Memorize **PAVE**, **IMSAFE**, and all **5 hazardous attitudes + exact antidotes** [S16].
- § 107.49 requires preflight inspection of environment, crew briefing, control links, power reserve, and payload security; never fly a puffed/damaged LiPo battery [S18].

## Chapter 9 Quiz

1. An airport has Runway 09/27 and the wind is blowing from 280° at 12 knots. Which runway will manned aircraft most likely use, and in which direction are they flying on final approach?
   - A) Runway 09, flying east
   - B) Runway 27, flying west
   - C) Runway 27, flying east
2. A pilot hears on CTAF: *"County Traffic, Cherokee 442 turning left base Runway 36."* Assuming a standard left traffic pattern, where is the aircraft relative to the airport?
   - A) South of the airport, heading east toward final approach
   - B) North of the airport, heading west
   - C) East of the airport, heading north
3. Which frequency is used for self-announce traffic advisories at a non-towered airport that has no tower, FSS, or UNICOM?
   - A) 121.5 MHz
   - B) 122.9 MHz (MULTICOM)
   - C) 122.8 MHz (ATIS)
4. A Remote PIC thinks, *"Rules are just paperwork—nobody is out here anyway."* Which hazardous attitude is this, and what is the official FAA antidote?
   - A) Anti-Authority — "Follow the rules. They are usually right."
   - B) Macho — "Taking chances is foolish."
   - C) Resignation — "I'm not helpless. I can make a difference."
5. Before flight, you notice one of your LiPo flight batteries is visibly swollen/puffed, though the charger shows 100%. What should you do?
   - A) Fly a short 5-minute mission and land early
   - B) Remove the battery from service immediately and do not fly or charge it
   - C) Puncture the outer wrap to release pressure

### Answers

1. **B** — Aircraft land into the wind (280° ≈ 270°), so they use Runway 27 flying west [S15].
2. **A** — Runway 36 faces north; a left pattern puts downwind to the west and left base to the **south**, flying east before turning left onto final (north) [S15].
3. **B** — MULTICOM (`122.9 MHz`) is used when no tower, FSS, or UNICOM exists [S15].
4. **A** — Rejecting rules is Anti-Authority; antidote: "Follow the rules. They are usually right." [S16].
5. **B** — Never fly, charge, or puncture a swollen/puffed LiPo battery due to thermal runaway fire risk [S3].
