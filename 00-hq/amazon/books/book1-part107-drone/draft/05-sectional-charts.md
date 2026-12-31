# Chapter 5: Reading VFR Sectional Charts Like a Remote Pilot

Every Part 107 exam includes 5 to 10 questions that point you directly to a figure in the **Airman Knowledge Testing Supplement**—usually a VFR Sectional Chart excerpt [S19]. If you learn how to decode the colors, dashed lines, altitude fractions, and airport data blocks, these questions become guaranteed points.

## Decoding Airspace Lines and Colors

Every line color and dash pattern on a VFR sectional chart has one exact meaning [S15][S19]:

| Chart Symbol | Airspace Meaning | Floor |
|---|---|---|
| **Solid blue line** | Class B boundary (multiple concentric rings/shelves) | Given by blue fraction (e.g., `100/SFC` = surface to 10,000 ft MSL; `100/30` = 3,000 to 10,000 ft MSL) |
| **Solid magenta line** | Class C boundary (inner core + outer shelf) | Given by magenta fraction (e.g., `43/SFC` = surface to 4,300 ft MSL; `43/15` = 1,500 to 4,300 ft MSL) |
| **Dashed blue line** | Class D boundary | Surface up to the number in a **blue dashed box** (e.g., `[27]` = 2,700 ft MSL; `[-27]` = up to but **not including** 2,700 ft MSL) |
| **Dashed magenta line** | **Surface Class E** designated for an airport (or Class E extension to a Class D) | **Surface** (ATC authorization required under § 107.41!) |
| **Faded magenta vignette** (thick fuzzy purple band) | Class E transition area | **700 ft AGL** inside the shaded side; **1,200 ft AGL** outside (Class G from surface to 699 ft AGL) |
| **Faded blue vignette** | Class E starting at 1,200 ft AGL | **1,200 ft AGL** inside the shaded side; 14,500 ft MSL outside |
| **Solid magenta ring with "Mode C" text** | 30 NM Mode C Veil around a Class B primary airport | Transponder rule for manned aircraft; does **not** by itself create Class B surface airspace for drones |

**The golden rule of sectional chart altitude numbers:**
- Airspace ceilings and floors printed in fractions (`100/30`, `43/SFC`) and Class D boxes (`[27]`) are always in **hundreds of feet MSL** (Mean Sea Level), **NOT AGL**! Multiply by 100 to read them: `27` = 2,700 feet MSL [S15][S19].
- To convert any MSL ceiling to AGL at an airport, **subtract the airport's field elevation** (printed in the airport data block).

## Reading an Airport Data Block

Every airport on a sectional chart has a compact text block next to its symbol. Color immediately tells you one huge fact:
- **Blue airport symbol and text** = Airport has an **operating control tower** (Class B, C, or D).
- **Magenta airport symbol and text** = **Non-towered** airport (typically Class G or surface Class E) [S19].

Here is how to decode a typical towered airport data block line by line:

```
LINCOLN (LNK)
CT - 118.5 *   ATIS 118.05
1219 L 129   122.95
```

- **`LINCOLN (LNK)`**: Airport name and 3-letter FAA identifier.
- **`CT - 118.5 *`**: Control Tower frequency is 118.5 MHz. The **star (`*`)** means the tower operates **part-time** (check the Chart Supplement for hours). A **`C`** inside a solid circle next to a frequency marks the **CTAF** (Common Traffic Advisory Frequency) [S19].
- **`ATIS 118.05`**: Automated Terminal Information Service frequency (recorded weather and runway info). Non-towered airports often show **AWOS** or **ASOS** instead.
- **`1219`**: Field elevation in feet **MSL** (1,219 ft MSL).
- **`L`**: Runway lighting is available (an `*L` means lighting has limitations or is pilot-controlled; no `L` means no runway lights).
- **`129`**: Length of the **longest runway** in hundreds of feet (`129` = 12,900 feet; `45` = 4,500 feet).
- **`122.95`**: **UNICOM** frequency (non-government air/ground advisory station).
- **`RP 18`** (when present): **Right-hand traffic pattern** for Runway 18 (standard traffic is always left-hand unless `RP` is printed) [S15][S19].

## Obstacles, Towers, and Maximum Elevation Figures (MEF)

Drones operate down among obstacles, so the FAA regularly tests tower symbols [S19]:
- **Single inverted V (`^`)** = Obstruction under 1,000 feet AGL.
- **Tall inverted V with lightning/waves or tall spire** = Obstruction **1,000 feet AGL or higher**.
- **Two numbers beside every tower**, for example: `1549 (349)`
  - The **top/unparenthesized number (`1549`)** is the height of the tower top in feet **MSL**.
  - The **bottom/parenthesized number (`(349)`)** is the height of the tower in feet **AGL** [S19].
- **Watch for guy wires:** Tall broadcast towers often have nearly invisible steel guy wires extending hundreds of feet outward from the base—never fly tight circles around a tall antenna without inspecting anchor points first.
- **Maximum Elevation Figure (MEF):** Printed in large blue digits inside each 30-minute latitude/longitude quadrangle (for example, `3⁴`, meaning **3,400 feet MSL**). The MEF represents the highest terrain or obstacle in that quadrant plus a vertical safety buffer (rounded up to the nearest 100 feet) [S19].

## Latitude, Longitude, and Isogonic Lines

