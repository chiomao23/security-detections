<!--
  Issue body prepared for the security-detections repo.
  Create with:
    gh issue create --repo <owner>/security-detections \
      --title "Add detection for T1539 (Cookie Theft via Debug Port)" \
      --body-file complex-analysis/github-issue-T1539.md \
      --label enhancement --label detection-gap
  Everything below the marker is the issue body.
-->

## Summary

Add endpoint detection for session cookie theft carried out through a Chromium browser's
remote debugging interface. This gap was identified during incident **IR-2025-0301-001**,
where an attacker read live Azure AD session cookies out of a running browser and replayed
them against the cloud, and no existing rule fired at any point in the chain.

The attack is worth detecting specifically because it **defeats MFA without attacking MFA**.
A stolen session token represents an authentication that has already completed, so replaying
it produces a clean successful sign-in with no password prompt and no second-factor
challenge. Failed-logon and credential-misuse alerting is structurally blind to it.

It also needs no elevation and never touches the encrypted on-disk cookie store: when a
browser is started with `--remote-debugging-port`, it serves *decrypted* session material to
any local client that asks, so DPAPI protection is never engaged.

## Detection logic

Three rules, forming the endpoint half of the chain. Rule 1 is the primary control.

### Rule 1 — browser started with a remote debugging flag (primary)

`detections/browser_remote_debugging_launch.yml` — level **high**

```yaml
title: Chromium Browser Started With Remote Debugging Enabled
id: 2014caa2-b097-4af9-b73c-06639c0421e5
status: experimental
references:
    - https://attack.mitre.org/techniques/T1185/
    - https://attack.mitre.org/techniques/T1539/
    - https://chromedevtools.github.io/devtools-protocol/
tags:
    - attack.credential-access
    - attack.t1539
    - attack.collection
    - attack.t1185
logsource:
    category: process_creation
    product: windows
detection:
    selection_browser:
        - Image|endswith:
            - '\chrome.exe'
            - '\msedge.exe'
            - '\brave.exe'
            - '\opera.exe'
            - '\vivaldi.exe'
            - '\chromium.exe'
        - OriginalFileName:
            - 'chrome.exe'
            - 'msedge.exe'
            - 'brave.exe'
            - 'opera.exe'
            - 'vivaldi.exe'
    selection_flag:
        CommandLine|contains:
            - '--remote-debugging-port'
            - '--remote-debugging-pipe'
            - '--remote-debugging-address'
    condition: selection_browser and selection_flag
fields:
    - CommandLine
    - ParentImage
    - ParentCommandLine
    - User
    - ProcessId
    - IntegrityLevel
level: high
```

### Rule 2 — non-browser process on the debug port (supporting)

`detections/browser_debug_port_access_by_script.yml` — level **medium**

Catches the client half: the process that actually pulls the cookies out.

```yaml
logsource:
    category: network_connection
    product: windows
detection:
    selection:
        Initiated: true
        DestinationIp:
            - '127.0.0.1'
            - '::1'
        DestinationPort: [9222, 9223, 9224, 9225, 9226, 9227, 9228, 9229]
    filter_main_browser:
        Image|endswith:
            - '\chrome.exe'
            - '\msedge.exe'
            - '\brave.exe'
            - '\opera.exe'
            - '\vivaldi.exe'
            - '\chromium.exe'
    condition: selection and not filter_main_browser
```

### Rule 3 — browser killed, then relaunched with the flag (high confidence)

`detections/browser_kill_restart_debug_flag.yml` — level **high**, `temporal_ordered`

The debug flag only takes effect on a **cold** browser start. If the user already has a
browser open — which on a normal workstation they usually do — the attacker must terminate
it first. That makes the ordered pair a much stronger signal than either event alone, and it
explains the victim-visible symptom of the browser closing unexpectedly.

```yaml
correlation:
    type: temporal_ordered
    rules:
        - e9193fd8-b4ac-4284-abe1-9be4415fa318   # browser terminated
        - 2014caa2-b097-4af9-b73c-06639c0421e5   # started with debug flag
    group-by:
        - Computer
        - User
    timespan: 5m
```

