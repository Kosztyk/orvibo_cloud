# Hitachi RAR-2P2 / HomeMate profile 11232

## Scope and hardware report

Contributor: Carlos (@matexdj). Identified remote: Hitachi RAR-2P2 from owner-supplied photographs; indoor-unit model unknown. HomeMate virtual AC type/subtype/profile: `5 / 2 / 11232`, AllOne Pro hub type `67`.

The contributor confirmed that all exposed controls worked from his experimental Home Assistant bedroom card: on/off, heat, cool, dry, fan-only, temperature changes and automatic/low/medium/high fan. Targets exposed by the profile are 16–32 °C. This is owner-reported physical validation, not instrumented capture or exhaustive testing of every combination. The adaptation to the current upstream code has offline tests; it has not been installed for a separate live upstream test.

Auto operating mode, swing, sleep, timers and presets are not implemented. This profile must not be used as a fallback for arbitrary Hitachi remotes. Fan-only uses the protocol's fixed 27 °C field. The initial operating mode is unset; setup and refresh do not send IR. A cloud acknowledgement is assumed state, not measured AC feedback.

## Code and validation

`hitachi_264.py` encodes the 33-byte, LSB-first AC264 frame with inverted byte pairs at 38 kHz. The exact profile registration reuses the existing IR transport. Existing device profiles, authentication, manifest version and release workflows are unchanged.

`tests/test_hitachi_profile.py` checks the OFF reference frame, 272 active-state combinations, exact profile matching, passive defaults and unsupported controls. `tests/test_hitachi_climate.py` checks setup, routing, state transitions and failures through the upstream climate platform using the existing mocked Home Assistant harness. These are offline checks and do not replace physical validation.

Protocol and fixture references:
- https://github.com/crankyoldgit/IRremoteESP8266/blob/master/src/ir_Hitachi.h
- https://github.com/crankyoldgit/IRremoteESP8266/blob/master/src/ir_Hitachi.cpp
- https://github.com/crankyoldgit/IRremoteESP8266/discussions/1684

The encoder is conservatively treated as LGPL-2.1-only, with upstream notices and the existing bundled license retained. See THIRD_PARTY_NOTICES.md. No independent clean-room authorship is claimed.

## Upstream adaptation checks (2026-12-14)

Base: `c64d3b8` on `Kosztyk/orvibo_cloud/main`. The 10 added Hitachi tests pass, including the 272-state encoder matrix and climate command-path checks. Python compilation passes.

The full Windows suite ran 150 tests with the same six failures reproduced on the unchanged base (140 tests): four failures derive from the existing root/bundled README mismatch, and two TLS server-fixture tests report `ConnectionAbortedError(10053)` while rejecting a peer. The static repository check likewise reports the pre-existing README mismatch. This contribution adds the same Hitachi text to both README files and preserves the existing differences. No full-suite or fresh-install pass is claimed for this upstream adaptation.

## Distribution and privacy

Distribution remains withdrawn. This contribution contains no client certificate, private key, account details, household/device identifiers, photographs or complete diagnostics. It does not resolve the authentication requirements for new installations. Personal dashboard code is excluded.

Contributor support: [Buy Me a Coffee — Carlos (@matexdj)](https://buymeacoffee.com/matexdj).
