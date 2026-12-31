# Chapter 6: Aviation Weather Theory, Stability, and Hazards

Weather questions account for 11% to 16% of the Part 107 exam, and they directly protect your aircraft in the real world [S2]. A 3-pound quadcopter has far less inertia and power margin than a Cessna 172—a sudden microburst, mountain wave, or morning radiation fog can end a commercial shoot in seconds. This chapter covers the physical atmosphere, stability, fog, fronts, and thunderstorms tested by the FAA [S16][S17].

## Standard Atmosphere and Density Altitude

The **International Standard Atmosphere (ISA)** at sea level is defined as [S16]:
- **Temperature:** **15°C (59°F)**
- **Atmospheric pressure:** **29.92 inches of mercury (inHg)** or **1013.2 millibars (hPa)**
- **Standard lapse rate (troposphere):** Temperature drops roughly **2°C (3.5°F) per 1,000 feet** of altitude gain; pressure drops roughly **1 inHg per 1,000 feet** in the lower atmosphere.

**Density altitude** is pressure altitude corrected for non-standard temperature (and humidity) [S16]. In plain English, it is the altitude the air **feels like** to your propellers.
- **High density altitude ("High, Hot, and Humid"):** High elevation, high temperature, low barometric pressure, and high humidity all make air **less dense (thinner)**. Because water vapor molecules are lighter than dry nitrogen and oxygen molecules, humid air is actually **less dense** than dry air!
- **Performance impact of high density altitude:** Propellers generate **less thrust** for the same RPM, motors draw **more current**, batteries drain faster, climb rate drops, and fixed-wing sUAS require longer takeoff rolls and higher true airspeed to avoid stalling [S16].
- **Low density altitude ("Low, Cold, and Dry"):** Dense air gives crisp propeller bite and strong climb performance (though cold temperatures reduce lithium-polymer battery voltage).

## Atmospheric Stability and Temperature Inversions

**Atmospheric stability** is the atmosphere's resistance to vertical air motion [S17]. The FAA tests the exact contrast between **stable** and **unstable** air:

| Characteristic | Stable Air | Unstable Air |
|---|---|---|
| Cloud type | **Stratiform** (flat, layered, sheet-like) | **Cumuliform** (puffy, vertical growth) |
| Turbulence | **Smooth** air | **Turbulent** (bumpy, convective) |
| Precipitation | **Steady**, continuous (drizzle/steady rain) | **Showery**, intermittent (heavy bursts) |
| Surface visibility | **Fair to poor** (haze, smoke, and fog trapped low) | **Good** (except inside blowing precipitation) |

**How to predict stability:** Cooling air from below (for example, warm air moving over a cold lake or cool ground at night) makes air **stable**. Heating air from below (sun baking a dark parking lot or cold air moving over a warm lake) makes air **unstable** [S17].

**Temperature inversion:** Normally, air cools as you climb. In a **temperature inversion**, a layer of **warmer air sits on top of cooler air** near the surface (most common on clear, calm nights as the ground radiates heat away) [S17]. An inversion acts like a lid:
- Air near the ground is very **stable**, trapping haze, smoke, and fog (poor visibility).
- **Wind shear** often develops right at the boundary of the inversion layer—smooth, calm air at takeoff can suddenly jump into 25-knot winds just 200 to 400 feet AGL!

## Clouds, Dew Point, and the Five Fog Types

**Dew point** is the temperature to which air must be cooled (at constant pressure) to become **100% saturated** with water vapor [S17]. When the **temperature–dew point spread** narrows to **5°F (about 2–3°C) or less** and is decreasing, expect **fog or low clouds** to form rapidly.

**Cloud base estimation formula (tested on the exam!):**
Because rising unsaturated air cools at ~4.4°F (2.5°C) faster than the dew point drops per 1,000 feet:
- **In Fahrenheit:** `Cloud base (ft AGL) ≈ ((Temp °F − Dew Point °F) / 4.4) × 1,000`
- **In Celsius:** `Cloud base (ft AGL) ≈ ((Temp °C − Dew Point °C) / 2.5) × 1,000` [S17]

Memorize the **five FAA fog types** and what creates each one [S17]:
1. **Radiation fog:** Forms on **clear, calm nights** over flat land when the ground cools rapidly by radiation, chilling the shallow moist air above it. Burns off quickly after sunrise.
2. **Advection fog:** Forms when **warm, moist air moves horizontally over a colder surface** (coastal areas, cool ocean currents, snowpack). Requires light to moderate wind (up to ~15 knots) and can persist day and night.
3. **Upslope fog:** Forms when moist, stable air is **forced up sloping terrain** (hills/mountains) and cools adiabatically to its dew point.
4. **Precipitation-induced (frontal) fog:** Forms when warm rain falls through a layer of cooler air near the ground and evaporates, saturating the lower air.
5. **Steam fog (sea smoke):** Forms when **cold, dry air moves over much warmer water** (autumn lakes or open ocean); rises like steam and often brings low-level turbulence and icing.

## Fronts, Thunderstorms, and Microbursts

A **front** is the boundary between two air masses of different densities (usually different temperatures). Every frontal passage brings a **wind shift** (always!), a pressure trough, and a temperature change [S17].
- **Cold front:** Fast-moving dense cold air wedges steeply under warm air → rapid vertical lifting → **cumuliform clouds, gusty winds, thunderstorms, squall lines**, followed by clearing skies and good visibility.
- **Warm front:** Warm air glides gently over retreating cold air → **stratiform clouds, steady rain/drizzle, low ceilings, poor visibility**.

