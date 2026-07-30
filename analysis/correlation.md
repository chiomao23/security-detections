# Correlated Attack Chain

<!--
  Synthesis document. Inputs: endpoint.md, cloud.md, ../investigation-summary.md.

  PROVENANCE: the source for this chain is a narrative investigation summary
  (../investigation-summary.md), not raw telemetry. No log file in this
  workspace corresponds to the described activity. Confidence columns below
  read "Inferred" throughout for that reason — the chain is internally coherent
  but not yet evidenced.
-->

## Executive Summary

A browser session-hijacking chain was reported against a single user on 2025-03-01. Chrome was started with `--remote-debugging-port=9222`, which exposes an unauthenticated DevTools listener on localhost; PowerShell then used that listener to read live session cookies, which were exfiltrated at 14:35:22 and replayed against Azure AD at 14:45:00 to sign in as the victim. The attacker enumerated directory users and groups at 14:52:00 and took no further observed action.

The chain's significance is that it **defeats MFA without attacking MFA** — the stolen token represents an already-completed authentication, so replay produces a clean successful sign-in with no credential prompt and no second-factor challenge.

Two caveats qualify this entire document. First, **the intrusion's origin is unmapped**: nothing explains how the attacker came to launch Chrome with that flag, so 14:32:15 is the first *observed* event, not necessarily the first event. Second, **no underlying telemetry has been produced** for any step, and the attacker IP is in a reserved documentation range, which suggests this is exercise or sanitized data rather than a live incident.

## Assessment

| Field | Value |
|---|---|
| Incident scope | 1 user account, 1 workstation (host unnamed), 1 Azure AD tenant (unnamed) |
| Earliest observed activity | 2025-03-01 14:32:15 (**TZ unconfirmed**) — *first observed, likely not first actual* |
| Latest observed activity | 2025-03-01 14:52:00 (**TZ unconfirmed**) |
| Confirmed compromised accounts | 0 confirmed / 1 reported (UPN not recorded) |
| Confirmed affected hosts | 0 confirmed / 1 reported (hostname not recorded) |
| Overall confidence | **Low–Medium.** Narrative is coherent and technically sound; evidentiary basis is absent. |
| Data sources available | Endpoint: **none matching** (only an unrelated Mimikatz MemSSP sample). Cloud: **none**. |

## Join Keys

<!--
  The evidentiary basis for linking the two halves of this chain. It is mostly
  empty, and that is the headline finding of this document: the endpoint→cloud
  link is currently supported by narrative and timing alone.
-->

| Key type | Value | Seen in endpoint.md | Seen in cloud.md | Notes |
|---|---|---|---|---|
| Username | _unrecorded_ | ✗ (unnamed) | ✗ (unnamed) | **Strongest available join key, and it is missing from both sides.** Recovering the UPN is the highest-value next action. |
| IP address | 203.0.113.42 | ✗ | ✓ | **No overlap.** Cloud-side only; the endpoint exfil destination was never captured. |
| Session ID / token | _unrecorded_ | ✗ | ✗ | Would be decisive if recovered — same `sessionId` on two source IPs proves replay. |
| Timestamp (±15 min) | 14:35:22 → 14:45:00 | ✓ | ✓ | **The only populated join.** Ordering is causally correct; gap is 9m38s. Valid only if both timelines share a timezone. |

## Unified Timeline

<!-- Both sources interleaved. Source column lets any row be re-derived. -->

| # | Timestamp (2025-03-01, TZ unconfirmed) | Source | Actor | Event | Interpretation |
|---|---|---|---|---|---|
| — | _unknown_ | — | attacker | **MISSING: initial access / first code execution** | Unmapped. See Gaps #1. |
| 1 | 14:32:15 | endpoint | victim context | `chrome.exe --remote-debugging-port=9222` | DevTools listener opened on localhost:9222; cookie encryption at rest now irrelevant |
| 2 | 14:33:00 | endpoint | victim context | PowerShell connects to debugging endpoint | Browser's own control channel used to request session material |
| 3 | 14:35:22 | endpoint | attacker | Cookies extracted and exfiltrated | Destination **unrecorded** — significant gap |
| 4 | 14:45:00 | cloud | attacker @ 203.0.113.42 | Azure AD sign-in via replayed cookie | Success with no credential entry, no MFA challenge |
| 5 | 14:52:00 | cloud | attacker @ 203.0.113.42 | Azure AD user + group enumeration | Reconnaissance; no follow-on action observed |

## Attack Chain

<!--
  Stages the evidence actually supports. Initial Access is retained as an
  explicit unknown rather than deleted or filled with plausible filler — an
  unmapped entry vector is a finding in itself.
-->

### Stage 0 — Initial Access — **UNMAPPED**
- **What happened:** Unknown. No stage precedes the Chrome launch in any source document.
- **Evidence:** None. `ParentImage` of unified timeline #1 would resolve this.
- **ATT&CK:** Undetermined.
- **Confidence:** **Absent.** Treat the incident as having no established entry vector, and do not close it on this basis — the same access that launched Chrome may persist.

