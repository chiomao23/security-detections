# Builds the formal Incident Response Report (.docx) from the findings in
# complex-analysis/analysis/*.md.
#
# Kept as a script rather than a hand-made document so the report can be
# regenerated once the outstanding gaps are filled in, instead of being
# re-edited by hand each time.
#
# DESIGN RULE THAT DRIVES THIS WHOLE FILE:
# a formal IR report is an outward-facing record. Anything not actually
# established by the source material is emitted as a visible [PENDING] marker
# rather than plausible-sounding prose. Inventing "containment actions taken"
# or a "detection source" would create a false record, so those are left as
# explicit gaps. Every PENDING is also collected and printed at the end.

import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT = r"C:\Users\Chioma\complex-analysis\Incident-Response-Report-IR-2025-0301-001.docx"

# Palette - conservative, print-safe, and legible in greyscale.
NAVY = RGBColor(0x1F, 0x3A, 0x5F)
GREY = RGBColor(0x44, 0x4A, 0x52)
RED = RGBColor(0x9B, 0x1C, 0x1C)
HDR_FILL = "1F3A5F"     # table header row
ALT_FILL = "F2F4F7"     # zebra striping
WARN_FILL = "FDF3F3"    # caveat callout

PENDING = []            # collected for the operator summary at the end


# ----------------------------------------------------------------------------
# low-level docx helpers
# ----------------------------------------------------------------------------

def _field(run, instr):
    """Insert a Word field code (PAGE, NUMPAGES, TOC) into a run."""
    b = OxmlElement("w:fldChar"); b.set(qn("w:fldCharType"), "begin")
    i = OxmlElement("w:instrText"); i.set(qn("xml:space"), "preserve"); i.text = instr
    s = OxmlElement("w:fldChar"); s.set(qn("w:fldCharType"), "separate")
    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end")
    for el in (b, i, s, e):
        run._r.append(el)


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def cell_text(cell, text, bold=False, color=None, size=8.5):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run(text)
    run.bold = bold
    run.font.size = Pt(size)
    if color:
        run.font.color.rgb = color
    return p


def make_table(doc, headers, rows, widths=None):
    """Standard report table: navy header row, zebra body, fixed widths."""
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False

    for idx, h in enumerate(headers):
        c = t.rows[0].cells[idx]
        shade(c, HDR_FILL)
        cell_text(c, h, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF), size=8.5)

    for r_i, row in enumerate(rows):
        cells = t.add_row().cells
        for c_i, val in enumerate(row):
            # A cell whose text contains PENDING is rendered in red so gaps are
            # impossible to miss when the document is skimmed or printed.
            is_pending = "PENDING" in str(val)
            cell_text(cells[c_i], str(val), color=RED if is_pending else None)
            if r_i % 2 == 1 and not is_pending:
                shade(cells[c_i], ALT_FILL)

    if widths:
        # Width must be set per-cell; Word ignores column-level width alone.
        for row in t.rows:
            for idx, w in enumerate(widths):
                row.cells[idx].width = Cm(w)
    doc.add_paragraph()
    return t


def caption(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text)
    r.italic = True
    r.font.size = Pt(8)
    r.font.color.rgb = GREY
    return p