### Thunderstorm Life Cycle (3 Stages — Guaranteed Exam Topic)

To form, every thunderstorm requires **three ingredients**: **(1) sufficient moisture, (2) an unstable lapse rate, and (3) a lifting action** [S17]. Once triggered, it passes through three distinct stages:

1. **Cumulus stage:** Characterized by **continuous updrafts**—the cloud builds vertically with little or no rain reaching the ground yet.
2. **Mature stage:** Begins the moment **precipitation reaches the surface**. Contains **both strong updrafts and violent downdrafts** side by side. This is the **most hazardous stage**—maximum turbulence, hail, lightning, gust fronts, and wind shear.
3. **Dissipating stage:** Characterized by **predominantly downdrafts** that cut off the warm moist inflow; rain tapers off and the anvil top spreads out [S17].

### Microbursts and Structural Icing

- **Microburst:** A small, intensely concentrated convective downdraft, typically less than 1 to 2.5 miles across and lasting only **5 to 15 minutes**, yet capable of vertical downdrafts up to **6,000 feet per minute (fpm)** and sudden horizontal wind shifts up to **45 knots** (a 90-knot headwind-to-tailwind swing) [S17]. Never fly a drone anywhere near a thunderstorm or virga (rain evaporating before hitting the ground).
- **Structural icing:** Requires **(1) visible liquid moisture** (clouds, fog, freezing rain/drizzle) and **(2) aircraft surface temperature at or below 0°C (32°F)** [S17]. Ice on small drone propellers destroys airfoil lift and adds asymmetric mass within seconds, causing violent vibration or total loss of thrust.

## Worked Example: Estimating Cloud Base and Stability

Suppose an airport reports surface temperature **72°F** and dew point **61°F** under a clear morning sky, with light 4-knot winds.

1. **Temperature–dew point spread:** `72 − 61 = 11°F`.
2. **Estimated convective cloud base:** `(11 / 4.4) × 1,000 = 2,500 feet AGL` [S17].
3. **Part 107 cloud clearance check:** Since Part 107 requires staying **500 feet below clouds**, a 2,500-foot cloud base leaves up to 2,000 feet AGL—well above our 400-foot ceiling [S6].
4. **What if temperature is 60°F and dew point is 58°F (spread = 2°F)?** Cloud base is `(2 / 4.4) × 1,000 ≈ 454 feet AGL`—meaning you **cannot** legally fly even at 50 feet AGL under a 454-foot ceiling because 500 feet below 454 feet is below the ground! Stay grounded until the spread widens.

## Weather Theory Preflight Checklist

- Check local temperature, dew point, and spread (if spread ≤ 5°F / 3°C, watch for fog or low ceilings).
- Check elevation + temperature for **high density altitude**; reduce payload and reserve extra battery margin.
- Scan radar for convective buildup, virga, or approaching cold fronts; stay at least 20 NM away from severe thunderstorms.
- Watch for low-level wind shear on clear, calm mornings (nocturnal temperature inversion) or near buildings/treelines.

## Chapter 6 Summary

- ISA sea level = **15°C (59°F)** and **29.92 inHg**; high density altitude = **high, hot, humid** → reduced thrust and shorter battery life [S16].
- **Stable air** = stratiform clouds, smooth air, steady rain, poor visibility; **unstable air** = cumuliform clouds, turbulence, showers, good visibility [S17].
- **Thunderstorm ingredients:** moisture + unstable lapse rate + lifting action; **stages:** cumulus (updrafts), mature (precipitation starts + updrafts & downdrafts = worst), dissipating (downdrafts) [S17].
- **Microbursts** reach **6,000 fpm** downdrafts and last 5–15 minutes; **structural icing** requires visible moisture + ≤ 0°C [S17].

## Chapter 6 Quiz

1. Which combination of atmospheric conditions produces the HIGHEST density altitude and poorest drone climb performance?
   - A) Low elevation, cold temperature, high pressure, dry air
   - B) High elevation, hot temperature, low pressure, high humidity
   - C) High elevation, cold temperature, high pressure, dry air
2. Which set of characteristics is associated with **stable** air?
   - A) Cumuliform clouds, turbulence, good visibility, and showery precipitation
   - B) Stratiform clouds, smooth air, fair-to-poor visibility, and steady precipitation
   - C) Towering cumulus, microbursts, and hail
3. What type of fog forms on clear, calm nights when the ground cools rapidly and chills the moist air directly above it?
   - A) Advection fog
   - B) Radiation fog
   - C) Upslope fog
4. Which stage of a thunderstorm begins when precipitation starts reaching the ground and contains both strong updrafts and violent downdrafts?
   - A) Cumulus stage
   - B) Mature stage
   - C) Dissipating stage
5. If surface temperature is 68°F and dew point is 59.2°F, approximately how high is the convective cloud base?
   - A) 1,000 feet AGL
   - B) 2,000 feet AGL
   - C) 4,400 feet AGL

### Answers

1. **B** — High, hot, low-pressure, humid air is the least dense (highest density altitude) [S16].
2. **B** — Stable air resists vertical movement, yielding stratiform clouds, smooth air, steady rain, and trapped haze/poor visibility [S17].
3. **B** — Radiation fog forms from nocturnal radiational cooling under clear, calm skies [S17].
4. **B** — The mature stage begins with precipitation at the surface and is the most hazardous stage [S17].
5. **B** — `(68 − 59.2) / 4.4 × 1,000 = 8.8 / 4.4 × 1,000 = 2,000 ft AGL` [S17].
