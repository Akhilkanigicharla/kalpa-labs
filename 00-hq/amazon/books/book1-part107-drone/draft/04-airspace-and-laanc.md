# Chapter 4: National Airspace System and LAANC Authorizations

Airspace questions make up 15% to 25% of the Part 107 exam, and every single one comes down to one practical question: **Do I need Air Traffic Control (ATC) authorization to fly at this location and altitude?** [S2][S14] Under 14 CFR § 107.41, you **must** have prior ATC authorization before operating in **Class B, Class C, Class D, or within the lateral boundaries of the surface area of Class E airspace designated for an airport** [S14]. You do **not** need ATC authorization to fly in **Class G** (uncontrolled) airspace or beneath the floor of overlying controlled airspace (such as below a 700-foot Class E floor) [S14].

## The Six Airspace Classes at a Glance

The U.S. National Airspace System (NAS) uses letters A through G (there is no Class F in the United States) [S15]:

| Airspace Class | Type | Typical Dimensions | ATC Authorization Needed for Part 107? |
|---|---|---|---|
| **Class A** | Controlled (IFR only) | 18,000 ft MSL to FL600 (60,000 ft) | Not applicable to standard Part 107 (far above 400 ft AGL) |
| **Class B** | Controlled (busiest major hubs, e.g., ATL, LAX, ORD) | Surface to ~10,000 ft MSL; shaped like an **upside-down wedding cake** (multiple concentric shelves) | **Yes** (within surface area or any shelf you enter) |
| **Class C** | Controlled (busy radar airports) | Inner core: **5 NM radius**, surface to 4,000 ft AGL; outer shelf: **10 NM radius**, 1,200 ft to 4,000 ft AGL | **Yes** inside the 5 NM surface core; **No** under the 1,200 ft outer shelf if you stay below 400 ft AGL in Class G |
| **Class D** | Controlled (smaller towered airports) | Typically **4 NM radius**, surface to **2,500 ft AGL** (varies by airport; shown in dashed blue) | **Yes** while the control tower is open (check Chart Supplement for part-time tower hours!) |
| **Class E** | Controlled (en route & transition airspace) | Starts at **surface** (dashed magenta), **700 ft AGL** (faded magenta vignette), **1,200 ft AGL** (blue vignette), or **14,500 ft MSL** | **Yes ONLY for surface Class E** (dashed magenta around an airport); **No** under 700 ft or 1,200 ft Class E floors |
| **Class G** | **Uncontrolled** | Surface up to the base of overlying Class E (700 ft AGL, 1,200 ft AGL, or 14,500 ft MSL) | **No** ATC authorization required |

**Crucial distinction on Class E:** Many students panic when they see a faded magenta ring on a sectional chart and think they need ATC authorization. Remember: a **faded magenta vignette** means Class E starts at **700 feet AGL**, so from the ground up to 699 feet AGL is **Class G (uncontrolled)**! Because your drone ceiling is 400 feet AGL, you are flying entirely in Class G and need **no ATC authorization** [S14][S15]. You need ATC authorization in Class E **only** when Class E reaches the **surface** (shown as a **dashed magenta line** around an airport) [S14].

## Part-Time Class D Towers

Some smaller Class D airports close their control towers overnight. When the tower closes, the airspace typically reverts to **Class E surface** (still needs ATC authorization) or **Class G** (no ATC authorization needed) [S15]. How do you know which one? Always check the **Chart Supplement U.S.** (formerly Airport/Facility Directory) or active NOTAMs.

## How to Get Airspace Authorization: LAANC vs. FAADroneZone

Never call an air traffic control tower by telephone to ask for routine Part 107 authorization—the FAA explicitly prohibits calling ATC facilities directly for airspace authorization [S14]. Instead, use one of two official electronic systems:

1. **LAANC (Low Altitude Authorization and Notification Capability):** Provides **near-real-time (instant)** automated airspace authorization at participating airports through FAA-approved UAS Service Suppliers (mobile/web apps). Each LAANC airport is overlaid with a **UAS Facility Map (UASFM)** grid showing maximum pre-approved altitudes in feet AGL (0, 50, 100, 150, 200, 250, 300, 350, or 400 ft). If your requested altitude is at or below the grid ceiling, approval arrives in seconds. If you need to fly higher than the grid ceiling (including in a **0-foot grid**), you can submit a **Further Coordination** request via LAANC (up to 90 days in advance) for manual ATC review [S14].
2. **FAADroneZone:** Used for controlled airports that do not yet participate in LAANC, or for complex airspace waivers. Manual review can take up to 90 days [S14].

## Special Use Airspace (SUA)

Beyond Classes A–G, the NAS contains six types of **Special Use Airspace** shown on sectional charts [S15]:

| SUA Type | Chart Prefix | Purpose | Can a Part 107 Pilot Fly Inside? |
|---|---|---|---|
| **Prohibited Area** | `P-` (e.g., `P-56` White House) | National security or welfare | **Never** (strictly prohibited) |
| **Restricted Area** | `R-` (e.g., `R-2508`) | Invisible/hazardous military activity (artillery, missiles, aerial gunnery) | **No** without permission from the **using or controlling agency** when active |
| **Warning Area** | `W-` | Similar to Restricted, but starting **3 NM off the U.S. coast** (international airspace) | Extreme caution; non-regulatory outside 12 NM, avoid when active |
| **Military Operations Area (MOA)** | Named (e.g., `EAGLE MOA`) | Non-hazardous military training (aerobatics, high-speed intercepts) | **Legally permitted** without clearance, but exercise **extreme vigilance** and check active times via FSS/NOTAMs |
| **Alert Area** | `A-` | High volume of pilot training or unusual aerial activity | Permitted with **extreme caution**; all pilots share see-and-avoid duty |
| **Controlled Firing Area (CFA)** | **NOT charted** | Hazardous ground/air activity halted immediately by ground spotters if any aircraft approaches | Spotters suspend activity automatically—no avoidance action required (that is why CFAs are not printed on charts!) |

