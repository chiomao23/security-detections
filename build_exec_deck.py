# Builds the executive stakeholder briefing deck (.pptx) from the incident findings.
#
# TWO RULES DRIVE THIS FILE:
#
# 1. No jargon on the slides. Executives get plain English - "digital pass"
#    rather than "session token", "Microsoft cloud account" rather than
#    "Azure AD", "special diagnostic mode" rather than "remote debugging port".
#    The technical mapping lives in the IR report, not here.
#
# 2. Nothing asserted that isn't established. Three of the requested slides ask
#    for facts the source material does not contain - containment status, actions
#    taken, and teams involved. An exec deck is where a false "contained" claim
#    does the most damage, because it stops further response. Those items are
#    rendered as explicit "TO CONFIRM" states rather than invented, and each
#    slide's speaker notes say what must be filled in before presenting.
#
# Colour comes from the dataviz skill's reference palette. Both palettes used
# here were run through scripts/validate_palette.js and passed:
#   categorical  #2a78d6,#eb6834               (light) - all checks pass
#   ordinal      #86b6ef,#3987e5,#256abf,#104281 (light, --ordinal) - all pass

import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.dml import MSO_LINE_DASH_STYLE

OUT = r"C:\Users\Chioma\complex-analysis\Security-Incident-Briefing-Exec.pptx"

# ---- palette (dataviz reference instance) ----------------------------------
SURFACE   = RGBColor(0xFC, 0xFC, 0xFB)   # light chart/page surface
INK       = RGBColor(0x0B, 0x0B, 0x0B)   # primary ink
INK2      = RGBColor(0x52, 0x51, 0x4E)   # secondary ink
MUTED     = RGBColor(0x89, 0x87, 0x81)   # muted axis/label
RULE      = RGBColor(0xC3, 0xC2, 0xB7)   # baseline / axis
HAIR      = RGBColor(0xE1, 0xE0, 0xD9)   # gridline hairline
WHITE     = RGBColor(0xFF, 0xFF, 0xFF)

NAVY      = RGBColor(0x10, 0x42, 0x81)   # blue step 650 - headings
SER_END   = RGBColor(0x2A, 0x78, 0xD6)   # categorical slot 1 - endpoint/PC
SER_CLOUD = RGBColor(0xEB, 0x68, 0x34)   # categorical slot 2 - cloud

# ordinal ramp for the attack-flow stages (light->dark = progression)
ORD = [RGBColor(0x86, 0xB6, 0xEF), RGBColor(0x39, 0x87, 0xE5),
       RGBColor(0x25, 0x6A, 0xBF), RGBColor(0x10, 0x42, 0x81)]

# status palette (fixed, never themed). Warning and serious are sub-3:1 on a
# light surface by design, so every status tile below carries an icon AND a
# text label - colour never carries the meaning alone.
ST_GOOD     = RGBColor(0x0C, 0xA3, 0x0C)
ST_WARNING  = RGBColor(0xFA, 0xB2, 0x19)
ST_SERIOUS  = RGBColor(0xEC, 0x83, 0x5A)
ST_CRITICAL = RGBColor(0xD0, 0x3B, 0x3B)

FONT = "Segoe UI"
SW, SH = 13.333, 7.5

prs = Presentation()
prs.slide_width = Inches(SW)
prs.slide_height = Inches(SH)
BLANK = prs.slide_layouts[6]

TO_CONFIRM = []   # collected for the operator summary


# ---------------------------------------------------------------- helpers ---

def new_slide():
    s = prs.slides.add_slide(BLANK)
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0,
                            Inches(SW), Inches(SH))
    bg.fill.solid()
    bg.fill.fore_color.rgb = SURFACE
    bg.line.fill.background()
    bg.shadow.inherit = False
    return s


def txt(slide, x, y, w, h, text, size=18, bold=False, color=INK,
        align=PP_ALIGN.LEFT, italic=False, anchor=MSO_ANCHOR.TOP,
        spacing=1.0, font=FONT):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = spacing
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    r.font.name = font
    return tb