def body(doc, text, size=10.5, space_after=6, bold=False, italic=False, color=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    r = p.add_run(text)
    r.font.size = Pt(size)
    r.bold = bold
    r.italic = italic
    if color:
        r.font.color.rgb = color
    return p


def bullet(doc, text, level=0, bold_lead=None):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.left_indent = Cm(0.8 + level * 0.6)
    p.paragraph_format.space_after = Pt(3)
    if bold_lead:
        r = p.add_run(bold_lead)
        r.bold = True
        r.font.size = Pt(10.5)
    r = p.add_run(text)
    r.font.size = Pt(10.5)
    return p


def pending(doc, what, needed, inline=False):
    """Render an explicit gap. Never guess the content."""
    PENDING.append((what, needed))
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run("[PENDING - %s] " % what)
    r.bold = True
    r.font.size = Pt(10.5)
    r.font.color.rgb = RED
    r2 = p.add_run("Required to complete: %s" % needed)
    r2.font.size = Pt(10.5)
    r2.italic = True
    r2.font.color.rgb = GREY
    return p


def callout(doc, title, text):
    """Boxed caveat block, used for the evidentiary-basis notice."""
    t = doc.add_table(rows=1, cols=1)
    t.style = "Table Grid"
    c = t.rows[0].cells[0]
    shade(c, WARN_FILL)
    c.text = ""
    p = c.paragraphs[0]
    r = p.add_run(title)
    r.bold = True
    r.font.size = Pt(10)
    r.font.color.rgb = RED
    p2 = c.add_paragraph()
    r2 = p2.add_run(text)
    r2.font.size = Pt(9.5)
    r2.font.color.rgb = GREY
    doc.add_paragraph()
    return t


def h(doc, text, level):
    p = doc.add_heading(text, level=level)
    for r in p.runs:
        r.font.color.rgb = NAVY
        r.font.name = "Calibri"
    p.paragraph_format.space_before = Pt(14 if level == 1 else 10)
    p.paragraph_format.space_after = Pt(6)
    return p


# ----------------------------------------------------------------------------
# document setup
# ----------------------------------------------------------------------------

doc = Document()

st = doc.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(10.5)
st.paragraph_format.space_after = Pt(6)

sec = doc.sections[0]
sec.page_width = Cm(21.0)
sec.page_height = Cm(29.7)
for attr, val in (("top_margin", 2.2), ("bottom_margin", 2.2),
                  ("left_margin", 2.4), ("right_margin", 2.4)):
    setattr(sec, attr, Cm(val))

# Classification marking in the running header - required on every page, not
# just the cover, so a detached printed page is still marked.
hp = sec.header.paragraphs[0]
hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
hr = hp.add_run("CONFIDENTIAL")
hr.bold = True
hr.font.size = Pt(9)
hr.font.color.rgb = RED

fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
f1 = fp.add_run("IR-2025-0301-001  |  CONFIDENTIAL  |  Page ")
f1.font.size = Pt(8)
f1.font.color.rgb = GREY
_field(fp.add_run(), "PAGE")
f2 = fp.add_run(" of ")
f2.font.size = Pt(8)
f2.font.color.rgb = GREY
_field(fp.add_run(), "NUMPAGES")
for r in fp.runs:
    r.font.size = Pt(8)
    r.font.color.rgb = GREY

# Ask Word to refresh the TOC and page-count fields when the file is opened.
su = OxmlElement("w:updateFields")
su.set(qn("w:val"), "true")
doc.settings.element.append(su)


# ----------------------------------------------------------------------------
# cover page
# ----------------------------------------------------------------------------

for _ in range(3):
    doc.add_paragraph()

p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("CONFIDENTIAL")
r.bold = True; r.font.size = Pt(12); r.font.color.rgb = RED

p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("INCIDENT RESPONSE REPORT")
r.bold = True; r.font.size = Pt(30); r.font.color.rgb = NAVY

p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Azure AD Session Hijacking via Browser Remote Debugging")
r.font.size = Pt(14); r.font.color.rgb = GREY

doc.add_paragraph()

meta = [
    ("Report number", "IR-2025-0301-001"),
    ("Classification", "CONFIDENTIAL"),
    ("Incident date", "1 March 2025"),
    ("Report date", "30 July 2026"),
    ("Report status", "DRAFT - not for external distribution"),
    ("Incident type", "Session token theft and replay / cloud account compromise"),
    ("Severity", "High (provisional - pending impact confirmation)"),
    ("Prepared by", "Chioma Orji, Security Analysis"),
    ("Distribution", "[PENDING - distribution list not set]"),
]
make_table(doc, ["Field", "Value"], meta, widths=[5.0, 10.2])

# Document properties - so the author is recorded in the file metadata Word
# exposes, not only in the visible cover table.
doc.core_properties.author = "Chioma Orji"
doc.core_properties.title = "Incident Response Report - IR-2025-0301-001"
doc.core_properties.subject = "Azure AD Session Hijacking via Browser Remote Debugging"
doc.core_properties.category = "CONFIDENTIAL"
doc.core_properties.comments = ("DRAFT - findings not yet evidenced by telemetry. "
                                "See Appendix D for gaps blocking finalisation.")

callout(
    doc,
    "Evidentiary basis - read before relying on this report",
    "The findings in this report are transcribed from a narrative investigation summary. "
    "At the time of writing, no raw telemetry has been attached to any finding: no endpoint "
    "log matching the described activity and no Azure AD sign-in or audit export were "
    "available to the analyst. Confidence ratings throughout have been set accordingly and "
    "no finding is rated Confirmed. Additionally, the attacker address recorded below "
    "(203.0.113.42) falls within 203.0.113.0/24, which RFC 5737 reserves for documentation "
    "and which is not globally routable - this is consistent with exercise, lab, or "
    "sanitised data rather than a live intrusion. This report is suitable for internal "
    "review and for driving the outstanding evidence collection listed in section 3.3. It "
    "is not suitable for regulatory notification, law-enforcement referral, insurance "
    "claim, or external attestation until the gaps in Appendix D are closed."
)

doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ----------------------------------------------------------------------------
# table of contents
# ----------------------------------------------------------------------------

h(doc, "Table of Contents", 1)
body(doc, "If the entries below do not appear, press Ctrl+A then F9, or right-click the "
          "field and choose 'Update Field'.", size=9, italic=True, color=GREY)
tp = doc.add_paragraph()
_field(tp.add_run(), 'TOC \\o "1-3" \\h \\z \\u')
doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ----------------------------------------------------------------------------
# 1. executive summary
# ----------------------------------------------------------------------------

h(doc, "1. Executive Summary", 1)

h(doc, "1.1 What happened", 2)
body(doc,
     "On 1 March 2025, a workstation browser was started with a remote debugging flag "
     "(--remote-debugging-port=9222), which exposed an unauthenticated control interface to "
     "the running browser. A script used that interface to read the user's live Azure AD "
     "session cookies, which were removed from the host at 14:35 and replayed against Azure "
     "AD from an external address at 14:45 to sign in as the user. The intruder then "
     "enumerated directory users and groups and took no further observed action.")
body(doc,
     "The significant property of this attack is that it defeated multi-factor "
     "authentication without attacking it. A stolen session token represents an "
     "authentication that has already completed, so replaying it produced a successful "
     "sign-in with no password prompt and no second-factor challenge. Controls that watch "
     "for failed logons or credential misuse were therefore blind to it.")

h(doc, "1.2 Business impact", 2)
body(doc, "One user account and one workstation are implicated. Directory reconnaissance was "
          "performed against the tenant. No evidence of business data theft has been found, "
          "but this is a statement about what was looked at rather than what occurred - the "
          "mailbox, file-storage and Graph data-access logs that would evidence exfiltration "
          "have not been reviewed.")
pending(doc, "Business impact not quantifiable",
        "the affected user's role, data entitlements and privileged group memberships. Impact "
        "cannot be assessed without knowing what the compromised session had access to.")

h(doc, "1.3 Current status", 2)
status = [
    ("Investigation", "Open - findings not yet evidenced by telemetry"),
    ("Attacker access", "[PENDING - unconfirmed] Session revocation not verified as performed"),
    ("Containment", "[PENDING - no containment actions have been recorded as taken]"),
    ("Eradication", "Not started - initial access vector remains unidentified"),
    ("Affected account", "[PENDING - user principal name not recorded in source material]"),
    ("Affected host", "[PENDING - hostname not recorded in source material]"),
]
make_table(doc, ["Area", "Status"], status, widths=[4.6, 10.6])

h(doc, "1.4 Key recommendations", 2)
bullet(doc, "Revoke the affected user's Azure AD sessions and refresh tokens. This must "
            "precede or accompany the password reset, not follow it - see section 6.1 for why "
            "a password reset alone does not evict this intruder.",
       bold_lead="Immediate: ")
bullet(doc, "Establish how the browser came to be launched with a debugging flag. Until the "
            "entry vector is known, the access that enabled this attack must be assumed to "
            "persist and the incident cannot be closed.",
       bold_lead="Immediate: ")
bullet(doc, "Deploy detection for browser remote-debugging launches. Six rules have been "
            "authored and are ready for validation (section 7.2).",
       bold_lead="Short term: ")
bullet(doc, "Adopt token protection and continuous access evaluation. Conditional Access "
            "alone is evaluated largely at token issuance and does not stop replay of a token "
            "already issued.",
       bold_lead="Long term: ")

doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ----------------------------------------------------------------------------
# 2. incident details
# ----------------------------------------------------------------------------

h(doc, "2. Incident Details", 1)

h(doc, "2.1 Detection", 2)
pending(doc, "Detection source not recorded",
        "how this activity was first surfaced - analyst hunt, EDR alert, Identity Protection "
        "risk detection, user report, or third-party notification. This determines the "
        "detection-to-response interval, whether existing controls worked, and it is a "
        "mandatory field for post-incident review.")
body(doc, "The source material states that unauthorised access 'was detected' but does not "
          "record by what means, by whom, or at what time. The gap is material: without it, "
          "the report cannot state whether existing controls detected this attack or whether "
          "it was found incidentally, and no dwell-time metric can be derived.")

h(doc, "2.2 Timeline", 2)
body(doc, "All times are as recorded in the source material. The timezone is not stated in "
          "either the endpoint or the cloud records, which is a material caveat: the two "
          "halves of this chain are linked principally by their ordering, and if one set of "
          "timestamps is workstation-local while the other is tenant UTC, that ordering is an "
          "artefact. Confirming the timezone is an outstanding action.")
tl = [
    ("--", "Unknown", "Initial access / first code execution", "NOT ESTABLISHED - see 2.4", "[PENDING]"),
    ("1", "14:32:15", "chrome.exe launched with --remote-debugging-port=9222", "Endpoint", "Unverified"),
    ("2", "14:33:00", "PowerShell connected to the Chrome debugging endpoint", "Endpoint", "Unverified"),
    ("3", "14:35:22", "Session cookies extracted and removed from the host", "Endpoint", "Unverified"),
    ("4", "14:45:00", "Azure AD sign-in from 203.0.113.42 using the stolen cookie", "Cloud", "Unverified"),
    ("5", "14:52:00", "Azure AD users and groups enumerated", "Cloud", "Unverified"),
]
make_table(doc, ["#", "Time (1 Mar 2025, TZ unconfirmed)", "Event", "Source", "Evidence"],
           tl, widths=[0.9, 3.4, 6.4, 2.0, 2.5])
caption(doc, "Table 1 - Incident timeline. The interval between cookie removal (14:35:22) and "
             "cloud replay (14:45:00) is 9 minutes 38 seconds.")

h(doc, "2.3 Scope", 2)
scope = [
    ("User accounts", "1 implicated", "[PENDING - UPN not recorded]"),
    ("Workstations", "1 implicated", "[PENDING - hostname not recorded]"),
    ("Azure AD tenant", "1", "[PENDING - tenant ID not recorded]"),
    ("Directory objects read", "Users and groups", "Volume and specific objects not recorded"),
    ("Other hosts", "None identified", "No host-to-host lateral movement reported"),
    ("Privileged roles", "None identified", "No role assignment or consent grant reported; audit log not reviewed"),
]
make_table(doc, ["Scope area", "Extent", "Notes"], scope, widths=[4.0, 3.6, 7.6])
body(doc, "Scope should be read as a floor rather than a total. Because the initial access "
          "vector is unidentified and no endpoint telemetry preceding 14:32:15 has been "
          "examined, activity earlier than the first recorded event cannot be excluded.")

h(doc, "2.4 Attack chain", 2)

h(doc, "Stage 0 - Initial access: NOT ESTABLISHED", 3)
body(doc, "No stage precedes the browser launch in any source. This is the most significant "
          "gap in the investigation. The parent process of the 14:32:15 browser launch "
          "resolves it: a parent of explorer.exe implies user action such as a malicious "
          "shortcut or social engineering, whereas a parent of powershell.exe, cmd.exe, "
          "wscript.exe or an Office application implies the attacker already had code "
          "execution - which would mean the intrusion began before 14:32:15 and that the "
          "original access may still be in place.")

h(doc, "Stage 1 - Execution", 3)
body(doc, "A Chromium-based browser was started with --remote-debugging-port=9222. This "
          "opens a DevTools Protocol listener that requires no authentication. Approximately "
          "45 seconds later a PowerShell process connected to that listener. Note that the "
          "flag only takes effect on a cold browser start, so if the user already had a "
          "browser open the attacker had to terminate it first - a check for a preceding "
          "taskkill or Stop-Process is an outstanding action that would materially raise "
          "confidence in deliberate attacker activity.")

h(doc, "Stage 2 - Credential access", 3)
body(doc, "Live session cookies were read out of the running browser through its own control "
          "interface. This required no administrative privilege and did not involve the "
          "encrypted on-disk cookie store: because the browser serves decrypted session "
          "material to any local client that asks, Windows DPAPI protection was never "
          "engaged. This is why the attack leaves no credential-theft artefacts of the kind "
          "conventional tooling looks for.")

h(doc, "Stage 3 - Exfiltration from endpoint", 3)
body(doc, "Cookie material left the host at 14:35:22. The destination was not recorded, so "
          "the exfiltration channel cannot be classified and the endpoint half of the chain "
          "shares no network indicator with the cloud half.")

h(doc, "Stage 4 - Cloud pivot", 3)
body(doc, "The stolen cookie was replayed against Azure AD from 203.0.113.42, producing an "
          "authenticated session as the user with no authentication event. This is the weakest "
          "link in the documented chain: it rests on timing and narrative alone. No shared "
          "username, IP address or session identifier connects the endpoint activity to the "
          "cloud activity (section 3.3).")

h(doc, "Stage 5 - Discovery", 3)
body(doc, "Azure AD users and groups were enumerated at 14:52:00. No follow-on action was "
          "observed, which is consistent with an intrusion interrupted during reconnaissance "
          "- or with reconnaissance that simply was not logged beyond this point.")

doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ----------------------------------------------------------------------------
# 3. technical analysis
# ----------------------------------------------------------------------------

h(doc, "3. Technical Analysis", 1)

h(doc, "3.1 MITRE ATT&CK mapping", 2)
body(doc, "Two techniques absent from the original working notes have been added, because the "
          "distinction they draw is what makes the endpoint-to-cloud handoff legible: T1185 "
          "describes the procedure used to obtain the session material, and T1550.004 "
          "describes its use against the cloud. T1539 covers the theft objective but neither "
          "the method nor the replay.")
attck = [
    ("T1185", "Browser Session Hijacking", "Credential Access",
     "The live browser was driven through its own DevTools Protocol interface to surrender "
     "session material, rather than a cookie store being read from disk.", "Medium"),
    ("T1539", "Steal Web Session Cookie", "Credential Access",
     "Azure AD session cookies were extracted from the browser and removed from the host at "
     "14:35:22.", "Medium"),
    ("T1059.001", "Command and Scripting Interpreter: PowerShell", "Execution",
     "PowerShell was the client that connected to the debugging endpoint and retrieved the "
     "cookies.", "Medium"),
    ("T1550.004", "Use Alternate Authentication Material: Web Session Cookie", "Defense Evasion / Lateral Movement",
     "The stolen cookie was replayed to authenticate to Azure AD without credential entry or "
     "an MFA challenge.", "Medium"),
    ("T1078.004", "Valid Accounts: Cloud Accounts", "Initial Access / Persistence",
     "The intruder operated as the legitimate user identity throughout the cloud portion of "
     "the intrusion.", "Medium"),
    ("T1087.004", "Account Discovery: Cloud Account", "Discovery",
     "Azure AD user objects were enumerated at 14:52:00.", "Medium"),
    ("T1069.003", "Permission Groups Discovery: Cloud Groups", "Discovery",
     "Group enumeration, as distinct from user enumeration. Rated lower because 'users and "
     "groups' may be a summary phrase rather than two observed operations.", "Low"),
]
make_table(doc, ["ID", "Technique", "Tactic", "How it was used here", "Confidence"],
           attck, widths=[1.7, 3.4, 2.7, 5.6, 1.8])
caption(doc, "Table 2 - ATT&CK mapping. No technique is rated High: each rests on narrative "
             "description rather than on a log record. The three techniques rated High in the "
             "original working notes have been downgraded accordingly.")

h(doc, "3.2 Indicators of compromise", 2)
body(doc, "Two of the four indicators carry a validity caveat that must be read before any "
          "of them is actioned. Pushing 203.0.113.42 to a blocklist would achieve nothing, "
          "and alerting on port 9222 alone is trivially evaded.")
iocs = [
    ("Process / command line", "chrome.exe --remote-debugging-port=9222", "Endpoint",
     "Behavioural indicator. Sound, but see caveat on the port value below.", "Medium"),
    ("Port (local)", "9222", "Endpoint",
     "CAVEAT: documented Chromium default only. The port is attacker-selectable, so this is a "
     "weak pin - detections must match the flag name instead.", "Low"),
    ("IPv4 address", "203.0.113.42", "Cloud",
     "CAVEAT: within 203.0.113.0/24, reserved by RFC 5737 for documentation. Not globally "
     "routable and cannot be a live attacker address. Do not blocklist.", "Invalid as live IOC"),
    ("User agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64)...", "Cloud",
     "CAVEAT: truncated in the source and, as given, matches virtually every Windows browser. "
     "Useful only by comparison against the user's own baseline.", "Low"),
]
make_table(doc, ["Type", "Value", "Source", "Assessment", "Confidence"],
           iocs, widths=[2.7, 4.2, 1.5, 5.3, 1.5])
caption(doc, "Table 3 - Indicators of compromise. Full list at Appendix A.")

h(doc, "3.3 Evidence collected", 2)
body(doc, "This section records what evidence actually exists, as distinct from what the "
          "narrative asserts. No log file corresponding to the described activity was "
          "available to the analyst.")
ev = [
    ("Narrative investigation summary", "Available", "Prose summary; the sole basis for this report"),
    ("Endpoint log for described activity", "NOT AVAILABLE",
     "The only endpoint sample held is an unrelated Mimikatz MemSSP capture containing no "
     "browser debugging activity. It is not the source of these findings."),
    ("Azure AD sign-in logs", "NOT AVAILABLE", "No export held for the incident window"),
    ("Azure AD audit logs", "NOT AVAILABLE", "Required to exclude role and consent changes"),
    ("Graph activity logs", "NOT AVAILABLE", "Required to characterise the enumeration"),
    ("Mailbox / file access logs", "NOT AVAILABLE", "Required before any statement about data exfiltration"),
    ("Memory or disk image of host", "NOT AVAILABLE", "Host not identified"),
    ("Network capture", "NOT AVAILABLE", "Cookie exfiltration destination unrecorded"),
]
make_table(doc, ["Evidence item", "Status", "Notes"], ev, widths=[5.0, 2.6, 7.6])
caption(doc, "Table 4 - Evidence inventory.")

body(doc, "The three join keys that would link the endpoint and cloud halves of this chain "
          "are recorded below. Only one is populated, which is why Stage 4 is assessed as "
          "inferred rather than observed.", space_after=6)
jk = [
    ("Username / UPN", "Not recorded in either source", "Strongest available key, missing from both sides"),
    ("IP address", "No overlap", "203.0.113.42 is cloud-side only; endpoint destination unrecorded"),
    ("Session identifier", "Not recorded", "Would be decisive - one session ID from two networks proves replay"),
    ("Timestamp ordering", "POPULATED", "14:35:22 precedes 14:45:00 by 9m38s; valid only if timezones match"),
]
make_table(doc, ["Join key", "Status", "Significance"], jk, widths=[3.4, 4.4, 7.4])
caption(doc, "Table 5 - Endpoint-to-cloud correlation keys.")

doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ----------------------------------------------------------------------------
# 4. impact assessment
# ----------------------------------------------------------------------------

h(doc, "4. Impact Assessment", 1)

h(doc, "4.1 Data at risk", 2)
body(doc, "A stolen browser session grants the holder whatever the user's authenticated "
          "session could reach, for as long as the token remains valid. The realistic exposure "
          "is therefore the union of the user's entitlements, not merely the directory data "
          "observed being read.")
bullet(doc, "Azure AD directory contents - user and group objects were read. Confirmed as "
            "accessed, per the 14:52:00 event.")
bullet(doc, "Any Microsoft 365 resource reachable by the session - mailbox, OneDrive, "
            "SharePoint, Teams. Reachable in principle; access not evidenced either way.")
pending(doc, "Data exposure cannot be bounded",
        "the user's role, group memberships, data entitlements, and any privileged access. "
        "Without these, the realistic worst case cannot be stated.")
body(doc, "The source material's assessment of 'no evidence of data exfiltration' is accurate "
          "as literally worded but should not be reported as 'no data exfiltration'. The logs "
          "that would evidence it have not been examined (Table 4). Note also that "
          "exfiltration did occur at the endpoint layer - the session cookies themselves left "
          "the host at 14:35:22.", bold=False)

h(doc, "4.2 Systems affected", 2)
sysaff = [
    ("Workstation", "1", "[PENDING - hostname]", "Browser session compromised; entry vector unknown"),
    ("Azure AD tenant", "1", "[PENDING - tenant ID]", "Directory enumerated by an authenticated intruder"),
    ("User account", "1", "[PENDING - UPN]", "Session hijacked; credentials not necessarily exposed"),
]
make_table(doc, ["System type", "Count", "Identifier", "Effect"], sysaff, widths=[3.2, 1.4, 4.0, 6.6])
body(doc, "Note that the user's password is not known to have been exposed. The intruder held "
          "session material, not credentials - a distinction that changes the remediation "
          "sequence in section 6.")

h(doc, "4.3 Business operations impact", 2)
body(doc, "No operational disruption is recorded: no service outage, no data destruction, no "
          "ransomware and no reported impact on business processes. The observed activity is "
          "consistent with reconnaissance rather than with a disruptive objective.")
pending(doc, "Regulatory and contractual assessment not performed",
        "confirmation of whether personal data was within the session's reach. Directory "
        "enumeration alone may carry notification implications under some regimes; this "
        "requires legal and privacy review rather than an analyst determination.")

doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ----------------------------------------------------------------------------
# 5-6. containment and remediation
# ----------------------------------------------------------------------------

h(doc, "5. Containment and Remediation", 1)

h(doc, "5.1 Immediate actions taken", 2)
pending(doc, "No containment actions have been recorded as taken",
        "a record of what was actually done, by whom, and at what time. This section has been "
        "deliberately left empty rather than populated with the recommended actions - "
        "recording actions as completed when that cannot be confirmed would make this report "
        "a false record of the response.")
body(doc, "The recommended immediate actions, with the reasoning behind their ordering, are "
          "in section 6.1. Once performed they should be transcribed here with timestamps and "
          "an owner against each.")

h(doc, "6. Remediation Plan", 1)

h(doc, "6.1 Immediate - ordering matters", 2)
callout(doc, "Correction to the working recommendations",
        "The original working notes listed 'force password reset' first and 'revoke Azure AD "
        "sessions' second. For session hijacking that ordering leaves the intruder in place. "
        "A password reset does not invalidate an already-issued session or refresh token: the "
        "intruder holds session material, not credentials, so resetting the password changes "
        "something they never had and never needed. Session and token revocation is the "
        "control that actually evicts them and must come first, or at minimum simultaneously.")
imm = [
    ("1", "Revoke all sessions and refresh tokens for the affected account "
          "(Revoke-MgUserSignInSession)",
     "The only action that terminates the intruder's existing access", "Not recorded as done"),
    ("2", "Reset the account password and re-register MFA",
     "Protects against future credential use; not containment of the current intrusion",
     "Not recorded as done"),
    ("3", "Audit for OAuth application consent grants by the account after 14:45",
     "A consent grant survives session revocation and would silently restore access. Absent "
     "from the original recommendations.", "Not recorded as done"),
    ("4", "Isolate the workstation and preserve memory and disk before remediation",
     "The entry vector is unknown; reimaging first would destroy the evidence that identifies it",
     "Not recorded as done"),
    ("5", "Identify the parent process of the 14:32:15 browser launch",
     "Determines whether the intrusion began earlier and whether other access persists",
     "Not recorded as done"),
]
make_table(doc, ["#", "Action", "Rationale", "Status"], imm, widths=[0.9, 5.4, 6.4, 2.5])
caption(doc, "Table 6 - Immediate actions, in required order.")

h(doc, "6.2 Short term", 2)
bullet(doc, "Deploy the six authored detection rules after validating them against live "
            "telemetry (section 7.2). None has been tested against data.")
bullet(doc, "Confirm the timezone basis of both log sources and re-verify the timeline "
            "ordering that links the endpoint and cloud activity.")
bullet(doc, "Collect and review the Azure AD sign-in, audit and Graph activity logs for the "
            "incident window, and the mailbox and file-access logs before making any "
            "statement about data exfiltration.")
bullet(doc, "Recover the cookie exfiltration destination from endpoint network telemetry and "
            "compare it against the recorded attacker address.")
bullet(doc, "Retrieve the session identifier from the 14:45:00 sign-in and search for it on "
            "earlier legitimate sign-ins to convert the replay hypothesis into proof.")

h(doc, "6.3 Long term", 2)
bullet(doc, "Adopt token protection and continuous access evaluation, so that a stolen token "
            "is bound to its originating device. Conditional Access on location and device is "
            "worth implementing but is evaluated largely at token issuance and will not by "
            "itself stop replay of a token already issued - this is the most commonly "
            "misunderstood point about this attack class.",
       bold_lead="Bind tokens to devices. ")
bullet(doc, "Restrict or monitor browser debugging flags by policy. Chromium supports "
            "enterprise policy that constrains command-line switches; where that is not "
            "practical, detection (section 7.2) is the compensating control.",
       bold_lead="Constrain the primitive. ")
bullet(doc, "Shorten session lifetimes for high-value roles, reducing the window in which a "
            "stolen token is useful.",
       bold_lead="Reduce token validity. ")
bullet(doc, "Ensure endpoint and cloud telemetry are retained, timezone-normalised and "
            "queryable together. This incident could not be proven largely because the two "
            "halves shared no recorded join key.",
       bold_lead="Fix the telemetry gap. ")

doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ----------------------------------------------------------------------------
# 7. recommendations
# ----------------------------------------------------------------------------

h(doc, "7. Recommendations", 1)

h(doc, "7.1 Prioritised security improvements", 2)
recs = [
    ("P1", "Revoke sessions and tokens for the affected account, before password reset",
     "Containment", "Low", "Eliminates current intruder access"),
    ("P1", "Identify the initial access vector via the browser launch parent process",
     "Investigation", "Low", "Incident cannot be closed without it"),
    ("P1", "Audit for OAuth consent grants made after the compromise",
     "Containment", "Low", "Closes a persistence route that survives revocation"),
    ("P2", "Deploy and validate the six detection rules",
     "Detection", "Medium", "Covers the full chain from launch to enumeration"),
    ("P2", "Collect the missing endpoint and cloud telemetry",
     "Investigation", "Medium", "Converts this report from narrative to evidenced"),
    ("P3", "Implement token protection and continuous access evaluation",
     "Prevention", "High", "Structurally defeats token replay"),
    ("P3", "Constrain browser debugging flags by enterprise policy",
     "Prevention", "Medium", "Removes the primitive the attack depends on"),
    ("P3", "Shorten session lifetimes for privileged roles",
     "Prevention", "Medium", "Reduces exploitable window"),
    ("P4", "Normalise timezone handling across endpoint and cloud log pipelines",
     "Capability", "Medium", "Prevents the correlation ambiguity seen here"),
]
make_table(doc, ["Priority", "Recommendation", "Category", "Effort", "Expected benefit"],
           recs, widths=[1.5, 5.8, 2.2, 1.4, 4.3])
caption(doc, "Table 7 - Prioritised recommendations. P1 items are prerequisites for closing "
             "the incident.")

h(doc, "7.2 Detection gaps to address", 2)
body(doc, "Six detection rules have been authored against this incident, covering the chain "
          "from browser launch through to directory enumeration. All are Sigma format and all "
          "carry status 'experimental' because none has been validated against telemetry - no "
          "matching log source was available. They require testing before deployment.")
rules = [
    ("1", "Browser started with a remote debugging flag", "Endpoint process creation",
     "T1185", "High", "Primary control. Matches the flag name, not port 9222, which is "
     "attacker-selectable"),
    ("2", "Non-browser process connecting to a browser debug port", "Endpoint network",
     "T1185", "Medium", "Corroboration only - the port list is inherently incomplete"),
    ("3", "Browser killed, then relaunched with a debug flag", "Endpoint process creation",
     "T1185", "High", "High-confidence subset of rule 1; the debug flag requires a cold start"),
    ("4", "Sign-in with an anomalous-token risk detection", "Azure AD sign-in logs",
     "T1550.004", "High", "Requires Entra ID P2, or the risk fields are empty and it never fires"),
    ("5", "One session identifier used from unrelated networks", "Azure AD sign-in logs",
     "T1550.004", "High", "Catches the attack when rule 1 is evaded, by keying on token use"),
    ("6", "Bulk directory enumeration via Microsoft Graph", "Graph activity logs",
     "T1087.004", "Medium", "Threshold is an uncalibrated placeholder; must be baselined"),
]
make_table(doc, ["#", "Detects", "Log source", "Technique", "Severity", "Notes"],
           rules, widths=[0.8, 4.2, 3.0, 1.8, 1.5, 4.0])
caption(doc, "Table 8 - Authored detection rules. Files are listed at Appendix C.")

body(doc, "Two gaps remain uncovered by these rules. First, no rule addresses the initial "
          "access vector, because it has not been identified. Second, no rule detects the "
          "cookie exfiltration itself, because the destination was never recorded.")

doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ----------------------------------------------------------------------------
# appendices
# ----------------------------------------------------------------------------

h(doc, "8. Appendices", 1)

h(doc, "Appendix A - Full indicator list", 2)
full = [
    ("Process / command line", "chrome.exe --remote-debugging-port=9222", "Endpoint",
     "Medium", "Behavioural; alert on the flag, not the port value"),
    ("Command-line flag", "--remote-debugging-port", "Endpoint", "Medium",
     "The durable indicator - invariant across port choice"),
    ("Command-line flag", "--remote-debugging-pipe", "Endpoint", "Low",
     "Uses inherited file descriptors, not a TCP listener; preferred by legitimate automation"),
    ("Port (local)", "9222", "Endpoint", "Low", "Chromium default only; attacker-selectable"),
    ("IPv4 address", "203.0.113.42", "Cloud", "Invalid as live IOC",
     "RFC 5737 documentation range; non-routable. Do not blocklist"),
    ("User agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64)...", "Cloud", "Low",
     "Truncated and generic; comparative value only"),
    ("Exfiltration destination", "NOT RECORDED", "Endpoint", "n/a",
     "Outstanding collection item - see section 6.2"),
    ("Session identifier", "NOT RECORDED", "Cloud", "n/a",
     "Would prove replay if recovered"),
]
make_table(doc, ["Type", "Value", "Source", "Confidence", "Notes"],
           full, widths=[3.0, 4.4, 1.5, 2.3, 4.0])

h(doc, "Appendix B - Raw timeline as supplied", 2)
body(doc, "Reproduced verbatim from the source investigation summary, without the "
          "qualifications added in section 2.2, so that the original record is preserved for "
          "comparison. Times are as given; no timezone was stated.", size=9.5, italic=True)
for line in [
    "14:32:15 - Chrome launched with --remote-debugging-port=9222",
    "14:33:00 - PowerShell script accessed Chrome debugging endpoint",
    "14:35:22 - Cookies extracted and exfiltrated",
    "14:45:00 - Azure sign-in from attacker IP using stolen cookies",
    "14:52:00 - Attacker enumerated Azure AD users and groups",
]:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.8)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(line)
    r.font.name = "Consolas"
    r.font.size = Pt(9.5)

