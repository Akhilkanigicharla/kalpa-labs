# Chapter 7: Decoding METARs, TAFs, and Aviation Weather Briefings

Every Part 107 exam puts raw **METAR** and **TAF** text blocks on screen and asks you to read wind, visibility, cloud ceilings, or forecast changes—and decide whether a Part 107 flight is legal [S2][S15]. Once you learn the fixed left-to-right order of a METAR, you can decode any report in 15 seconds.

## Part 107 Weather Minimums (§ 107.51)

Before decoding any report, lock in the two legal weather minimums for Part 107 [S6]:
- **Minimum flight visibility:** **3 statute miles (3SM)** as observed from the control station.
- **Minimum cloud clearance:** **500 feet below** clouds and **2,000 feet horizontally** from clouds.

**What counts as a cloud ceiling?** Only **Broken (`BKN`)**, **Overcast (`OVC`)**, or **Vertical Visibility (`VV`, obscured sky)** counts as an official ceiling [S15][S17]. Scattered (`SCT`) and Few (`FEW`) clouds are **not** ceilings—though you still must maintain 500 feet below and 2,000 feet horizontally from **any** cloud!
- Example: If a METAR reports `OVC008` (overcast at 800 feet AGL), your maximum legal altitude is `800 − 500 = 300 feet AGL` (not 400 feet!) [S6].
- Example: If a METAR reports `BKN004` (broken at 400 feet AGL), `400 − 500 = -100` → **you cannot legally fly** under that layer at all!

## Decoding a METAR Group by Group

A **METAR** (Aviation Routine Weather Report) is an **actual observation** issued once per hour (usually around 53–55 minutes past the hour). A **SPECI** is an unscheduled special report issued when weather changes sharply between hourly reports [S15][S17].

Read this real-style METAR from left to right:

```
METAR KDEN 261453Z 31014G22KT 10SM -RA FEW012 BKN025 OVC040 08/04 A2988 RMK AO2 PK WND 31026/1441 SLP114
```

| Token | Plain-English Meaning |
|---|---|
| `METAR` | Routine hourly observation (`SPECI` = special mid-hour update) |
| `KDEN` | 4-letter ICAO station ID (continental U.S. stations start with `K` + 3-letter code = Denver) |
| `261453Z` | Day **26** of the month at **14:53 Zulu (UTC)** |
| `31014G22KT` | Wind **from 310° True** at **14 knots**, **gusting to 22 knots** (`00000KT` = calm; `VRB04KT` = variable at 4 kt) |
| `10SM` | Prevailing visibility **10 statute miles** (`1/2SM` = half statute mile; `M1/4SM` = less than 1/4 SM) |
| `-RA` | Present weather: **Light (`-`) Rain (`RA`)** (`+` = heavy; no sign = moderate) |
| `FEW012 BKN025 OVC040` | Sky condition in **hundreds of feet AGL**: Few at 1,200 ft, **Broken at 2,500 ft (ceiling)**, Overcast at 4,000 ft |
| `08/04` | Temperature **8°C**, Dew Point **4°C** (`M` before digits = minus/below zero, e.g., `M02/M06` = −2°C / −6°C) |
| `A2988` | Altimeter setting **29.88 inHg** |
| `RMK AO2 PK WND ...` | **Remarks:** `AO2` = automated station **with precipitation discriminator** (`AO1` = without); Peak wind from 310° at 26 kt at 14:41Z; Sea-level pressure `1011.4 hPa` |

**Critical wind rule:** Written METAR/TAF winds are given in **True North**, while spoken tower/ATIS/AWOS winds are given in **Magnetic North**. (Memory aid: *"If you read it, it's True; if you hear it, it's Magnetic."*) [S15]

## Essential METAR Weather Codes to Memorize

| Code | Meaning | Code | Meaning |
|---|---|---|---|
| `BR` | Mist (visibility 5/8 to 6 SM) | `FG` | Fog (visibility < 5/8 SM) |
| `HZ` | Haze | `FU` | Smoke |
| `RA` | Rain | `DZ` | Drizzle |
| `SN` | Snow | `GR` | Hail (≥ 1/4 inch) |
| `TS` | Thunderstorm | `SH` | Showers (e.g., `SHRA` = rain showers) |
| `FZ` | Freezing (e.g., `FZRA` = freezing rain) | `VC` | In the vicinity (5–10 SM from station, e.g., `VCTS`) |
| `SKC` / `CLR` | Sky clear / Clear below 12,000 ft AGL | `VV003` | Indefinite ceiling, vertical visibility 300 ft AGL |

## Decoding a TAF (Terminal Aerodrome Forecast)

A **TAF** is a **forecast** for a **5-statute-mile radius** around a major airport, usually valid for **24 or 30 hours**, issued four times daily (0000Z, 0600Z, 1200Z, 1800Z) [S15][S17].

Read this sample TAF:

```
TAF KATL 261120Z 2612/2712 24010KT 6SM BR BKN010
  FM261500 26012G20KT P6SM SCT025
  TEMPO 2619/2622 2SM TSRA BKN008CB
  PROB30 2704/2708 1SM FG OVC004
```

- **`2612/2712`**: Valid from the **26th at 1200Z** to the **27th at 1200Z** (24 hours).
- **`P6SM`**: Visibility **greater than (Plus) 6 statute miles**.
- **`FM261500`**: **From** the 26th at 1500Z, rapid permanent change to winds 260° at 12 kt gusting 20 kt, visibility > 6 SM, scattered clouds at 2,500 ft AGL.
- **`TEMPO 2619/2622`**: **Temporary** fluctuations between 1900Z and 2200Z (each lasting less than 1 hour): 2 SM visibility in thunderstorm with rain (`TSRA`) and broken **cumulonimbus (`CB`)** at 800 ft AGL.
- **`BECMG 2616/2618`** (when present): **Becoming**—gradual change taking place over that 2-hour window.
- **`PROB30 2704/2708`**: **30% probability** between 0400Z and 0800Z of 1 SM visibility in fog and overcast at 400 ft AGL.
- **`WS020/24045KT`** (when present): **Non-convective Low-Level Wind Shear** at **2,000 feet AGL**, wind from 240° at 45 knots! (Classic exam question!) [S17]

