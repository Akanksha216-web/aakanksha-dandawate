# Decisions

## 1. The Visit
I would send the technician to S06 South Hills Fire Station first. To come to this decision, I considered the issue's severity, how many channels it affects, whether it is ongoing, and what a visit could establish.
After the battery replacement and reboot on March 24, S06 showed a six-hour timestamp difference across all channels. GPS records support the shift, which continues after reboot. Adding six hours to affected timestamps creates a continuous ten-minute timeline without duplicates. This raises a data-integrity concern.
During the one-hour visit, the technician should check the logger's clock, UTC and time-zone settings, and synchronisation after reboot. They should compare timestamps with GPS time and see whether the battery change or restart affected the clock. The adjustment is supported by the data, but must be verified before use. Original timestamps should be preserved separately.
I also considered the other stations. At S07, damaged anemometer cups were replaced with a different-brand instrument on March 26. Its wind-speed ratio against peer stations fell from a seven-day baseline of 0.97 to 0.25, a reduction of about 74.2%. S02 has a pressure shift after a replacement pressure board was fitted without calibration. Both need attention, but S07's issue affects wind measurements, while S02's is limited to pressure. At S05, humidity readings above 100% can be excluded from analysis. S08 has missing and duplicated records, requiring data handling rather than an immediate repair. Maintenance records for S01, S03 and S04 do not show another issue of similar urgency.
S07 is my second priority and S02 my third. S06 deserves the first visit because its timing issue affects every channel.

## 2. My Least Certain Call
My least certain decision is the proposed six-hour timestamp correction for S06.
The maintenance log records a battery replacement and reboot on March 24. GPS timestamps show an approximately six-hour difference after the transition. Adding six hours produces a continuous ten-minute timeline, starting March 1 at 00:00 UTC and ending April 11 at 23:50 UTC, without duplicate timestamps.
However, this does not establish the exact cause. The logger clock appeared correct on its screen, but its stored timestamps may have used a different time configuration. The most useful additional evidence would be the logger's recorded UTC and time-zone configuration immediately after the reboot. I would preserve the original timestamps and store corrected timestamps separately.

## 3. Where AI Was Wrong
1. **Treating a timestamp correction as confirmed cause:** The six-hour S06 adjustment fixes the timeline and is GPS-supported, but the actual cause, possibly a UTC configuration issue, remains unverified.
2. **Assuming a hardware fault:** S07's wind-speed drop after replacement does not prove a defective anemometer. Installation, wiring or logger settings may be responsible, so physical verification is needed.

## 4. Scaling to 500 Stations
For 500 stations, I would build an automated pipeline that:
1. **Validates incoming data** for missing values, duplicates, timestamp errors and invalid readings.
2. **Uses station-specific baselines** rather than applying the same thresholds everywhere.
3. **Considers maintenance records** such as sensor replacements, calibration and logger resets.
4. **Prioritises alerts** based on severity, persistence and confidence so technicians know where to focus.
5. **Maintains audit logs** of detected issues, actions taken and human approvals.

## 5. Manual Solar-Noon Estimate
Given:
- Station longitude = 105.146° W = -105.146° (east-positive convention)
- Equation of Time (EOT) ≈ -7.4 minutes
- Solar noon occurs when apparent solar time is 12:00.

Solar noon (UTC) = 12:00 - (4 × longitude) - EOT

= 12:00 - (4 × -105.146) - (-7.4)
= 12:00 + 420.584 minutes + 7.4 minutes
= 12:00 + 427.984 minutes
= 12:00 + 7 hours 7.984 minutes
= 19:08 UTC

Hence estimated solar noon ≈ 19:08 UTC.

**Comparison with the station data:**
From the S04 observations on March 20, 2025:
- Estimated solar noon: 19:08 UTC
- Maximum recorded GHI: 830 W/m² at 19:40 UTC
- Difference: 19:40 - 19:08 = 32 minutes
The maximum GHI occurred approximately 32 minutes after estimated solar noon.
This difference does not necessarily indicate a data-quality problem. Maximum GHI does not always occur exactly at solar noon because atmospheric conditions and cloud cover can affect incoming solar radiation.