h(doc, "Appendix C - Supporting analysis files", 2)
files = [
    ("investigation-summary.md", "Source narrative summary on which this report is based"),
    ("analysis/endpoint.md", "Endpoint findings, with provenance caveats"),
    ("analysis/cloud.md", "Cloud findings; stub pending log availability"),
    ("analysis/correlation.md", "Correlated attack chain, join keys and detection opportunities"),
    ("analysis/ti-2025-03-01-campaign.md", "Threat intelligence template; not populated, no external report ingested"),
    ("detections/browser_remote_debugging_launch.yml", "Rule 1 - browser launched with debug flag"),
    ("detections/browser_debug_port_access_by_script.yml", "Rule 2 - non-browser process on debug port"),
    ("detections/browser_kill_restart_debug_flag.yml", "Rule 3 - kill then relaunch with debug flag"),
    ("detections/aad_signin_anomalous_token.yml", "Rule 4 - anomalous token risk detection"),
    ("detections/aad_session_token_replay.yml", "Rule 5 - session ID across unrelated networks"),
    ("detections/graph_bulk_directory_enumeration.yml", "Rule 6 - bulk directory enumeration"),
]
make_table(doc, ["File", "Contents"], files, widths=[7.2, 8.0])

h(doc, "Appendix D - Outstanding gaps blocking report finalisation", 2)
body(doc, "This report cannot be finalised or distributed externally until the following are "
          "resolved. Each corresponds to a [PENDING] marker in the body text.")