### Stage 1 — Execution
- **What happened:** Chrome launched with a debugging flag, then PowerShell driven against the resulting listener.
- **Evidence:** endpoint.md Timeline #1, #2 (both UNVERIFIED).
- **ATT&CK:** [T1059.001](https://attack.mitre.org/techniques/T1059/001/) PowerShell.
- **Confidence:** Inferred.

### Stage 2 — Credential Access
- **What happened:** Live session cookies read out of the running browser via the DevTools Protocol. Notably this required **no elevation and no DPAPI interaction** — the browser served decrypted cookies to a local client on request.
- **Evidence:** endpoint.md Timeline #2, #3; Finding 2 (UNVERIFIED).
- **ATT&CK:** [T1185](https://attack.mitre.org/techniques/T1185/) Browser Session Hijacking, [T1539](https://attack.mitre.org/techniques/T1539/) Steal Web Session Cookie.
- **Confidence:** Inferred.

### Stage 3 — Exfiltration (endpoint)
- **What happened:** Cookie material left the host at 14:35:22.
- **Evidence:** endpoint.md Timeline #3. Destination unrecorded.
- **ATT&CK:** Undetermined — cannot classify the channel (T1041 vs T1567) without the destination.
- **Confidence:** Inferred.

### Stage 4 — Cloud Pivot — *the endpoint→cloud hinge*
- **What happened:** The stolen cookie was replayed against Azure AD from 203.0.113.42, yielding an authenticated session as the victim without any authentication event.
- **Evidence:** cloud.md Timeline #1. **Link to Stage 3 rests on timing and narrative only** — no shared username, IP, or session identifier connects the two halves (see Join Keys).
- **ATT&CK:** [T1550.004](https://attack.mitre.org/techniques/T1550/004/) Web Session Cookie, [T1078.004](https://attack.mitre.org/techniques/T1078/004/) Cloud Accounts.
- **Confidence:** **Inferred — weakest link in the chain.**

### Stage 5 — Discovery
- **What happened:** Enumeration of Azure AD users and groups.
- **Evidence:** cloud.md Timeline #2.
- **ATT&CK:** [T1087.004](https://attack.mitre.org/techniques/T1087/004/) Cloud Account Discovery, [T1069.003](https://attack.mitre.org/techniques/T1069/003/) Cloud Groups.
- **Confidence:** Inferred.

## Consolidated IOCs

| Type | Value | Sources | Confidence |
|---|---|---|---|
| process / cmdline | `chrome.exe --remote-debugging-port=9222` | endpoint | Medium — behaviorally sound; port value itself is a weak pin |
| port (local) | `9222` | endpoint | Low — documented default, trivially changed |
| ip | 203.0.113.42 | cloud | **Invalid as a live IOC** — RFC 5737 TEST-NET-3, non-routable. Do not push to a blocklist. |
| user_agent | `Mozilla/5.0 (Windows NT 10.0; Win64; x64)…` | cloud | Low — truncated and generic; useful only versus the victim's baseline |

## ATT&CK Coverage

| Technique ID | Name | Endpoint | Cloud | TI report | Detection exists? |
|---|---|---|---|---|---|
| T1185 | Browser Session Hijacking | ✓ | — | — | No |
| T1539 | Steal Web Session Cookie | ✓ | — | — | No |
| T1059.001 | PowerShell | ✓ | — | — | No |
| T1550.004 | Use Alternate Auth Material: Web Session Cookie | — | ✓ | — | No |
| T1078.004 | Valid Accounts: Cloud Accounts | — | ✓ | — | No |
| T1087.004 | Account Discovery: Cloud Account | — | ✓ | — | No |
| T1069.003 | Permission Groups Discovery: Cloud Groups | — | ✓ | — | No |

<!--
  TI column is empty because ti-2025-03-01-campaign.md is still a stub — no
  external threat intel report has been ingested. It was intentionally left
  unpopulated rather than backfilled from this incident: that file is for
  external reporting, and filling it from our own findings would create a
  circular citation that looks like corroboration but is not.
-->

## Detection Opportunities

<!-- Hand-off to the detection-engineering skill. -->

All six written to `../detections/`. Rules follow the standards in the `detection-engineering` skill; every one is `status: experimental` because **none has been validated against telemetry** — no matching log source exists in this workspace (Gaps #5, #6).

| # | Behavior to detect | Log source | Technique | Sigma rule status |
|---|---|---|---|---|
| 1 | Any browser process spawned with `--remote-debugging-port` or `--remote-debugging-pipe`. **Match the flag, not `9222`** — the port is arbitrary. Also cover msedge, brave, opera (all Chromium). | Sysmon EID 1 / EDR process events | T1185 | ✓ `browser_remote_debugging_launch.yml` — **high** |
| 2 | Non-browser process (powershell, python, curl, node) making a localhost connection to a browser's debug port | Sysmon EID 3 | T1185 | ✓ `browser_debug_port_access_by_script.yml` — **medium** |
| 3 | `taskkill` / `Stop-Process` against a browser immediately followed by that browser restarting with a debug flag | Sysmon EID 1 | T1185 | ✓ `browser_kill_restart_debug_flag.yml` — **high** (temporal_ordered) |
| 4 | Azure AD sign-in success with no interactive credential entry and no MFA claim, from an IP with no prior history for that user | AAD SignInLogs | T1550.004 | ✓ `aad_signin_anomalous_token.yml` — **high** (**rescoped**, see below) |
| 5 | Same `sessionId` observed from two distinct source IPs or ASNs within a short window — **the highest-fidelity token-replay signal available** | AAD SignInLogs | T1550.004 | ✓ `aad_session_token_replay.yml` — **high** (value_count; **ASN not raw IP**, see below) |
| 6 | Bulk directory read (`/users`, `/groups`) by an account with no administrative role or prior Graph usage | MicrosoftGraphActivityLogs | T1087.004 | ✓ `graph_bulk_directory_enumeration.yml` — **medium** (event_count) |

<!--
  Two of the six opportunities as originally worded above could not be implemented
  literally. Both corrections are recorded here rather than silently applied, because
  the original wording is what a reviewer will check the rules against.
-->

**Correction to #5.** As worded above this counts *distinct source IPs*, which is too noisy to deploy: an Azure AD session legitimately survives a network change, so a laptop moving from office wifi to a phone hotspot, or any VPN reconnect, yields one `sessionId` on two IPs. The rule as written counts **distinct autonomous systems** instead, which absorbs DHCP churn and CGNAT within a network while still catching a session appearing from two unrelated ones. Mobile carrier↔wifi roaming remains a real false positive and needs carrier-ASN exclusions; the tuning path toward counting distinct *countries* is documented in the rule.

**Correction to #4.** "Success with no interactive credential entry and no MFA claim" describes **ordinary SSO** — `Previously satisfied` and `singleFactorAuthentication` appear on a large share of legitimate sign-ins, so a rule built on those fields alone has no discriminating power while firing on much of the tenant's daily traffic. The rule instead pins on Identity Protection's `anomalousToken` / `tokenIssuerAnomaly` risk detections, which exist for precisely this attack, and keeps the single-factor condition only as corroboration. **This requires Entra ID P2** — under P1 the risk fields are empty and the rule silently never fires, in which case #5 is the fallback since it needs only sign-in metadata.

**Deployment order.** #1 is the cheapest and stops the chain before any cookie leaves the host. #5 is what catches the same attack when #1 is evaded, since it keys on token *use* rather than theft. #3 is a higher-confidence subset of #1 (it will double-fire with it by design — route it to a higher-priority queue rather than suppressing #1, which is the rule that covers the cold-start case where no kill was needed). #2 and #6 are corroboration, not pages: #2 enumerates attacker-controlled ports and cannot be made complete, and #6's threshold of 200-in-5-minutes is an uncalibrated placeholder that must be baselined first.

## Response Notes

<!--
  Added beyond the original scaffold because the ordering in
  ../investigation-summary.md Recommendations is materially unsafe as written.
-->

**The summary's recommendations are correctly identified but wrongly ordered.** It lists password reset first and session revocation second. For session hijacking that ordering leaves the attacker in place:

- A password reset **does not invalidate an already-issued refresh or session token.** The attacker holds valid session material, not credentials — resetting the password changes something they never had and never needed.
- **`Revoke-MgUserSignInSession` (session/token revocation) is the control that actually evicts the attacker** and must come first, or at minimum simultaneously.
- Reset the password too, but understand it as protection against *future* credential use, not as containment of the current intrusion.
- Also missing from the recommendations: **audit for OAuth application consent grants** made by the account after 14:45:00. A consent grant survives session revocation and would silently re-establish access.
- Conditional Access on location/device is sound long-term, but note that CA policies are largely evaluated at token issuance; they will not by themselves stop replay of a token already issued. Pair with token protection / continuous access evaluation to make this class of attack materially harder.

## Gaps and Open Questions

| # | Gap | Data needed to close it |
|---|---|---|
| 1 | **Initial access vector entirely unmapped** — highest priority | `ParentImage` + `ParentCommandLine` for the 14:32:15 chrome.exe creation; endpoint telemetry from *before* 14:32:15 |
| 2 | Victim UPN and hostname unrecorded — blocks the username join key | Identify from either source; without it the endpoint→cloud link stays inferential |
| 3 | Cookie exfiltration destination unknown | Sysmon EID 3 for the PowerShell PID around 14:35:22 |
| 4 | Timezone of both timelines unconfirmed | Confirm endpoint events are UTC vs workstation-local, and the tenant's log timezone |
| 5 | No Azure AD log source available | Sign-in + audit + Graph activity export covering 14:00–16:00 |
| 6 | No endpoint log source matching this activity | The actual EVTX/EDR export; the on-disk Mimikatz sample is unrelated |
| 7 | Token replay not proven | `sessionId` from the 14:45:00 sign-in, compared against the victim's earlier legitimate sign-ins |
| 8 | "No data exfiltration" unsubstantiated | Exchange / SharePoint / Graph data-access logs for the session window |
| 9 | Attacker IP is in a reserved documentation range | Confirm whether this is exercise data or a sanitized writeup — determines whether the Response Notes are actionable or illustrative |