## Design decisions worth preserving in review

- **Match the flag name, never the port number.** `9222` is only the documented Chromium
  default and is attacker-selectable — `--remote-debugging-port=41337` achieves exactly the
  same result. A rule keyed to `9222` is evaded by typing a different number. This is also
  why rule 2 is explicitly *supporting*: it has to enumerate ports, so it can never be
  complete.
- **`OriginalFileName` alongside `Image`**, so renaming the binary does not defeat the match.
- **No `ParentImage` filter enabled by default.** It is trivially spoofable and `node.exe` is
  a plausible attacker parent, so filtering on it hands over an easy bypass. The
  automation-parent filter is present but commented out, with a path-based allowlist
  documented in `falsepositives` as the preferred alternative.
- **`--remote-debugging-pipe` is the weaker indicator of the three.** It communicates over
  inherited file descriptors rather than a TCP listener, so it is not reachable from off the
  host, and it is the variant legitimate automation prefers. If false-positive volume needs
  cutting, drop the pipe match and keep the port match rather than weakening the rule
  elsewhere.

## False positives

Browser automation is the dominant source and will produce sustained volume on developer, QA
and CI hosts — Puppeteer, Playwright, Selenium/ChromeDriver, Cypress, plus IDE
"debug in browser" launch configurations. Rule 2 additionally collides with Node.js
development on port 9229.

Mitigation is a path-based allowlist keyed to the automation-owned browser binary and known
CI service accounts — **not** process or parent name, since names are the easiest thing to
spoof.

Note on severity: rule 1 is `high` for a general user fleet, where this flag has no
legitimate cause on an interactive workstation. On a developer-heavy estate without the
allowlist in place, honest precision is closer to `medium` and the level should be lowered
rather than left inflated.

## Validation status — please read before merging

**None of these rules has been tested against telemetry.** All three carry
`status: experimental` because no matching log source was available during the
investigation. They are unvalidated logic, not proven detections.

Before promoting to `status: test` or `stable`:

- [ ] Run `sigma check` on all three files
- [ ] Convert to the target backend and confirm field names map (`OriginalFileName` and
      `IntegrityLevel` are not populated by every pipeline)
- [ ] Generate the behaviour on a test host and confirm rule 1 fires
- [ ] Confirm rule 3's `temporal_ordered` correlation is supported by the backend
- [ ] Baseline rule 1 against 30 days of history to size developer-host volume
- [ ] Decide whether the automation-parent filter is needed for this estate

## Acceptance criteria

- [ ] Rules 1–3 added under `detections/`
- [ ] Rule 1 fires on `chrome.exe --remote-debugging-port=<any port>` and on the
      `msedge`/`brave`/`opera`/`vivaldi`/`chromium` equivalents
- [ ] Rule 1 does **not** key on the literal string `9222`
- [ ] False-positive allowlist documented for this environment's automation hosts
- [ ] Validation checklist above completed and rules promoted out of `experimental`

## Related

- Incident **IR-2025-0301-001** — Azure AD session hijacking via browser remote debugging
- Cloud-side counterpart, not covered by this issue: **T1550.004** (Use Alternate
  Authentication Material: Web Session Cookie). T1539 covers *stealing* the cookie;
  T1550.004 covers *using* it. Session-identifier reuse across unrelated networks is the
  highest-fidelity signal for the replay half and should be tracked separately.
- Unresolved in the incident: the **initial access vector**. Nothing established how the
  browser came to be launched with the flag, so these rules cover the theft technique but
  not the entry point.

## References

- [T1539 — Steal Web Session Cookie](https://attack.mitre.org/techniques/T1539/)
- [T1185 — Browser Session Hijacking](https://attack.mitre.org/techniques/T1185/)
- [Chrome DevTools Protocol](https://chromedevtools.github.io/devtools-protocol/)