gaps = [
    ("D1", "No telemetry attached to any finding", "Endpoint log for the described activity; "
     "Azure AD sign-in, audit and Graph exports for the window", "Critical"),
    ("D2", "Initial access vector unidentified", "Parent process and command line of the "
     "14:32:15 browser launch; endpoint telemetry from before 14:32:15", "Critical"),
    ("D3", "Detection source unrecorded", "How, by whom and when the activity was first "
     "surfaced", "High"),
    ("D4", "Affected user, host and tenant unidentified", "UPN, hostname, tenant ID", "High"),
    ("D5", "Containment status unknown", "Record of actions actually taken, with timestamps "
     "and owners", "High"),
    ("D6", "Business impact not quantified", "User role, entitlements and privileged group "
     "memberships", "High"),
    ("D7", "Data exfiltration neither confirmed nor excluded", "Mailbox, SharePoint, OneDrive "
     "and Graph data-access logs for the session window", "High"),
    ("D8", "Timezone basis unconfirmed", "Confirmation of UTC versus local for both log "
     "sources", "Medium"),
    ("D9", "Attacker address is non-routable", "Confirmation of whether this is exercise or "
     "sanitised data, which determines whether this report is operational or illustrative",
     "Medium"),
    ("D10", "Detection rules unvalidated", "Test telemetry, plus sigma-cli verification and "
     "backend field mapping", "Medium"),
]
make_table(doc, ["Ref", "Gap", "Required to close", "Priority"], gaps, widths=[1.0, 4.4, 7.4, 2.0])