## Official Weather Sources and Briefings

Where should a Part 107 pilot get authoritative weather? [S15][S17]
- **Aviation Weather Center (AWC)** / `1800wxbrief.com` (Leidos Flight Service) — standard, abbreviated, and outlook briefings.
- **AWOS / ASOS / ATIS** — live automated airport weather broadcasts (check airport data blocks on sectional charts).
- **PIREPs (`UA` = routine, `UUA` = urgent):** Pilot Weather Reports from manned aircraft in flight—the **only** source that directly confirms actual in-flight icing, turbulence, and cloud tops.
- **AIRMETs & SIGMETs:**
  - **AIRMET Sierra** = IFR conditions & mountain obscuration.
  - **AIRMET Tango** = Moderate turbulence & sustained surface winds ≥ 30 kt.
  - **AIRMET Zulu** = Moderate icing.
  - **SIGMET / Convective SIGMET** = Severe weather hazardous to **all** aircraft (severe icing, severe turbulence, thunderstorms, hail, volcanic ash).

## Worked Example: Legal vs. Illegal Flight from a METAR

Suppose an exam question gives you this METAR at your job site airport:

```
METAR KOKC 261352Z 18009KT 2 1/2SM BR FEW006 OVC007 12/11 A3002
```

Can you legally launch a Part 107 flight at 150 feet AGL? Check **both** § 107.51 weather rules:
1. **Visibility:** `2 1/2SM` (2.5 statute miles) < **3 SM minimum** → **ILLEGAL** [S6].
2. **Cloud clearance:** `OVC007` = overcast ceiling at 700 ft AGL, and `FEW006` = few clouds at 600 ft AGL. 500 feet below 600 ft AGL = 100 ft AGL (and 500 ft below 700 ft AGL = 200 ft AGL). Even if visibility were 3 SM, flying at 150 ft AGL would violate cloud clearance beneath `FEW006`!
3. **Temp/Dew Point:** `12/11` (1°C spread) confirms fog/mist is active and slow to clear. Decision: **Delay flight until visibility ≥ 3 SM and clouds lift.**

## Weather Briefing Checklist

- Pull the latest **METAR/SPECI** and **TAF** for the nearest reporting airport.
- Verify visibility **≥ 3 SM** and lowest cloud base ≥ planned altitude + **500 ft** (plus 2,000 ft horizontal clearance).
- Check wind speed and **gust spread** (`G` value) against your drone's maximum wind-resistance rating.
- Check for `WS` (low-level wind shear), `CB` (cumulonimbus), `TS`, `FZ`, and active Convective SIGMETs or AIRMET Tango.

## Chapter 7 Summary

- Part 107 weather minimums: **3 SM** visibility, **500 ft below** and **2,000 ft horizontally** from clouds [S6].
- METAR cloud heights are in **hundreds of feet AGL**; ceilings are `BKN`, `OVC`, or `VV`; winds in text are **True North** [S15][S17].
- TAF covers a **5-SM radius** for 24–30 hours; `FM` = rapid permanent change, `TEMPO` = temporary (< 1 hr), `BECMG` = gradual, `WS020/24045KT` = wind shear at 2,000 ft AGL [S17].
- `UUA` = Urgent PIREP; **AIRMET Sierra/Tango/Zulu** = IFR/Turbulence/Icing; **SIGMET** = severe hazard to all aircraft [S15].

## Chapter 7 Quiz

1. A METAR reads: `METAR KDSM 141654Z 29012G19KT 4SM -SHRA BKN008 OVC015 11/09 A2995`. What is the maximum legal altitude AGL for a Part 107 flight here?
   - A) 400 feet AGL
   - B) 300 feet AGL
   - C) 800 feet AGL
2. In the METAR above, what does `29012G19KT` mean?
   - A) Wind blowing toward 290° magnetic at 12 mph, gusting 19 mph
   - B) Wind from 290° true at 12 knots, gusting to 19 knots
   - C) Wind from 29° true at 12 knots, gusting to 19 knots
3. In a TAF, what does the group `WS015/21040KT` indicate?
   - A) Weather station 015 reports 40-knot surface winds
   - B) Low-level wind shear at 1,500 feet AGL with wind from 210° at 40 knots
   - C) Visibility of 1.5 statute miles in snow showers
4. What geographic area does a Terminal Aerodrome Forecast (TAF) cover?
   - A) A 5-statute-mile radius around the airport
   - B) A 25-nautical-mile radius around the airport
   - C) The entire state
5. Which weather advisory warns of **moderate icing**?
   - A) AIRMET Sierra
   - B) AIRMET Tango
   - C) AIRMET Zulu

### Answers

1. **B** — `BKN008` is a broken ceiling at 800 ft AGL; 500 ft below clouds = 300 ft AGL max [S6][S17].
2. **B** — Written METAR winds are direction **from** in True North, speed in knots, `G` = gusts [S15].
3. **B** — `WS015` = wind shear at 1,500 ft AGL, wind from 210° at 40 knots [S17].
4. **A** — A TAF applies to a 5-statute-mile radius around the reporting airport [S15].
5. **C** — AIRMET **Z**ulu = icing (think "free**z**ing"), **T**ango = **t**urbulence, **S**ierra = IFR/mountain obscuration [S15].
