# NW04.1 stability fix: bounded wash time recovery

This is the follow-up to the NW04.1 editor-hang review. It changes
only live wash time recovery in `ANearshoreWash`. It does not change
NW04 or NW04.1 maps, materials, cameras or the wash movement model,
and it does not start NW04.2.

Git was on `master` at `852fd96` (`NW04.1: NEARSHORE WATER OPTICS`)
when the fix began. The only unrelated uncommitted file was the
review record `docs/NW041_REVIEW_DIAGNOSTICS.md`. No plugin was
enabled.

Diagnostic scripts and logs from this fix live under
`MyProject/Saved/NativeWaterLab_NW041_stability/`. They are not
production assets.

## Root cause

The review findings were re-checked against the code before any edit.

`ANearshoreWash::Tick` calls `StepWash`. Before this fix, `StepWash`
treated a water-time change larger than 0.20 s as a jump and called
`ResimulateToTime`. That function resets the wash and integrates from
`t = 0` at 30 Hz on the game thread.

Commandlet timings from the review were about 44 ms per second of
wash history:

| Water time | NW04 | NW04.1 |
| --- | --- | --- |
| 8 s | 348 ms | 349 ms |
| 32 s | 1.40 s | 1.42 s |
| 64 s | 2.86 s | 2.83 s |

After about 5 s of history, one reconstruction already lasted longer
than 0.20 s. The next sample was then another jump, so the editor
could cascade through multi-second rebuilds. Alt-tab, unfocus
throttling and screenshot capture created those jumps. Returning to
NW04.1 after the water clock froze at 43.655 s and later jumped to
68.069 s took 2986 ms on the game thread.

`Integrate` already clamped motion to 0.05 s. The unbounded cost was
the history replay, not the per-step integrate.

`ResimulateToTime` is still present. Capture tools call it so stills
remain repeatable. Live `StepWash` no longer calls it.

## Chosen recovery strategy

The live path now drops missed time instead of replaying it.

On every water-time change, `StepWash` calls `RecoverToTime`:

1. If water time moved backwards by more than 1 ms, keep the last
   front and wetness and run one `Integrate` with `Dt = 0`. That
   re-anchors the waterline to the new wave phase.
2. Otherwise run one `Integrate` at the current water time.
   `Integrate` still clamps motion to 0.05 s, so a hitch cannot
   create a growing catch-up backlog.
3. If the skipped forward time is larger than 0.05 s, decay wetness
   that is no longer under the film by `exp(-skipped / DryTauSeconds)`.
   Cells still under the film stay wet.

Ordinary frames with a water-time change of 0.05 s or less keep the
previous integrate path. The last valid front is preserved across a
hitch. The waterline is resampled at the current native wave phase,
so the wash stays joined to the ocean after recovery.

This is the simplest of the three candidate recoveries. Fixed-step
catch-up would still grow with hitch length unless a step cap dropped
time anyway. Full reinitialisation from the current wave phase would
discard a valid front on every ordinary hitch.

No asynchronous simulation or extra thread was added.

## Maximum recovery cost

A live `StepWash` now does at most:

- one 667 × 233 integrate
- one optional wetness decay over the same grid
- one state-texture upload

That cost does not depend on wash history length. The acceptance
limit used in these tests was 40 ms. Measured recovery stayed in the
ordinary 2–5 ms band.

`ResimulateToTime` can still reconstruct from `t = 0` if a capture
tool calls it. That path is no longer on the editor tick.

## Before and after measurements

| Case | Before | After |
| --- | --- | --- |
| Focused NW04 / NW04.1 wash step | 2.2–4.8 ms | 2.2–5.3 ms |
| 0.50 s hitch, then reconstruction | 1090–1259 ms, then cascade | 2.2–2.5 ms |
| Unfocus return after frozen clock | 2986 ms at 68 s history | 2.4–2.8 ms after 6–27 s jumps |
| Explicit +10 s water-time jump | would replay from `t = 0` | 2.50 ms NW04, 2.49 ms NW04.1 |
| NW01 focused tick | about 8 ms | about 8 ms |

A game-thread `sleep` of 0.50 s, 2.00 s or 10.00 s did not itself
advance editor water time, because `GetWaterTimeSeconds` advances
from tick `DeltaTime`. After each sleep, the next throttled tick
still jumped water time by about 0.40 s. That jump is above the old
0.20 s threshold. After the fix those recoveries stayed at 2.2–2.9 ms.

## Test results

All maps were opened in Unreal Editor 5.9. Maps were not saved.