h(doc, "Appendix E - References", 2)
refs = [
    "MITRE ATT&CK T1185 - Browser Session Hijacking: https://attack.mitre.org/techniques/T1185/",
    "MITRE ATT&CK T1539 - Steal Web Session Cookie: https://attack.mitre.org/techniques/T1539/",
    "MITRE ATT&CK T1550.004 - Use Alternate Authentication Material, Web Session Cookie: https://attack.mitre.org/techniques/T1550/004/",
    "MITRE ATT&CK T1078.004 - Valid Accounts, Cloud Accounts: https://attack.mitre.org/techniques/T1078/004/",
    "MITRE ATT&CK T1087.004 - Account Discovery, Cloud Account: https://attack.mitre.org/techniques/T1087/004/",
    "MITRE ATT&CK T1069.003 - Permission Groups Discovery, Cloud Groups: https://attack.mitre.org/techniques/T1069/003/",
    "MITRE ATT&CK T1059.001 - Command and Scripting Interpreter, PowerShell: https://attack.mitre.org/techniques/T1059/001/",
    "Chrome DevTools Protocol: https://chromedevtools.github.io/devtools-protocol/",
    "Microsoft Entra ID Protection risk detections: https://learn.microsoft.com/entra/id-protection/concept-identity-protection-risks",
    "RFC 5737 - IPv4 Address Blocks Reserved for Documentation: https://www.rfc-editor.org/rfc/rfc5737",
    "Sigma detection format specification: https://github.com/SigmaHQ/sigma-specification",
]
for rf in refs:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.left_indent = Cm(0.8)
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(rf)
    r.font.size = Pt(9.5)

