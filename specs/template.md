# [Feature Name]

## Overview

<!-- 2-3 sentences: what problem does this solve, who benefits, and what's the core value proposition? -->

## Design Decisions

<!-- Each subsection below represents an open decision. Mark each OPEN or CLOSED.
     For closed decisions: state the choice and rationale.
     For open decisions: list the options considered and any constraints. -->

### Storage / Persistence

<!-- How and where is data stored? Options typically include: in-memory only, file-based (JSON/CSV), SQLite, external DB, cloud service. Consider: dependencies, portability, query needs, data volume. -->

**Status:** OPEN

### Data Model

<!-- What data is captured? Define the schema or structure. Consider levels of detail (summary only vs. granular) and the tradeoff between disk usage and usefulness. -->

**Status:** OPEN

### Trigger / Lifecycle

<!-- When does this feature activate? Automatically on an event, explicitly by user action, or both? What opt-out/opt-in mechanism exists? Are there guards (e.g. minimum thresholds) to avoid noise? -->

**Status:** OPEN

### Identification & Metadata

<!-- How are records identified? Auto-generated IDs, user-provided labels, tags, or a combination? What metadata is attached for filtering/searching? -->

**Status:** OPEN

### Retention / Cleanup

<!-- How long is data kept? Options: forever (manual delete), max count, max age, configurable. Consider storage growth estimates. -->

**Status:** OPEN

### Configuration

<!-- What CLI flags, env vars, or config file options control this feature? List each with its default and description. -->

**Status:** OPEN

## Web UI

<!-- Skip this section if the feature has no UI component. -->

### Location / Navigation

<!-- Where does this appear in the UI? New tab, new page/route, sidebar, modal, inline widget? Should fit the existing UI patterns. -->

**Status:** OPEN

### Primary View

<!-- What does the user see first? Describe the layout: table columns, card contents, chart type, etc. Include an example row/item if helpful. -->

**Status:** OPEN

### Detail / Interaction Views

<!-- What happens when the user drills in or takes action? Comparison views, expanded details, edit modals, confirmation dialogs, etc. -->

**Status:** OPEN

## CLI Access

<!-- Skip this section if the feature has no CLI component. -->

<!-- How is this feature accessed from the command line? Subcommands, flags, output format (table, JSON). -->

**Status:** OPEN

## CLI Flags Summary

<!-- Final consolidated table of all flags introduced by this feature. -->

| Flag | Default | Description |
|------|---------|-------------|
| | | |

## Integration Points

### Python Backend

<!-- Which existing modules/events/classes does this touch? New modules or endpoints to create? -->

### React Frontend

<!-- New components, state slices, API hooks, routes? -->

## Open Questions

<!-- Anything unresolved that came up during design but wasn't closed. Remove this section when all questions are answered. -->

- 