### Focused operation

- NW01 focused ticks stayed about 8 ms. There is no wash actor.
- NW04 focused wash steps stayed 2.2–3.4 ms over 8 s.
- NW04.1 focused wash steps stayed 2.2–3.1 ms over 8 s.

### Artificial hitches

0.50 s, 2.00 s and 10.00 s game-thread sleeps were injected on NW04
and NW04.1. After every hitch the editor resumed ordinary 2–4 ms wash
steps. No reconstruction spike and no cascade appeared.

### Water-time jumps

`r.Water.OverrideWavesTime` jumped water time forward by 0.50 s,
2.00 s and 10.00 s on both wash maps.

| Map | Jump | Recovery `wash_ms` | Front change |
| --- | --- | --- | --- |
| NW04 | +0.50 s | 2.492 | −1.0 cm |
| NW04 | +2.00 s | 2.427 | +1.8 cm |
| NW04 | +10.00 s | 2.496 | −3.0 cm |
| NW04.1 | +0.50 s | 2.470 | −1.4 cm |
| NW04.1 | +2.00 s | 2.534 | +2.1 cm |
| NW04.1 | +10.00 s | 2.491 | −3.0 cm |

The last front was preserved. A 10 s history replay would have moved
the front by much more than a few centimetres. The waterline
re-anchored to the new phase.

A backwards jump to 1.000 s recovered in 2.466 ms on NW04 and
2.255 ms on NW04.1. The front stayed in place.

### Unfocus and resume

Alt-tab itself is not required. Unfocusing the editor reproduced the
review clock behaviour: slate ticks throttled to 125 ms and editor
water time froze.

- NW04.1 froze at 56.482 s, then jumped to 83.499 s on return.
  Recovery was 2.433 ms. The front moved 4.8 cm.
- A second NW04.1 cycle froze at 123.605 s and returned at
  129.896 s in 2.521 ms.
- A third NW04.1 cycle froze at 142.821 s. The editor became
  interactive again immediately on return.
- NW04 froze at 55.360 s, then jumped to 78.994 s on return.
  Recovery was 2.838 ms. The front moved 5.6 cm.
- NW01 unfocus throttled ticks to 125 ms. Return restored the
  editor immediately. There is no wash actor. The monitor ended
  during the unfocused interval, so post-return NW01 ticks were
  confirmed by the interactive editor rather than a later log line.

Repeated unfocus/resume on NW04.1 did not start a reconstruction
cascade. After recovery the wash remained joined to the ocean, with
a wet band along the beach.

### Screenshot while unfocused

A 1280 × 720 high-res screenshot was requested at the end of the
NW04.1 monitor while the editor was unfocused. The PNG completed
about 22 s later, after the editor was focused again:

`MyProject/Saved/NativeWaterLab_NW041_stability/shots/nw041_after_monitor.png`

The capture is intact. The wash is joined to the ocean. The request
did not start wash reconstruction, and the editor accepted viewport
clicks after return. An unfocused high-res capture can still wait
until the editor presents again. That wait is no longer amplified by
wash history replay.

### Map lifecycle, Play and stop

- Closing NW04.1 by loading NW01 took 0.095 s. NW01 had no wash actor.
- Reopening NW04.1 took 0.099 s. Wash steps resumed at 2.4 ms.
- Play on NW04.1 found the wash actor and kept steps at 2.2–3.6 ms.
- Stop returned to the editor map. Wash steps continued at 2.2–3.7 ms.

## Wetness after skipped time

Covered film stays wet. Uncovered wetness decays for the skipped
interval using the map's `DryTauSeconds` (5.5 s on NW04, 28 s on
NW04.1). After the measured 10 s jump and the 24–27 s unfocus jumps,
residual wet sand remained along the beach and did not stay frozen
at the pre-hitch value. Very long skips drive uncovered wetness
toward dry instead of leaving a stale sheet.

## Remaining limitations

- Live recovery does not replay missed wash motion. After a long
  skip the front can lag the historically correct position until
  advance and drain catch up. The waterline still matches the
  current wave phase.
- Capture tools still call `ResimulateToTime`. A manual call from
  the editor can still reconstruct history on the game thread.
- Unfocused high-res screenshot capture can still wait for the
  editor to present. That is a capture wait, not the wash hang.
- The review horizon band on native Water is unchanged.
- NW04.2 has not started.

## Stop

This stability fix stops here for review. NW04.2 has not started.
Nearshore visual architecture was not changed.
