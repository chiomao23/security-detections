<!--
  Linear task, ready to file.

  Field mapping:
    Title      Implement Chrome Remote Debugging Detection
    Priority   High  -> Linear priority = 2   (0 none, 1 urgent, 2 high, 3 medium, 4 low)
    Assignee   Chioma
    Team       Detection Engineering
    Labels     detection, security  (suggested)

  Everything below the marker is the description body.
-->

## Objective

Take the three Sigma rules covering Chrome remote-debugging cookie theft from unvalidated
logic to deployed, tuned detections. The rules are written; this task is the delivery work.

Origin: incident **IR-2025-0301-001**, where an attacker read live Azure AD session cookies
out of a running browser via its debugging interface and replayed them against the cloud.
No existing rule fired at any point in the chain.

## Scope

Three rules in `complex-analysis/detections/`:

| # | File | Level | Detects |
|---|---|---|---|
| 1 | `browser_remote_debugging_launch.yml` | high | Browser started with a remote debugging flag — **primary control** |
| 2 | `browser_debug_port_access_by_script.yml` | medium | Non-browser process connecting to a browser debug port |
| 3 | `browser_kill_restart_debug_flag.yml` | high | Browser killed then relaunched with the flag (`temporal_ordered`) |

**Out of scope** — the cloud-side replay detections (`aad_session_token_replay.yml`,
`aad_signin_anomalous_token.yml`) and Graph enumeration
(`graph_bulk_directory_enumeration.yml`). Those need Azure AD log onboarding and should be
tracked separately.

## Detection requirements

**R1 — Match the flag, never the port.** `9222` is only the documented Chromium default and
is attacker-selectable; `--remote-debugging-port=41337` achieves the same result. Rule 1 must
match on `--remote-debugging-port`, `--remote-debugging-pipe` and
`--remote-debugging-address`, and must **not** key on the literal string `9222`.

**R2 — Cover the whole Chromium family**, not just Chrome: `msedge`, `brave`, `opera`,
`vivaldi`, `chromium`.

**R3 — Survive binary renaming.** Match `OriginalFileName` alongside `Image|endswith`.
Verify the log pipeline actually populates `OriginalFileName` — several do not.

**R4 — No `ParentImage` filter in the shipped rule.** It is trivially spoofable and
`node.exe` is a plausible attacker parent, so filtering on it hands over a bypass. Use a
path-based allowlist for automation instead (see R6).

**R5 — Rule 3 requires backend correlation support.** `temporal_ordered` is not supported by
every Sigma backend. If unsupported, implement the kill→relaunch sequence natively in the
SIEM query language rather than dropping it — the cold-start constraint makes this the
highest-confidence signal of the three.

**R6 — Tune with a path and service-account allowlist, not process names.** Browser
automation (Puppeteer, Playwright, Selenium/ChromeDriver, Cypress) and IDE
"debug in browser" launches produce this exact event shape. Allowlist the automation-owned
browser binary path and known CI service accounts.

**R7 — Set severity honestly per environment.** Rule 1 is `high` for a general user fleet
where this flag has no legitimate cause. On a developer-heavy estate without R6 in place,
real precision is closer to `medium` — lower the level rather than leave it inflated.

## Validation checklist

All three rules currently carry `status: experimental` and **have never been tested against
telemetry** — no matching log source was available during the investigation. They are
unvalidated logic.

- [ ] `sigma check` passes on all three files
- [ ] Convert to the target backend; confirm every referenced field maps
      (`OriginalFileName`, `IntegrityLevel`, `Initiated` are the likely gaps)
- [ ] Generate the behaviour on a test host — launch Chrome with a **non-default** port and
      confirm rule 1 still fires (this is the R1 regression test)
- [ ] Confirm rule 2 fires when a script connects to the debug port
- [ ] Confirm rule 3's correlation works, or implement the native equivalent per R5
- [ ] Baseline rule 1 against 30 days of history; quantify developer-host volume
- [ ] Apply the R6 allowlist and re-measure
- [ ] Promote out of `experimental` and document the tuning decisions

## Acceptance criteria

- [ ] Rules 1–3 deployed and firing in production
- [ ] Rule 1 verified against a non-default debug port
- [ ] False-positive rate measured and documented, with the allowlist in place
- [ ] Severity set per R7 with the reasoning recorded
- [ ] Runbook entry: what an analyst should do when rule 1 fires — first check is the
      **`ParentImage` of the browser launch**, since that is what identifies whether the user
      was tricked into it or the attacker already had code execution

## Notes

- A companion GitHub issue covers adding the rules to the detections repo
  (`Add detection for T1539 (Cookie Theft via Debug Port)`). This task is deployment and
  validation, not authoring.
- Detection coverage for this incident currently averages 57.5% across the mapped techniques,
  with the entry vector uncovered entirely — see the coverage dashboard.
- Related unresolved item, not fixable by detection: the **initial access vector** for
  IR-2025-0301-001 was never identified. These rules detect the theft technique, not how the
  attacker reached the host.
