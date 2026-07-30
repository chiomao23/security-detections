---
# Frontmatter required by the /ingest-ti command (.claude/commands/ingest-ti.md).
# Populate source_url and extraction_date when the report is actually ingested —
# an un-sourced TI document cannot be audited later.
source_url: TBD
extraction_date: TBD
report_date: 2025-03-01
campaign_name: TBD
---

# Threat Intelligence — 2025-03-01 Campaign

<!--
  Owner: /ingest-ti command. Sections mirror that command's Step 2 and Step 3
  output spec, in order.

  Filename convention is analysis/ti-[date]-[campaign-name].md, so rename this
  file once the campaign name is known (e.g. ti-2025-03-01-<actor>.md) and
  update the pointer in correlation.md.

  Generate by running:  /ingest-ti <report-url>
-->

## Threat Overview

<!-- Straight from the report — do not embellish beyond what the source states. -->

- **Campaign / threat actor:** _TBD_
- **Aliases:** _TBD_
- **Target industries:** _TBD_
- **Target regions:** _TBD_
- **Time period of activity:** _TBD_
- **Report publication date:** 2025-03-01

## TTPs

<!--
  One table row per technique, grouped by ATT&CK tactic in kill-chain order.
  Confidence reflects how much DETAIL the report gives — a technique merely
  name-dropped with no procedure described is low confidence, however
  authoritative the publisher.

  Link format: https://attack.mitre.org/techniques/T1566/001/
-->

### Initial Access
| Technique ID | Name | How it was used | Confidence |
|---|---|---|---|
| | | | |

### Execution
| Technique ID | Name | How it was used | Confidence |
|---|---|---|---|
| | | | |

### Persistence
| Technique ID | Name | How it was used | Confidence |
|---|---|---|---|
| | | | |

### Privilege Escalation
| Technique ID | Name | How it was used | Confidence |
|---|---|---|---|
| | | | |

### Defense Evasion
| Technique ID | Name | How it was used | Confidence |
|---|---|---|---|
| | | | |

### Credential Access
| Technique ID | Name | How it was used | Confidence |
|---|---|---|---|
| | | | |

### Discovery
| Technique ID | Name | How it was used | Confidence |
|---|---|---|---|
| | | | |

### Lateral Movement
| Technique ID | Name | How it was used | Confidence |
|---|---|---|---|
| | | | |

### Collection
| Technique ID | Name | How it was used | Confidence |
|---|---|---|---|
| | | | |

### Command and Control
| Technique ID | Name | How it was used | Confidence |
|---|---|---|---|
| | | | |

### Exfiltration
| Technique ID | Name | How it was used | Confidence |
|---|---|---|---|
| | | | |

### Impact
| Technique ID | Name | How it was used | Confidence |
|---|---|---|---|
| | | | |

## Indicators of Compromise

<!--
  Keep the Type vocabulary aligned with endpoint.md and cloud.md so all three
  IOC tables can be joined in correlation.md.
  Note whether each IOC is atomic (a hash) or ephemeral (a rotating C2 IP) —
  it changes how long the indicator is worth hunting on.
-->

| Type | Value | Context | Durability |
|---|---|---|---|
| _ip / domain / sha256 / path / regkey / email_ | | | _atomic / ephemeral_ |

## Simulation Plan

<!--
  Atomic Red Team mapping. Prioritize by: high confidence AND an atomic test
  exists. Techniques without a test are still worth listing — they are the
  candidates for a hand-built simulation.
-->

| Priority | Technique ID | Atomic test(s) | Confidence | Notes |
|---|---|---|---|---|
| 1 | | | | |

### Techniques with no atomic test available
<!-- These need manual emulation or an explicit decision not to test. -->

- _TBD_

## Relevance to This Investigation

<!--
  Not part of the /ingest-ti spec — added so this file connects back to the
  local incident instead of sitting as isolated reading. Fill in after
  endpoint.md and cloud.md have findings.
-->

| TI technique | Observed locally? | Where | Notes |
|---|---|---|---|
| | _yes / no / unknown_ | | |