# Preparer attribution block. Sign-off is left blank rather than pre-filled:
# the report is a draft and signing it off is the analyst's act, not the
# generator's.
h(doc, "Appendix F - Report preparation and sign-off", 2)
prep = [
    ("Prepared by", "Chioma Orji, Security Analysis"),
    ("Date prepared", "30 July 2026"),
    ("Report number", "IR-2025-0301-001"),
    ("Version", "0.1 - DRAFT"),
    ("Reviewed by", "[PENDING - not yet reviewed]"),
    ("Approved by", "[PENDING - not yet approved]"),
    ("Date approved", "[PENDING]"),
]
make_table(doc, ["Field", "Value"], prep, widths=[5.0, 10.2])
body(doc, "This report was prepared by Chioma Orji. It is issued as a draft: the findings it "
          "records are transcribed from a narrative investigation summary and have not been "
          "corroborated against telemetry. The gaps listed at Appendix D must be closed "
          "before the report is finalised, signed off, or distributed beyond internal review.",
     size=9.5, italic=True, color=GREY)

# Closing marker so a reader can tell the document is complete.
doc.add_paragraph()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("- END OF REPORT -")
r.bold = True; r.font.size = Pt(9); r.font.color.rgb = GREY
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("CONFIDENTIAL - IR-2025-0301-001 - DRAFT")
r.font.size = Pt(8); r.font.color.rgb = RED

doc.save(OUT)

print("Written: %s" % OUT)
print("Size: %.1f KB" % (os.path.getsize(OUT) / 1024.0))
print()
print("PENDING markers emitted in body text (%d):" % len(PENDING))
for w, n in PENDING:
    print("  - %s" % w)
