# Cloud Analysis

<!--
  Owner: cloud-analyst agent (.claude/agents/cloud-analyst.md)
  Sections mirror that agent's declared "Output Format".

  PROVENANCE WARNING — read before relying on this document.
  No Azure AD sign-in or audit export exists in this workspace. Everything below
  is transcribed from a narrative investigation summary supplied by the analyst.
  No CorrelationId, SessionId, SignInLogId, or audit record has been produced for
  any claim. Treat all findings as UNVERIFIED.
-->

## Metadata

| Field | Value |
|---|---|
| Log source(s) | **None on disk** — findings transcribed from narrative summary |
| Tenant ID | _Not identified in source summary_ |
| Time range covered | 2025-03-01 14:45:00 – 14:52:00 (**timezone unstated**) |
| Export format | _n/a — no export supplied_ |
| Analyst | Chioma |
| Analysis date | 2026-07-30 |

<!--
  Note on the attacker IP: 203.0.113.42 falls inside 203.0.113.0/24, which is
  TEST-NET-3, reserved for documentation by RFC 5737. It is not globally
  routable and cannot be a real attacker source address. This strongly suggests
  the summary describes a tabletop exercise, lab simulation, or sanitized
  writeup rather than a live intrusion. Flagged prominently because it changes
  what the Recommendations section is for — see correlation.md.
-->

## Timeline

| # | Timestamp (2025-03-01, TZ unconfirmed) | Operation | User / UPN | Source IP | Location | App | Result |
|---|---|---|---|---|---|---|---|
| 1 | 14:45:00 | Sign-in using stolen session cookie | _victim, unnamed_ | 203.0.113.42 | _not recorded_ | _not recorded_ | Success |
| 2 | 14:52:00 | Directory enumeration — users and groups | _victim, unnamed_ | 203.0.113.42 _(presumed)_ | _not recorded_ | _not recorded_ | Success |

## Findings

### 1. Authentication Anomalies
<!--
  Unusual location/device, impossible travel, failed-then-success, token replay,
  and a single user appearing across multiple OSes or user agents.
-->

- **Finding:** A successful sign-in occurred from 203.0.113.42 at 14:45:00 using session material stolen from the endpoint. The defining characteristic is that **no authentication actually took place** — a valid session token was replayed, so the sign-in shows success with no password prompt and, critically, **no MFA challenge**. MFA was not bypassed by defeating it; it was bypassed by arriving after it.
- **Confidence:** **Medium.** Coherent and consistent with the endpoint activity, but no sign-in log record, CorrelationId, or token identifier has been produced. Downgraded from the summary's High.
- **Evidence:** UNVERIFIED. To confirm, pull the `SignIns` record for 14:45:00 and check: `authenticationDetails` (expect no interactive credential entry), `mfaDetail` (expect empty), `sessionId` — and then test whether that same `sessionId` appears on earlier legitimate sign-ins from the victim's real IP. **A shared sessionId across two different source IPs is the single strongest available proof of token replay.**
- **Not assessed:** Impossible travel and failed-then-success cannot be evaluated without the victim's baseline sign-in history.

### 2. Privilege Changes
<!-- Role assignments, group membership changes, app consent grants, service principal edits. -->

- **Finding:** None reported. Given that enumeration occurred at 14:52:00, the absence of any follow-on role assignment or consent grant is notable — it is consistent with an intrusion caught during reconnaissance, before the attacker acted on findings.
- **Confidence:** _Low — "not reported" is not the same as "did not occur."_
- **Evidence:** _n/a — audit log not supplied._
- **Required check:** Query `AuditLogs` for `Add member to role`, `Add app role assignment`, `Consent to application`, and `Add service principal` for the full window and the hours following 14:52:00. Consent grants matter most here: an OAuth grant would give the attacker access that survives the session revocation recommended below.

### 3. Resource Access
<!-- Unusual application access, sensitive data access, configuration changes. -->

