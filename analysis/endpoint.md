# Endpoint Analysis

<!--
  Owner: endpoint-analyst agent (.claude/agents/endpoint-analyst.md)
  Sections mirror that agent's declared "Output Format".

  PROVENANCE WARNING — read before relying on this document.
  Content below is transcribed from an investigation summary supplied by the
  analyst, NOT derived from a log file in this workspace. The only endpoint
  sample on disk is:
    mcp-hayabusa/samples/CA_Mimikatz_Memssp_Sysmon11.evtx
  which is a Mimikatz MemSSP credential-theft capture and contains no Chrome
  remote-debugging activity. It is therefore NOT the source of these findings.
  Every "Evidence" field below is marked UNVERIFIED until raw events are
  attached. Do not promote this to a confirmed finding on this basis alone.
-->

## Metadata

| Field | Value |
|---|---|
| Log source(s) | **Unknown / not supplied** — findings transcribed from narrative summary |
| Channel(s) present | _Presumed Sysmon (EID 1 process creation); unconfirmed_ |
| Event count | _Unknown_ |
| Time range covered | 2025-03-01 14:32:15 – 14:35:22 (**timezone unstated**) |
| Host(s) | _Not identified in source summary_ |
| Analyst | Chioma |
| Analysis date | 2026-07-30 |

<!--
  Timezone is genuinely unresolved and it matters: the endpoint window
  (14:32–14:35) and the cloud window (14:45–14:52) are ~10 minutes apart. If one
  set is local and the other UTC, the causal ordering of the whole chain changes.
  Resolve before treating the unified timeline in correlation.md as settled.
-->

## Timeline

| # | Timestamp (2025-03-01, TZ unconfirmed) | Event ID | Host | User | Description | Evidence |
|---|---|---|---|---|---|---|
| 1 | 14:32:15 | _Sysmon 1 (presumed)_ | _unknown_ | _victim, unnamed_ | `chrome.exe` launched with `--remote-debugging-port=9222` | UNVERIFIED |
| 2 | 14:33:00 | _Sysmon 1 / 3 (presumed)_ | _unknown_ | _victim, unnamed_ | PowerShell accessed the Chrome debugging endpoint (localhost:9222) | UNVERIFIED |
| 3 | 14:35:22 | _unknown_ | _unknown_ | _victim, unnamed_ | Session cookies extracted and exfiltrated | UNVERIFIED |

## Findings

### 1. Authentication Events
<!-- 4624 logon type/source IP, 4672 special privileges, 4625 brute-force patterns. -->

- **Finding:** Not assessed — no Windows Security channel data supplied.
- **Confidence:** _n/a_
- **Evidence:** _n/a_
- **Note:** This is the gap that hides how the attacker first obtained execution on the host. See Questions #1.

### 2. Process Execution
<!-- Sysmon Event 1 chains, LOLBins, encoded PowerShell, injection indicators. -->

