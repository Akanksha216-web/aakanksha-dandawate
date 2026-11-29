# Decisions

## 1. The Visit
I would send the technician to **S07 Riverbend Farm** first. I considered four factors: severity of the suspected problem, number of affected channels, whether the problem is continuing, and whether a physical visit can resolve it more effectively than remote investigation.
S07 had damaged anemometer cups, which were replaced with a different-brand instrument on March 26. After the replacement, its wind-speed ratio relative to peer stations dropped from a previous seven-day baseline of 0.97 to 0.25, a reduction of approximately 74.2%. This is a substantial and sustained change.
During the one-hour visit, the technician should first verify the replacement instrument's model and output specifications against the logger configuration. Next, they should check its mounting, orientation, rotor movement, bearings, obstructions and wiring. Finally, its readings should be compared with a calibrated handheld or reference anemometer. A matching connector does not necessarily mean that the replacement instrument is measurement-compatible.
I considered the other stations as well. S06 has a six-hour timestamp discrepancy affecting the time alignment of all measurement channels, while S02 has a pressure shift following an uncalibrated pressure-board replacement. Both require attention, but S06 has a candidate retrospective timestamp correction, and S02's issue is limited to pressure. S05 has humidity readings above 100% that can be selectively excluded. S08 has missing and duplicated records, which require data handling rather than an immediate physical repair. The maintenance records for S01, S03 and S04 do not establish a comparable unresolved issue.
S06 is therefore my second priority and S02 my third. I believe S07 offers the greatest opportunity for useful physical investigation during the limited visit.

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