The exam frequently asks you to locate an airport or town given coordinates such as **47°40'N, 101°25'W** [S19]:
- **Latitude** runs east–west (horizontal lines) and increases as you move **north** (up) in the United States.
- **Longitude** runs north–south (vertical lines) and increases as you move **west** (left) in the United States! **Classic mistake:** Students count longitude from left to right and pick the wrong town. In the Western Hemisphere, 101°25'W is **west (left)** of 101°00'W!
- Each degree is divided into **60 minutes (`'`)**. Every tick mark along a latitude or longitude line equals **1 minute**, with longer ticks at 5- and 10-minute intervals and a major line every **30 minutes** [S19].
- **Isogonic lines** are dashed magenta lines labeled with values like `8°E` or `12°W`. They show **magnetic variation**—the difference between True North and Magnetic North—which affects runway headings and compass calibration.

## Worked Example: Complete Sectional Chart Drill

Suppose an exam question points to a fictional airport `OAKRIDGE (OKR)` inside a **dashed blue circle** with `[32]` printed inside the circle. The airport data block reads:

```
OAKRIDGE (OKR)
CT - 120.3 *   AWOS-3 135.225
720 L 58   122.95
```

Near the edge of the circle sits a tower labeled `1020 (300)`. Answer four classic exam questions:

1. **What airspace surrounds Oakridge, and how high does it go in AGL?**
   - Dashed blue circle = **Class D** airspace. `[32]` = **3,200 ft MSL**. Subtract field elevation (720 ft MSL): `3,200 - 720 = 2,480 ft AGL` [S15][S19].
2. **Does the control tower operate 24 hours a day?**
   - **No.** The asterisk (`*`) next to `CT - 120.3` indicates a **part-time** control tower [S19].
3. **How long is the longest runway?**
   - `58` × 100 = **5,800 feet** [S19].
4. **If you inspect the `1020 (300)` tower inside the Class D circle, can you fly to 700 ft AGL (300 + 400) automatically?**
   - **No!** Even though the tower is 300 ft AGL, it sits inside **Class D controlled airspace**. You must obtain **ATC authorization** (LAANC or FAADroneZone) and cannot exceed your authorized ceiling [S6][S14].

## Sectional Chart Reading Checklist

- Identify the airspace line around your exact launch point (solid blue = B, solid magenta = C, dashed blue = D, dashed magenta = surface E, shaded magenta = 700 ft E / Class G below).
- Convert every MSL floor/ceiling to AGL by subtracting local terrain or airport elevation.
- Read the nearest airport's tower status (blue vs. magenta, `*` part-time), CTAF, field elevation, longest runway, and any `RP` right-traffic notation.
- Note all nearby towers (`MSL (AGL)`), guy-wire hazards, and latitude/longitude ticks (remember longitude increases **left/west**).

## Chapter 5 Summary

- **Solid blue** = Class B; **solid magenta** = Class C; **dashed blue** = Class D; **dashed magenta** = surface Class E; **faded magenta vignette** = Class E at 700 ft AGL (Class G underneath) [S15][S19].
- Chart ceiling numbers (`[27]`, `43/15`) are **hundreds of feet MSL**; subtract field elevation for AGL [S19].
- Tower numbers: `unparenthesized = MSL`, `(parenthesized) = AGL`; **MEF** (`3⁴` = 3,400 ft MSL) shows highest feature + buffer in a 30-minute block [S19].
- Latitude increases **up (north)**; longitude increases **left (west)** in the U.S.; 1 degree = 60 minutes [S19].

## Chapter 5 Quiz

1. On a VFR sectional chart, a **dashed magenta** circle surrounds a non-towered airport. What airspace is inside that circle from the ground up?
   - A) Class G uncontrolled airspace
   - B) Surface Class E airspace (ATC authorization required under Part 107)
   - C) Class D airspace
2. A Class D airport has a field elevation of 1,100 feet MSL and shows `[36]` inside its dashed blue boundary. What is the ceiling of the Class D airspace in AGL?
   - A) 3,600 feet AGL
   - B) 2,500 feet AGL
   - C) 4,700 feet AGL
3. An obstruction on a sectional chart is labeled `1845 (410)`. How tall is the structure above the ground?
   - A) 1,845 feet AGL
   - B) 410 feet AGL
   - C) 1,435 feet AGL
4. In an airport data block, what does `CT - 119.7 *` indicate?
   - A) Control tower frequency 119.7 MHz, operating part-time
   - B) Automated weather frequency 119.7 MHz
   - C) Non-towered CTAF frequency 119.7 MHz, operating 24 hours
5. When plotting coordinates `38°20'N, 97°45'W` on a U.S. sectional chart, in which direction from `97°30'W` do you move to find `97°45'W`?
   - A) East (right) by 15 tick marks
   - B) West (left) by 15 tick marks
   - C) North (up) by 15 tick marks

### Answers

1. **B** — Dashed magenta around an airport marks surface Class E airspace, requiring ATC authorization [S14][S19].
2. **B** — `[36]` = 3,600 ft MSL minus 1,100 ft field elevation = 2,500 ft AGL [S19].
3. **B** — The parenthesized number `(410)` is the obstacle height in feet AGL; `1845` is MSL [S19].
4. **A** — `CT` is Control Tower and `*` denotes part-time tower operation [S19].
5. **B** — In the Western Hemisphere, longitude increases as you move west (left) [S19].