**Exam favorite:** Why are **Controlled Firing Areas (CFAs)** not depicted on sectional charts? Because the military uses ground spotters/radar to **stop** firing whenever an aircraft approaches, so pilots do not need to avoid them [S15].

## Temporary Flight Restrictions (TFRs), NOTAMs, and Military Training Routes

- **TFRs:** Short-term airspace closures issued via **NOTAMs** (Notices to Air Missions) for VIP/Presidential movement, major sporting events (stadium TFRs: 3 NM radius, surface to 3,000 ft AGL, starting 1 hour before to 1 hour after MLB, NFL, NCAA Division I football, and major auto races), wildfires, disasters, and space launches. **Never** fly inside an active TFR without explicit authorization [S15].
- **Military Training Routes (MTRs):** High-speed, low-altitude military corridors marked as thin gray lines with arrows:
  - **IR** = Instrument Routes (flown under IFR regardless of weather).
  - **VR** = Visual Routes (flown under VFR).
  - **Numbering rule (classic exam question!):**
    - **4 digits** (e.g., `VR1251`) = route operates **at or below 1,500 feet AGL** (direct conflict zone for drones!).
    - **3 digits** (e.g., `IR204`) = route has at least one segment **above 1,500 feet AGL** [S15].
- **National Security Areas (NSAs):** Thick dashed magenta lines around sensitive sites (nuclear plants, military bases). Pilots are requested to avoid them voluntarily; the FAA may upgrade an NSA to a TFR at any time.

## Worked Example: Class C Outer Shelf and 400-Foot Ceiling

Suppose David (an invented pilot) is hired to inspect a warehouse **7 nautical miles** from a Class C primary airport. The Class C outer shelf at that location runs from **1,500 feet MSL to 4,300 feet MSL**, and the warehouse sits at **300 feet MSL** ground elevation. David plans to fly up to **350 feet AGL**. Does he need LAANC authorization?

Let's calculate in MSL:
- Warehouse ground = 300 ft MSL.
- Drone max altitude = 300 + 350 = **650 feet MSL**.
- Class C outer shelf floor = **1,500 feet MSL**.
- Since 650 ft MSL is well below the 1,500 ft MSL Class C floor, David is flying in **Class G** (or beneath overlying Class E if a 700-ft vignette is present). **No ATC authorization is required** [S14].

## Airspace Preflight Checklist

- Open a LAANC app or B4UFLY/UASFM to verify airspace class and exact grid altitude ceiling.
- Check active **NOTAMs and TFRs** (especially stadium TFRs, VIP TFRs, and wildfire TFRs) immediately before takeoff.
- Check Special Use Airspace (Prohibited, Restricted, MOA, Alert) and 4-digit MTRs (`VR`/`IR`) near your site.
- If inside Class B, C, D, or surface Class E, obtain written/digital **LAANC or FAADroneZone authorization** before spinning motors—never call the tower directly.

## Chapter 4 Summary

- ATC authorization (§ 107.41) is required in **Class B, C, D, and surface Class E**—never in Class G or beneath a 700 ft/1,200 ft Class E floor [S14].
- Use **LAANC** (instant up to UASFM grid ceiling) or **FAADroneZone**; do not telephone ATC [S14].
- **Prohibited** = never fly; **Restricted** = permission from controlling/using agency when active; **MOA/Alert** = extreme caution; **CFA** = not charted [S15].
- **MTRs:** 4 digits = at or below 1,500 ft AGL; 3 digits = includes segments above 1,500 ft AGL [S15].

## Chapter 4 Quiz

1. Under 14 CFR § 107.41, in which of the following airspaces is prior ATC authorization NOT required for a Part 107 flight at 300 feet AGL?
   - A) Within the lateral boundaries of surface Class E airspace designated for an airport
   - B) Underneath a Class E transition area whose floor begins at 700 feet AGL
   - C) Inside a Class D airport surface area while the tower is operating
2. You need to fly inside a Class C surface area where the UAS Facility Map shows a 200-foot ceiling, and your job requires 150 feet AGL. How should you request authorization?
   - A) Call the airport control tower on the telephone 30 minutes before flight
   - B) Request instant automated authorization through LAANC
   - C) No authorization is needed below 200 feet AGL
3. Why are Controlled Firing Areas (CFAs) not printed on VFR sectional charts?
   - A) They only exist above 18,000 feet MSL
   - B) Activities are suspended immediately by spotters whenever an aircraft approaches
   - C) They are open only to commercial drone operators
4. On a sectional chart, you see a Military Training Route labeled `VR1617`. What does the four-digit number tell you?
   - A) It operates at or below 1,500 feet AGL
   - B) It operates exclusively above 10,000 feet MSL
   - C) It is closed to all civilian aircraft permanently
5. Before flying inside an active Restricted Area (`R-2901`), what must a Remote PIC obtain?
   - A) Nothing; Restricted Areas are advisory only
   - B) Permission from the controlling or using agency
   - C) A Class B clearance from a nearby tower

### Answers

1. **B** — From the surface to 699 ft AGL beneath a 700-ft Class E floor is uncontrolled Class G airspace [S14][S15].
2. **B** — LAANC provides near-real-time automated approval at or below the UASFM grid ceiling [S14].
3. **B** — Spotters halt CFA activity whenever an aircraft approaches, so no avoidance is needed [S15].
4. **A** — Four-digit MTRs (`VR`/`IR`) operate entirely at or below 1,500 ft AGL [S15].
5. **B** — Entering an active Restricted Area requires authorization from the controlling or using agency [S15].