def bullets(slide, x, y, w, h, items, size=17, gap=10, color=INK):
    """items: list of (lead_bold_or_None, text). Max 6 enforced by caller."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = 1.18
        p.space_after = Pt(gap)
        d = p.add_run()
        d.text = "\u2022   "
        d.font.size = Pt(size)
        d.font.color.rgb = SER_END
        d.font.bold = True
        d.font.name = FONT
        if lead:
            rl = p.add_run()
            rl.text = lead
            rl.font.size = Pt(size)
            rl.font.bold = True
            rl.font.color.rgb = INK
            rl.font.name = FONT
        r = p.add_run()
        r.text = body
        r.font.size = Pt(size)
        r.font.color.rgb = color
        r.font.name = FONT
    return tb


def slide_head(slide, title, kicker=None):
    if kicker:
        txt(slide, 0.85, 0.42, 11.6, 0.3, kicker.upper(), size=11,
            bold=True, color=MUTED)
    txt(slide, 0.85, 0.68, 11.6, 0.6, title, size=32, bold=True, color=NAVY)
    ln = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.85),
                                Inches(1.42), Inches(1.5), Pt(3))
    ln.fill.solid()
    ln.fill.fore_color.rgb = SER_END
    ln.line.fill.background()
    ln.shadow.inherit = False


def footer(slide, n):
    txt(slide, 0.85, 6.95, 6.0, 0.3,
        "CONFIDENTIAL  \u2502  DRAFT \u2013 pending confirmation", size=9,
        color=MUTED)
    txt(slide, 11.5, 6.95, 0.95, 0.3, str(n), size=9, color=MUTED,
        align=PP_ALIGN.RIGHT)


def box(slide, x, y, w, h, fill, text, size=12, color=WHITE, bold=True,
        shape=MSO_SHAPE.ROUNDED_RECTANGLE, dashed=False, line_color=None):
    sh = slide.shapes.add_shape(shape, Inches(x), Inches(y),
                                Inches(w), Inches(h))
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    if dashed:
        sh.line.color.rgb = line_color or MUTED
        sh.line.width = Pt(1.5)
        sh.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    elif line_color:
        sh.line.color.rgb = line_color
        sh.line.width = Pt(1)
    else:
        sh.line.fill.background()
    sh.shadow.inherit = False
    tf = sh.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.08)
    tf.margin_top = tf.margin_bottom = Inches(0.04)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.line_spacing = 1.05
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    r.font.name = FONT
    return sh


def arrow(slide, x, y, w, h=0.16, color=None):
    a = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y),
                               Inches(w), Inches(h))
    a.fill.solid()
    a.fill.fore_color.rgb = color or RULE
    a.line.fill.background()
    a.shadow.inherit = False
    return a


def notes(slide, text, confirm=None):
    if confirm:
        TO_CONFIRM.extend(confirm)
    slide.notes_slide.notes_text_frame.text = text


# =========================================================== 1. TITLE ======

s = new_slide()
band = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(SW), Inches(0.28))
band.fill.solid(); band.fill.fore_color.rgb = NAVY
band.line.fill.background(); band.shadow.inherit = False

txt(s, 0.95, 1.95, 11.4, 0.4, "CONFIDENTIAL", size=12, bold=True,
    color=ST_CRITICAL)
txt(s, 0.95, 2.40, 11.4, 1.0, "Security Incident Briefing", size=48,
    bold=True, color=NAVY)
txt(s, 0.95, 3.45, 11.4, 0.5,
    "Staff account accessed using a stolen browser sign-in pass", size=20,
    color=INK2)

ln = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.95), Inches(4.15),
                        Inches(2.2), Pt(3))
ln.fill.solid(); ln.fill.fore_color.rgb = SER_END
ln.line.fill.background(); ln.shadow.inherit = False

txt(s, 0.95, 4.55, 5.5, 0.32, "Presented by", size=11, bold=True, color=MUTED)
txt(s, 0.95, 4.83, 5.5, 0.36, "Security Operations", size=17, color=INK)
txt(s, 0.95, 5.35, 5.5, 0.32, "Briefing date", size=11, bold=True, color=MUTED)
txt(s, 0.95, 5.63, 5.5, 0.36, "30 July 2026", size=17, color=INK)
txt(s, 6.9, 4.55, 5.5, 0.32, "Incident date", size=11, bold=True, color=MUTED)
txt(s, 6.9, 4.83, 5.5, 0.36, "1 March 2025", size=17, color=INK)
txt(s, 6.9, 5.35, 5.5, 0.32, "Reference", size=11, bold=True, color=MUTED)
txt(s, 6.9, 5.63, 5.5, 0.36, "IR-2025-0301-001", size=17, color=INK)

d = box(s, 0.95, 6.25, 4.9, 0.42, None,
        "DRAFT \u2013 four slides need confirmation before presenting",
        size=11, color=ST_CRITICAL, bold=True, line_color=ST_CRITICAL,
        shape=MSO_SHAPE.ROUNDED_RECTANGLE)

notes(s,
 "BEFORE PRESENTING - this deck is a draft and four slides contain items that "
 "are not established by the investigation material:\n"
 "  - Slide 2: the first two steps of the attack chain (Phishing Email, Malware "
 "Execution) are ASSUMED. No phishing email was identified and no malware was "
 "found. They are marked as assumed on the slide.\n"
 "  - Slide 4: containment status is NOT confirmed.\n"
 "  - Slide 5: no record exists of what immediate actions were taken, or which "
 "teams were involved.\n"
 "  - Slide 7: owners, dates and the follow-up meeting are not set.\n\n"
 "These are marked TO CONFIRM on the slides rather than filled in with "
 "assumptions. Fill them in or remove them before this goes in front of "
 "stakeholders.\n\n"
 "Also note: the findings themselves rest on a narrative summary, not on log "
 "evidence. If asked how certain we are, the honest answer is that the sequence "
 "is coherent but not yet corroborated by telemetry.")
footer(s, 1)


# ==================================================== 2. WHAT HAPPENED =====

s = new_slide()
slide_head(s, "What Happened", "Slide 2 of 8")

# Bullets kept to a single line each. The first render had bullet 4 wrapping and
# colliding with the section label below, so these are trimmed rather than the
# label simply nudged - shorter bullets are better exec copy anyway.
bullets(s, 0.85, 1.80, 11.6, 1.6, [
    (None, "A staff laptop's browser was restarted in a diagnostic mode that "
           "let another program read inside it."),
    (None, "That program copied the digital pass proving the staff member had "
           "already signed in."),
    (None, "Someone outside used that pass to sign in as the staff member and "
           "browse our staff directory."),
    (None, "No password was needed – the pass was already approved, so the "
           "extra security check never ran."),
], size=15.5, gap=9)

txt(s, 0.85, 3.62, 11.6, 0.3, "ATTACK CHAIN", size=11, bold=True, color=MUTED)

# Four-step chain as specified: Phishing Email -> Malware Execution ->
# Cookie Theft -> Azure Access.
#
# The first two steps are NOT in the investigation material. The entry vector is
# the one thing every analysis document flags as unidentified, and no malware
# artefact - file, hash or path - was ever recovered. So they are drawn hollow
# with a dashed border and tagged ASSUMED, while the two steps the investigation
# actually describes are drawn filled and tagged OBSERVED.
#
# Hollow-versus-filled does the work here so the slide stays simple: four boxes,
# three arrows, no extra apparatus. But an executive reading it cannot come away
# thinking we established a phishing email that we did not establish - which
# matters, because believing the entry point is known is what would take the
# highest-priority investigative action off the list.
fy, fh, bw, gap = 4.02, 0.95, 2.45, 0.52
chain = [
    ("Phishing\nEmail",     None,   MUTED, True,  "ASSUMED",  ST_CRITICAL),
    ("Malware\nExecution",  None,   MUTED, True,  "ASSUMED",  ST_CRITICAL),
    ("Cookie\nTheft",       ORD[2], WHITE, False, "OBSERVED", ORD[3]),
    ("Azure\nAccess",       ORD[3], WHITE, False, "OBSERVED", ORD[3]),
]
x = 0.97
for i, (label, fill, tcol, dash, tag, tagcol) in enumerate(chain):
    box(s, x, fy, bw, fh, fill, label, size=14, color=tcol,
        dashed=dash, line_color=MUTED if dash else None)
    txt(s, x, fy + fh + 0.09, bw, 0.24, tag, size=8.5, bold=True,
        color=tagcol, align=PP_ALIGN.CENTER)
    if i < len(chain) - 1:
        arrow(s, x + bw + 0.11, fy + 0.40, 0.30)
    x += bw + gap

txt(s, 0.85, 5.52, 11.6, 0.5,
    "The first two steps are assumed, not established \u2013 we never identified how "
    "the attacker reached the laptop, and no malware was found. Until we do, we "
    "cannot be sure the same route is closed.", size=12, italic=True,
    color=INK2)

notes(s,
 "Plain-English translations used here, in case of technical questions:\n"
 "  'special diagnostic mode' = Chrome launched with --remote-debugging-port, "
 "exposing an unauthenticated DevTools listener.\n"
 "  'digital pass' = the Azure AD session cookie / token.\n"
 "  'extra security check' = MFA. Worth stressing if challenged: MFA was not "
 "broken or bypassed by force. The stolen pass represented an authentication "
 "that had ALREADY passed MFA, so replaying it never triggered a challenge. "
 "This is why our existing failed-login alerting saw nothing.\n\n"
 "THE CHAIN DIAGRAM - IMPORTANT BEFORE PRESENTING.\n"
 "Steps 3 and 4 (Cookie Theft, Azure Access) come from the investigation. Steps "
 "1 and 2 (Phishing Email, Malware Execution) DO NOT - they are assumed, and "
 "are drawn hollow and tagged ASSUMED for that reason.\n\n"
 "Specifically: no phishing email was ever identified, and no malware artefact "
 "- no file, no hash, no path - was recovered. What the investigation actually "
 "found at the start of the chain was a browser launched with a diagnostic "
 "flag; how that came about is unknown. It could have been a phishing email, "
 "but it could equally have been a malicious shortcut, a compromised download, "
 "or hands-on access to the laptop.\n\n"
 "If asked directly 'was it phishing?' the honest answer is that we don't know "
 "yet, and that finding out is priority 2 on slide 6. Do not let the diagram "
 "harden into an accepted fact - if executives believe the entry point is "
 "established, the single most important open action drops off the list.\n\n"
 "If you would rather not show unevidenced steps at all, delete the first two "
 "boxes and start the chain at Cookie Theft.",
 confirm=["Slide 2 - 'Phishing Email' and 'Malware Execution' are assumed, not "
          "evidenced; confirm or remove before presenting"])
footer(s, 2)


# ========================================================== 3. TIMELINE ====

s = new_slide()
slide_head(s, "Timeline", "Slide 3 of 8")
txt(s, 0.85, 1.72, 11.6, 0.34,
    "All events occurred within 20 minutes on 1 March 2025.", size=15,
    color=INK2)

# Two-series categorical encoding: which system the event happened on.
# Legend is mandatory for >= 2 series, so identity is never colour-alone.
lx = 9.15
for i, (col, lab) in enumerate([(SER_END, "On the staff laptop"),
                                (SER_CLOUD, "In our cloud accounts")]):
    dot = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(lx), Inches(2.22 + i * 0.30),
                             Inches(0.15), Inches(0.15))
    dot.fill.solid(); dot.fill.fore_color.rgb = col
    dot.line.fill.background(); dot.shadow.inherit = False
    txt(s, lx + 0.24, 2.19 + i * 0.30, 3.0, 0.26, lab, size=11, color=INK2)

# axis
axis_y = 4.15
# Axis stops shortly after the last marker (10.95") rather than running to the
# right margin - the first render left a long empty tail.
ax = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.95), Inches(axis_y),
                        Inches(10.45), Pt(2))
ax.fill.solid(); ax.fill.fore_color.rgb = RULE
ax.line.fill.background(); ax.shadow.inherit = False

events = [
    ("?",        "Entry point\nstill unknown",            None,      "up"),
    ("14:32",    "Browser put into\ndiagnostic mode",     SER_END,   "down"),
    ("14:33",    "Program reads\nthe browser",            SER_END,   "up"),
    ("14:35",    "Sign-in pass leaves\nthe laptop",       SER_END,   "down"),
    ("14:45",    "Account accessed\nfrom outside",        SER_CLOUD, "up"),
    ("14:52",    "Staff directory\nbrowsed",              SER_CLOUD, "down"),
]

x0, step = 1.35, 1.92
for i, (time, label, col, side) in enumerate(events):
    cx = x0 + i * step
    if col is None:
        m = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx - 0.115),
                               Inches(axis_y - 0.10), Inches(0.23), Inches(0.23))
        m.fill.solid(); m.fill.fore_color.rgb = SURFACE
        m.line.color.rgb = MUTED; m.line.width = Pt(1.5)
        m.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        m.shadow.inherit = False
        tcol, timecol = MUTED, MUTED
    else:
        m = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx - 0.115),
                               Inches(axis_y - 0.10), Inches(0.23), Inches(0.23))
        m.fill.solid(); m.fill.fore_color.rgb = col
        # 2px surface ring so adjacent marks never touch
        m.line.color.rgb = SURFACE; m.line.width = Pt(2)
        m.shadow.inherit = False
        tcol, timecol = INK, col

    # Alternate above/below the axis so labels cannot collide.
    if side == "up":
        txt(s, cx - 0.92, axis_y - 1.05, 1.84, 0.30, time, size=15, bold=True,
            color=timecol, align=PP_ALIGN.CENTER)
        txt(s, cx - 0.92, axis_y - 0.72, 1.84, 0.58, label, size=11.5,
            color=tcol, align=PP_ALIGN.CENTER, spacing=1.05)
    else:
        txt(s, cx - 0.92, axis_y + 0.28, 1.84, 0.30, time, size=15, bold=True,
            color=timecol, align=PP_ALIGN.CENTER)
        txt(s, cx - 0.92, axis_y + 0.61, 1.84, 0.58, label, size=11.5,
            color=tcol, align=PP_ALIGN.CENTER, spacing=1.05)

txt(s, 0.85, 5.95, 11.6, 0.6,
    "Ten minutes passed between the pass leaving the laptop and the account "
    "being accessed from outside.", size=13, italic=True, color=INK2)

notes(s,
 "Times are as recorded in the investigation summary. Technical caveat, not for "
 "the slide: no timezone was stated for either the laptop events or the cloud "
 "events. Since the two halves of this chain are linked mainly by their "
 "ordering, confirming the timezone is an open action - if one set is local "
 "time and the other UTC, the ordering changes.\n\n"
 "The precise gap between cookie exfiltration and cloud sign-in is 9 minutes "
 "38 seconds. Rounded to 'ten minutes' on the slide.")
footer(s, 3)


# =================================================== 4. BUSINESS IMPACT ====

s = new_slide()
slide_head(s, "Business Impact", "Slide 4 of 8")

# Status tiles. Every tile pairs its colour with an icon AND a text label, per
# the status-palette rule - warning and serious are sub-3:1 on a light surface,
# so colour must never be the only carrier of meaning.
tiles = [
    ("\u25B2", "CONFIRMED ACCESSED", ST_SERIOUS,
     "Our internal staff directory \u2013 names and team groupings were browsed."),
    ("\u25CF", "REACHABLE, NOT CONFIRMED", ST_WARNING,
     "Email and files belonging to the one affected staff member. We have not "
     "reviewed the records that would show whether these were opened."),
    ("\u25A0", "NOT YET CONFIRMED CONTAINED", ST_CRITICAL,
     "We cannot yet confirm the outsider's access has been cut off."),
]
tw, tx = 3.62, 0.85
for icon, label, col, bodytext in tiles:
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(tx), Inches(1.85),
                             Inches(tw), Pt(5))
    bar.fill.solid(); bar.fill.fore_color.rgb = col
    bar.line.fill.background(); bar.shadow.inherit = False

    card = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(tx), Inches(1.92),
                              Inches(tw), Inches(1.72))
    card.fill.solid(); card.fill.fore_color.rgb = WHITE
    card.line.color.rgb = HAIR; card.line.width = Pt(0.75)
    card.shadow.inherit = False

    txt(s, tx + 0.22, 2.10, 0.3, 0.3, icon, size=13, bold=True, color=col)
    txt(s, tx + 0.52, 2.12, tw - 0.75, 0.5, label, size=10.5, bold=True,
        color=col)
    txt(s, tx + 0.22, 2.62, tw - 0.44, 0.95, bodytext, size=12, color=INK2,
        spacing=1.15)
    tx += tw + 0.28

txt(s, 0.85, 3.98, 11.6, 0.3, "WHAT THIS MEANS", size=11, bold=True,
    color=MUTED)
bullets(s, 0.85, 4.32, 11.6, 2.0, [
    (None, "One staff account and one laptop are involved. We have found no "
           "sign that other staff or systems were affected."),
    (None, "No service outage, no data destroyed, no ransom demand. The "
           "behaviour looks like someone looking around rather than causing "
           "damage."),
    (None, "The staff member's password was not necessarily exposed - the "
           "outsider held a sign-in pass, not a password. This changes what we "
           "need to do to shut them out."),
    ("We cannot yet size the risk. ", "That depends on what this staff member "
           "has access to, which we need confirmed."),
], size=15, gap=8)

notes(s,
 "TO CONFIRM BEFORE PRESENTING:\n"
 "  1. Containment status. The third tile says 'not yet confirmed contained' "
 "because no record exists of session revocation being performed. If it HAS "
 "been done, update the tile to green/good and say so - but do not claim it "
 "without a record.\n"
 "  2. The affected user's role and data access, so the risk can actually be "
 "sized. Until then the deck cannot answer 'how bad is it'.\n\n"
 "If asked 'was any data stolen': the honest answer is that we have no "
 "evidence of business data being taken, but the logs that would show it have "
 "not been reviewed. Do not upgrade that to 'no data was stolen'. Note also "
 "that the sign-in pass itself did leave the laptop - so something was taken.",
 confirm=["Slide 4 - containment status (currently shown as NOT confirmed)",
          "Slide 4 - affected user's role and data entitlements, to size the risk"])
footer(s, 4)


# ====================================================== 5. OUR RESPONSE ====

s = new_slide()
slide_head(s, "Our Response", "Slide 5 of 8")

cols = [
    ("COMPLETED", ST_GOOD, "\u25CF", [
        "Reconstructed the full sequence of events across the laptop and our "
        "cloud accounts.",
        "Identified how the attack worked and why our existing alerts did not "
        "catch it.",
        "Built six new detection rules covering every stage of this attack.",
    ]),
    ("UNDERWAY", ST_WARNING, "\u25B2", [
        "Establishing how the attacker first got onto the laptop - the one "
        "question we cannot yet answer.",
        "Collecting the underlying records needed to corroborate our findings.",
    ]),
    ("TO CONFIRM", ST_CRITICAL, "\u25A0", [
        "Immediate containment actions - we have no record of what was "
        "actually done, or when.",
        "Which teams were involved in the response.",
    ]),
]
cw, cx = 3.62, 0.85
for label, col, icon, items in cols:
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(cx), Inches(1.80),
                             Inches(cw), Pt(5))
    bar.fill.solid(); bar.fill.fore_color.rgb = col
    bar.line.fill.background(); bar.shadow.inherit = False

    # Height trimmed from 3.55 - the first render left large empty areas below
    # the shorter columns. 2.85 rather than 2.62: at 2.62 the last line of the
    # longest column sat directly on the bottom border.
    card = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(cx), Inches(1.87),
                              Inches(cw), Inches(2.85))
    card.fill.solid(); card.fill.fore_color.rgb = WHITE
    card.line.color.rgb = HAIR; card.line.width = Pt(0.75)
    card.shadow.inherit = False

    txt(s, cx + 0.22, 2.05, 0.3, 0.3, icon, size=13, bold=True, color=col)
    txt(s, cx + 0.52, 2.07, cw - 0.75, 0.4, label, size=11, bold=True,
        color=col)

    tb = s.shapes.add_textbox(Inches(cx + 0.22), Inches(2.55),
                              Inches(cw - 0.44), Inches(2.7))
    tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = 1.16
        p.space_after = Pt(10)
        d = p.add_run(); d.text = "\u2022   "
        d.font.size = Pt(12.5); d.font.bold = True
        d.font.color.rgb = col; d.font.name = FONT
        r = p.add_run(); r.text = it
        r.font.size = Pt(12.5); r.font.color.rgb = INK2; r.font.name = FONT
    cx += cw + 0.28

txt(s, 0.85, 5.02, 11.6, 0.8,
    "Our investigation established what happened and produced new detections. "
    "What we cannot yet show is the response itself \u2013 the containment steps "
    "were not recorded, so we are not claiming them here.", size=13,
    italic=True, color=INK2, spacing=1.2)

notes(s,
 "This slide is deliberately honest about a gap, and that is a presentational "
 "risk you should be ready for. The 'TO CONFIRM' column will invite the "
 "question 'so what did we actually do?'\n\n"
 "The answer to prepare: the analysis work in column one is real and complete. "
 "The containment actions may well have been carried out - but no record of "
 "them exists, so putting them on an executive slide as completed would be "
 "asserting something we cannot evidence.\n\n"
 "BEFORE PRESENTING: get the actual containment record and the list of teams "
 "involved, then move those items into the COMPLETED column with dates. If the "
 "actions were never taken, slide 7 becomes urgent rather than routine.\n\n"
 "Note the recommended order matters: revoking the sign-in sessions must come "
 "BEFORE or WITH the password reset. A password reset alone does not invalidate "
 "a stolen pass, so doing it first leaves the outsider with working access.",
 confirm=["Slide 5 - record of containment actions actually taken, with times",
          "Slide 5 - which teams participated in the response"])
footer(s, 5)


# =================================================== 6. RECOMMENDATIONS ====

s = new_slide()
slide_head(s, "Recommendations", "Slide 6 of 8")
txt(s, 0.85, 1.72, 11.6, 0.34, "Top three priorities", size=15, bold=True,
    color=INK)

pri = [
    ("1", "Shut the outsider out, in the right order",
     "Cancel the stolen sign-in pass first, then reset the password. Doing it "
     "the other way round leaves their access working.", "Quick win",
     "Hours \u2013 no cost", ST_CRITICAL),
    ("2", "Find out how they got onto the laptop",
     "Until we know the entry point, we cannot be confident the same route is "
     "closed \u2013 or that this will not simply happen again.", "Quick win",
     "Days \u2013 existing team", ST_CRITICAL),
    ("3", "Tie sign-in passes to a specific device",
     "This is the change that structurally defeats this kind of attack: a "
     "stolen pass becomes useless on someone else's machine.", "Investment",
     "Licensing review needed", ST_WARNING),
]
ty = 2.18
for num, title, body, kind, cost, col in pri:
    card = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.85), Inches(ty),
                              Inches(11.6), Inches(1.18))
    card.fill.solid(); card.fill.fore_color.rgb = WHITE
    card.line.color.rgb = HAIR; card.line.width = Pt(0.75)
    card.shadow.inherit = False
    tab = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.85), Inches(ty),
                             Pt(5), Inches(1.18))
    tab.fill.solid(); tab.fill.fore_color.rgb = col
    tab.line.fill.background(); tab.shadow.inherit = False

    txt(s, 1.10, ty + 0.30, 0.5, 0.6, num, size=27, bold=True, color=col)
    txt(s, 1.68, ty + 0.17, 7.0, 0.34, title, size=16, bold=True, color=INK)
    txt(s, 1.68, ty + 0.55, 7.3, 0.55, body, size=12, color=INK2, spacing=1.1)

    kb = box(s, 9.25, ty + 0.24, 1.28, 0.34,
             ST_GOOD if kind == "Quick win" else SER_END, kind, size=10,
             color=WHITE)
    txt(s, 10.68, ty + 0.30, 1.65, 0.3, cost, size=10.5, bold=True, color=INK2)
    ty += 1.32

txt(s, 0.85, 6.20, 11.6, 0.55,
    "The two quick wins need no budget and no new tools \u2013 only decisions and "
    "existing staff time. The third needs a licensing review.", size=13,
    italic=True, color=INK2)

notes(s,
 "Resource requirements, if pressed for detail:\n"
 "  Priorities 1 and 2 - no new spend. Existing team, existing tooling.\n"
 "  Priority 3 - token protection / continuous access evaluation. This needs a "
 "licence-tier review; some of it also depends on Entra ID P2, which we should "
 "confirm we hold.\n\n"
 "The six detection rules already written are a further short-term item, but "
 "they cannot be deployed until validated against real log data - we currently "
 "have none to test against. Do not promise them as live.\n\n"
 "Worth stating plainly if the question comes up: Conditional Access rules on "
 "location and device are worth doing but will NOT stop this attack on their "
 "own, because they are mostly checked when the pass is first issued - not each "
 "time it is used. That is the gap priority 3 closes.",
 confirm=["Slide 6 - confirm licence tier (Entra ID P2) before committing to "
          "priority 3"])
footer(s, 6)


# ======================================================= 7. NEXT STEPS =====

s = new_slide()
slide_head(s, "Next Steps", "Slide 7 of 8")

hdr_y = 1.80
head = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.85), Inches(hdr_y),
                          Inches(11.6), Inches(0.42))
head.fill.solid(); head.fill.fore_color.rgb = NAVY
head.line.fill.background(); head.shadow.inherit = False
for label, xx, ww in [("Action", 1.05, 6.3), ("Owner", 7.45, 2.4),
                      ("By when", 9.95, 2.3)]:
    txt(s, xx, hdr_y + 0.10, ww, 0.28, label, size=11.5, bold=True,
        color=WHITE)

steps = [
    ("Cancel the stolen sign-in pass, then reset the password",
     "TO CONFIRM", "Immediately", ST_CRITICAL),
    ("Check whether the account approved any app permissions after the breach",
     "TO CONFIRM", "Within 24 hours", ST_CRITICAL),
    ("Identify how the attacker first reached the laptop",
     "TO CONFIRM", "This week", ST_CRITICAL),
    ("Collect the laptop and cloud records to corroborate our findings",
     "TO CONFIRM", "This week", ST_WARNING),
    ("Test and switch on the six new detection rules",
     "TO CONFIRM", "Within 30 days", ST_WARNING),
    ("Review licensing for tying sign-in passes to devices",
     "TO CONFIRM", "Next quarter", SER_END),
]
ry = hdr_y + 0.42
for i, (action, owner, when, col) in enumerate(steps):
    rowh = 0.54
    row = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.85), Inches(ry),
                             Inches(11.6), Inches(rowh))
    row.fill.solid()
    row.fill.fore_color.rgb = WHITE if i % 2 == 0 else RGBColor(0xF7, 0xF7, 0xF5)
    row.line.color.rgb = HAIR; row.line.width = Pt(0.5)
    row.shadow.inherit = False
    tab = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.85), Inches(ry),
                             Pt(4), Inches(rowh))
    tab.fill.solid(); tab.fill.fore_color.rgb = col
    tab.line.fill.background(); tab.shadow.inherit = False

    txt(s, 1.05, ry + 0.15, 6.3, 0.3, action, size=12.5, color=INK)
    txt(s, 7.45, ry + 0.15, 2.4, 0.3, owner, size=11.5, bold=True,
        color=ST_CRITICAL)
    txt(s, 9.95, ry + 0.15, 2.3, 0.3, when, size=11.5, color=INK2)
    ry += rowh

txt(s, 0.85, ry + 0.28, 11.6, 0.3, "FOLLOW-UP", size=11, bold=True,
    color=MUTED)
txt(s, 0.85, ry + 0.58, 11.6, 0.55,
    "Owners and a follow-up review date still need to be assigned \u2013 these are "
    "decisions for this meeting, not assumptions we have made on your behalf.",
    size=13, italic=True, color=INK2)

notes(s,
 "Every owner cell reads TO CONFIRM on purpose. Assigning names to actions "
 "without agreement would misrepresent commitments that nobody has made - and "
 "in an executive setting those names get taken as accepted.\n\n"
 "Use this slide to actually collect the assignments in the meeting, then "
 "reissue the deck with owners and dates filled in.\n\n"
 "The follow-up meeting date is likewise unset. Suggested cadence if asked: a "
 "short review within one week to confirm the first three actions are done, "
 "then a 30-day checkpoint on detections.\n\n"
 "The first two actions are time-critical for a reason - the app-permissions "
 "check matters because an approved app permission would survive cancelling the "
 "sign-in pass, quietly restoring the outsider's access.",
 confirm=["Slide 7 - owner for each of the six actions",
          "Slide 7 - follow-up review date"])
footer(s, 7)


# ======================================================== 8. QUESTIONS =====

s = new_slide()
band = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(SW), Inches(0.28))
band.fill.solid(); band.fill.fore_color.rgb = NAVY
band.line.fill.background(); band.shadow.inherit = False

txt(s, 0.95, 1.65, 11.4, 1.0, "Questions", size=48, bold=True, color=NAVY)
ln = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.95), Inches(2.78),
                        Inches(2.2), Pt(3))
ln.fill.solid(); ln.fill.fore_color.rgb = SER_END
ln.line.fill.background(); ln.shadow.inherit = False

card = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.95), Inches(3.25),
                          Inches(5.5), Inches(2.35))
card.fill.solid(); card.fill.fore_color.rgb = WHITE
card.line.color.rgb = HAIR; card.line.width = Pt(0.75)
card.shadow.inherit = False
txt(s, 1.25, 3.50, 4.9, 0.3, "CONTACT", size=11, bold=True, color=MUTED)
txt(s, 1.25, 3.82, 4.9, 0.34, "Security Operations", size=18, bold=True,
    color=INK)
txt(s, 1.25, 4.22, 4.9, 0.3, "Report prepared by Chioma Orji", size=13,
    color=INK2)
txt(s, 1.25, 4.62, 4.9, 0.3, "Email:  TO CONFIRM", size=13, bold=True,
    color=ST_CRITICAL)
txt(s, 1.25, 5.00, 4.9, 0.3, "Incident reference:  IR-2025-0301-001", size=13,
    color=INK2)

card2 = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(6.85), Inches(3.25),
                           Inches(5.5), Inches(2.35))
card2.fill.solid(); card2.fill.fore_color.rgb = WHITE
card2.line.color.rgb = HAIR; card2.line.width = Pt(0.75)
card2.shadow.inherit = False
txt(s, 7.15, 3.50, 4.9, 0.3, "FULL REPORT", size=11, bold=True, color=MUTED)
txt(s, 7.15, 3.82, 4.9, 0.6,
    "Incident Response Report\nIR-2025-0301-001", size=15, bold=True,
    color=INK, spacing=1.15)
txt(s, 7.15, 4.52, 4.9, 0.75,
    "Includes the full technical analysis, evidence inventory, and the "
    "outstanding items that must be closed before the report is final.",
    size=12, color=INK2, spacing=1.15)
txt(s, 7.15, 5.28, 4.9, 0.3, "Classification: CONFIDENTIAL", size=11,
    bold=True, color=ST_CRITICAL)

txt(s, 0.95, 6.05, 11.4, 0.4,
    "This briefing is a draft. The findings are not yet corroborated by "
    "underlying records \u2013 see the full report for what remains outstanding.",
    size=12, italic=True, color=INK2)

notes(s,
 "Contact email is left as TO CONFIRM rather than filled in - the right address "
 "for an executive audience is a team or SOC mailbox, not an individual's "
 "personal address. Substitute the correct one.\n\n"
 "The full report lives at complex-analysis/Incident-Response-Report-"
 "IR-2025-0301-001.docx. If anyone asks for it, note it is also a draft and "
 "carries ten outstanding gaps at Appendix D.\n\n"
 "Likely hard question: 'Are we sure this even happened as described?' Honest "
 "answer - the sequence is technically coherent and internally consistent, but "
 "no log evidence has been attached to any step yet. That is why collecting the "
 "records is on the next-steps list.",
 confirm=["Slide 8 - contact email address for the deck"])
footer(s, 8)


# ------------------------------------------------------------------ save ---

prs.save(OUT)
print("Written: %s" % OUT)
print("Size: %.1f KB" % (os.path.getsize(OUT) / 1024.0))
print("Slides: %d" % len(prs.slides.__iter__.__self__._sldIdLst))
print()
print("TO CONFIRM items flagged in speaker notes (%d):" % len(TO_CONFIRM))
for c in TO_CONFIRM:
    print("  - %s" % c)
