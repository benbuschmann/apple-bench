# Finding: one tool-calling prompt sends Apple's on-device model service into a ~190 GB memory runaway (macOS 27.2)

**Status:** reproduced 4 times on 2026-11-10 (12:03–12:36 PT), M3 Max with 128 GB, macOS 27.2 (26B123), AFM 3 Core Advanced via `fm serve`.

## What happens

- The prompt is BFCL `parallel_multiple`: "Can you help me with a few things? First, I need to update my user information in the CustomerInfo database…", sent with 4 tools.
- `TGOnDeviceInferenceProviderService` (user `_modelmanagerd`) starts growing at about **1 GB/s**: 12 → 30 → 49 → 68 → … → 188 GB in 4 minutes.
- macOS hits critical memory pressure. Every other on-device request fails with `Not executed due to current system state ["CriticalMemoryPressure"]` or `Insufficient system resources (13)`.
- After about 4–5 minutes the request returns `FoundationModels.LanguageModelError error -1`, or macOS kills the service at about 190 GB and relaunches it.
- **Hanging up does not stop it.** With fm-proxy's 60 s tool timeout, the client disconnected at 60 s and the service kept growing at the same rate.
- The user cannot kill the service (it runs as `_modelmanagerd`); it takes `sudo killall TGOnDeviceInferenceProviderService`.
- Peak seen in Activity Monitor: 165.2 GB (screenshot, 12:1x), and 205 GB in `top` at 12:25.

Other prompts with many parallel tool calls answered normally (2–20 s). This prompt triggered the runaway every time it was sent (4/4).

## Reproduce

```bash
curl -s localhost:1976/v1/chat/completions -H 'content-type: application/json' \
  -d @knowledge/findings/repro/fm-crash-customerinfo.json
# then watch: top -o mem   (TGOnDeviceInferenceProviderService)
```
Warning: this will take the Mac to critical memory pressure within about 2 minutes. Have `sudo killall TGOnDeviceInferenceProviderService` ready.

## Mitigation in apple-bench

- `bench/data/fm-crash-triggers.txt` lists the prompt.
- `bin/fm-proxy --crash-triggers` answers it locally with an empty `finish_reason: "length"` reply, so it's scored as a BFCL failure.
- The proxy's tool-request wall-clock limit (`--tool-timeout`, 60 s) remains as a backstop, but it does not stop the leak.
- `~/.local/state/apple-bench/tg-watchdog.sh` stops the 20B runs if the service goes above 40 GB.

**The 3B does not have it (tested 2026-11-11 06:35 PT).** The same request went straight to `fm serve` on the M1 Max (64 GB, macOS 27.2, AFM 3 Core) and came back as a normal tool call (`update_user_info`) in 5.3 s. TGOnDeviceInferenceProviderService stayed at ~185 MB over 8 minutes of 10-second samples, with 96% of memory free (`results/m1-crash-test.log`). Its BFCL run on the same 1,240 prompts also completed without incident. So the runaway is specific to AFM 3 Core Advanced (20B).