- **Finding:** Azure AD directory enumeration of users and groups at 14:52:00. The summary states "no evidence of data exfiltration (yet)" — accurate as to business data, though note the directory contents themselves were read, and the endpoint timeline already records cookie exfiltration at 14:35:22.
- **Confidence:** **Medium** for the enumeration; the negative finding on data exfiltration is **unsubstantiated** — no Exchange, SharePoint, or Graph data-access logs were reviewed.
- **Evidence:** UNVERIFIED. Enumeration via Graph would appear in `MicrosoftGraphActivityLogs` (`/users`, `/groups` requests); via a portal session it appears in sign-in logs against the Azure portal app ID.
- **Caution:** "No evidence of exfiltration" should not be reported as "no exfiltration" while the logs that would show it have not been examined.

### 4. Correlation Points
<!-- The three join keys, recorded explicitly even where values are unavailable. -->

- **Usernames also seen on endpoint:** **Cannot populate.** The victim is unnamed in both documents. This is the most damaging single gap in the investigation — see correlation.md Join Keys.
- **Timestamps aligning with endpoint activity:** Cookie exfiltration at 14:35:22 precedes the cloud sign-in at 14:45:00 by 9 minutes 38 seconds. The ordering is causally correct and the interval is operationally plausible. **Contingent on both timelines sharing one timezone**, which is unconfirmed.
- **IP addresses seen in both sources:** **No overlap.** 203.0.113.42 appears only cloud-side. The endpoint's exfiltration destination was never recorded, so the two sources share no network indicator. The endpoint→cloud link therefore rests on timing and narrative, not on a shared IP.

## IOCs

| Type | Value | Context | First seen | Last seen |
|---|---|---|---|---|
| ip | 203.0.113.42 | Source of cookie-replay sign-in and enumeration. **RFC 5737 documentation range — non-routable, cannot be a live attacker IP.** | 14:45:00 | 14:52:00 |
| user_agent | `Mozilla/5.0 (Windows NT 10.0; Win64; x64)…` | Truncated in source; as given it matches virtually every Windows Chrome/Edge client and **has no standalone detection value** | 14:45:00 | — |

<!--
  The user-agent is retained only because the cloud-analyst spec calls out
  "users who utilize multiple operating systems, or user agents" as an anomaly
  class. Its value here is comparative, not atomic: it is useful ONLY if the
  full string differs from the victim's normal client. On its own it is noise.
-->

## ATT&CK Techniques

| Technique ID | Name | Evidence | Confidence |
|---|---|---|---|
| [T1550.004](https://attack.mitre.org/techniques/T1550/004/) | Use Alternate Authentication Material: Web Session Cookie | Sign-in completed by replaying a stolen session cookie, with no credential entry or MFA | Medium |
| [T1078.004](https://attack.mitre.org/techniques/T1078/004/) | Valid Accounts: Cloud Accounts | Attacker operated as the legitimate victim identity | Medium |
| [T1087.004](https://attack.mitre.org/techniques/T1087/004/) | Account Discovery: Cloud Account | Enumeration of Azure AD users and groups at 14:52:00 | Medium |
| [T1069.003](https://attack.mitre.org/techniques/T1069/003/) | Permission Groups Discovery: Cloud Groups | Group enumeration specifically, as distinct from user enumeration | Low |

<!--
  T1550.004 was missing from the source summary and is the technique that most
  precisely describes the cloud-side action. T1539 (in endpoint.md) covers
  STEALING the cookie; T1550.004 covers USING it. Keeping them separate is what
  makes the endpoint→cloud handoff legible in correlation.md.
  T1069.003 is listed at Low because "users and groups" may be a loose summary
  phrase rather than two distinct observed operations.
-->

## Correlation Hints

<!-- Concrete checks for the endpoint side. -->

1. Identify the victim UPN, then confirm the same account is the one that ran Chrome at 14:32:15 — this converts the endpoint→cloud link from inferred to observed.
2. Recover the exfiltration destination from endpoint Sysmon EID 3 at ~14:35:22 and compare it against 203.0.113.42. A match makes the chain airtight; a mismatch is expected if the attacker staged cookies before using them.
3. Retrieve the `sessionId` from the 14:45:00 sign-in and search backwards for legitimate victim sign-ins carrying the same value.
4. Confirm whether both timelines are UTC. If the endpoint times are workstation-local and the tenant is not in UTC, the 9m38s gap is an artifact and the ordering must be recomputed.
5. Check for any OAuth application consent granted by the victim account after 14:45:00 — that would be a persistence mechanism unaffected by session revocation.