- **Finding:** Chrome was launched with `--remote-debugging-port=9222`, exposing an unauthenticated DevTools Protocol listener on localhost. A PowerShell process then connected to that listener ~45 seconds later and retrieved cookie material via the DevTools `Network.getAllCookies` capability.
- **Confidence:** **Medium** (downgraded from the summary's High — the behavior described is coherent and internally consistent, but no raw event, command line, PID, or parent process has been produced.)
- **Evidence:** UNVERIFIED. Required to confirm: full `CommandLine` and `ParentImage` for both the chrome.exe and powershell.exe creations, plus a Sysmon EID 3 network connection to 127.0.0.1:9222.
- **Why this matters:** `--remote-debugging-port` is the pivot of the whole intrusion. It bypasses Chrome's at-rest cookie encryption entirely — DPAPI never comes into play, because the browser itself serves the decrypted cookies to any local client that asks.

### 3. Persistence
<!-- Sysmon Event 13 registry writes, scheduled tasks, service installs. -->

- **Finding:** None reported in the source summary. Whether persistence was absent or simply not examined is unclear.
- **Confidence:** _n/a — not assessed_
- **Evidence:** _n/a_

### 4. Lateral Movement Indicators
<!-- Remote service creation, PsExec-like patterns, WMI execution. -->

- **Finding:** No host-to-host lateral movement reported. The observed pivot is endpoint → cloud (see correlation.md Stage 4), not endpoint → endpoint.
- **Confidence:** _n/a — not assessed_
- **Evidence:** _n/a_

### 5. Out-of-Place Browser Executions
<!-- Browsers launched with flags a human user would not normally pass. -->

- **Finding:** **Positive.** `--remote-debugging-port=9222` is not a flag an ordinary user passes, and no mainstream launcher, shortcut, or update mechanism sets it. Its presence on an interactive user's workstation is anomalous on its own and warrants alerting regardless of what follows it.
- **Confidence:** **High** — the flag is self-evidently anomalous if the process event is genuine.
- **Evidence:** UNVERIFIED (same event as Finding 2).
- **Detection note:** Port 9222 is the documented default, so a rule keyed to `9222` alone is trivially evaded with any other port. Match on the flag name, not the value. See correlation.md Detection Opportunities.

## IOCs

<!-- Type vocabulary kept aligned with cloud.md and the TI file so tables join in correlation.md. -->

| Type | Value | Context | First seen | Last seen |
|---|---|---|---|---|
| process / cmdline | `chrome.exe --remote-debugging-port=9222` | Exposes unauthenticated DevTools listener | 14:32:15 | — |
| port (local) | `9222` | DevTools Protocol listener; **default value, weak indicator** | 14:32:15 | — |

<!--
  Deliberately NOT listed as endpoint IOCs:
  - 203.0.113.42 — that is a cloud-side sign-in IP, and belongs to cloud.md.
    There is no evidence in the summary that this address was ever contacted
    from the endpoint.
  - The exfiltration destination is unrecorded. That is a gap, not an absence.
-->

## ATT&CK Techniques

| Technique ID | Name | Evidence | Confidence |
|---|---|---|---|
| [T1185](https://attack.mitre.org/techniques/T1185/) | Browser Session Hijacking | Chrome driven via its own debugging interface to surrender live session material | Medium |
| [T1539](https://attack.mitre.org/techniques/T1539/) | Steal Web Session Cookie | Cookies retrieved from the browser and exfiltrated | Medium |
| [T1059.001](https://attack.mitre.org/techniques/T1059/001/) | Command and Scripting Interpreter: PowerShell | PowerShell used as the client against the debugging endpoint | Medium |

<!--
  T1185 was absent from the source summary but is arguably the more precise
  primary technique here: the attacker did not read a cookie store from disk,
  they hijacked the live browser session through its own control channel.
  T1539 remains valid as the objective; T1185 is the procedure.
-->

## Questions / Gaps

<!-- Phrased as concrete, answerable checks — these feed cloud.md and correlation.md. -->

1. **How was `chrome.exe` launched with that flag?** This is the single most important open question and the summary does not address it. Retrieve the `ParentImage` of the 14:32:15 process creation. A parent of `explorer.exe` implies user action (social engineering, malicious shortcut, or a poisoned .lnk); a parent of `powershell.exe`, `cmd.exe`, `wscript.exe`, or an Office process implies prior code execution — which would mean the intrusion began earlier than 14:32:15 and the Initial Access stage is entirely unmapped.
2. **Was an already-running Chrome instance killed first?** The flag only takes effect on a cold start, so an attacker typically has to terminate the existing browser. Look for a preceding `taskkill`/`Stop-Process` against chrome.exe — its presence would raise confidence in deliberate attacker action considerably.
3. **Where did the cookies go?** No exfiltration destination is recorded. Pull Sysmon EID 3 for the PowerShell PID around 14:35:22 to identify the remote address, then check whether that address relates to 203.0.113.42.
4. **Which user and host?** Neither is named. Without the UPN, the username join key in correlation.md cannot be populated, and the endpoint↔cloud link stays inferential.
5. **What is the actual log source?** Findings must be re-derived from raw events before this document supports any external reporting.
