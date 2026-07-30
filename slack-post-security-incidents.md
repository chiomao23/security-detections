<!--
  Draft post for #security-incidents. Paste-ready (Slack mrkdwn: *bold*, • bullets).

  READ THE NOTE AT THE BOTTOM BEFORE POSTING.
-->

*Security incident summary — IR-2025-0301-001*
:warning: *DRAFT — findings not yet corroborated by log evidence*

*What happened*
On 1 Mar 2025 a staff workstation's browser was started with a remote debugging flag, which
exposed an unauthenticated interface to the running browser. Live Azure AD session cookies
were read out of it, left the host at 14:35, and were replayed from an external address at
14:45 to sign in as the user. Directory users and groups were enumerated at 14:52.

*Why it matters*
The stolen token represented an authentication that had already completed — so the sign-in
succeeded with no password prompt and *no MFA challenge*. Failed-login alerting was
structurally blind to it.

*Scope*
1 user account, 1 workstation, 1 tenant. No sign of other users or systems affected. No
evidence of business data theft — but the mailbox and file-access logs that would show it
have not been reviewed, so that is "not checked", not "did not happen".

*Detection*
Alert fired 15:10 — *18 minutes after the attacker's last action*, 37m45s after the first
event. Detection was entirely retrospective; nothing was interrupted.

*Current status*
• Containment — *not confirmed*. No record exists of session revocation being performed.
• Entry vector — *unknown*. Nothing established how the browser came to be launched with the
  flag. This is the top open item; until it's answered we can't assume the same access is closed.
• Detections — 6 Sigma rules written covering the full chain, all `experimental` and *untested*
  (no matching log source available yet).
• Evidence — findings are transcribed from a narrative summary; no telemetry is attached to
  any step.

*Immediate action needed*
Revoke the account's sessions and refresh tokens *before* the password reset — a reset alone
does not invalidate a stolen session token, so doing it first leaves the intruder's access
working. Also audit for OAuth app consent grants after 14:45; those survive revocation.

Full report: `IR-2025-0301-001` · exec briefing and detection coverage dashboard available.

---

<!--
  BEFORE YOU POST — two things:

  1. The attacker IP recorded in this incident (203.0.113.42) is inside 203.0.113.0/24,
     which RFC 5737 reserves for documentation. It is not globally routable and cannot be a
     live attacker address. If this is exercise or sanitised data, posting it to a live
     #security-incidents channel may trigger a real response to a fictional event. Confirm
     which it is first.

  2. Containment status and the entry vector are both genuinely unknown. The post says so
     rather than implying the incident is closed — worth keeping those two lines intact even
     when trimming for brevity, since they are what tells the channel this is still live.
-->
