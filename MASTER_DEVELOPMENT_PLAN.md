# Knowledge Graph 2.0 — Master Development Plan

**Status:** Living strategic plan  
**Last reviewed:** 4 December 2026  
**Primary repository:** `HolgerBuick/colab-knowledge-graph`  
**Purpose:** Keep the long-term vision, binding architectural decisions, current state, and near-term development priorities in one place.

> **Neue Sitzung in Claude Code? Zuerst `CLAUDE.md` lesen** (Wurzelverzeichnis, wird automatisch geladen): aktuelle Kurzfassung, Arbeitsregeln, Befehle, Stand. Dieses Dokument ist die lange Entstehungsgeschichte. Seit 2026-12-08 hat die Lern-App (`learning-app/`) Vorrang, die Wissensdatenbank (Abschnitte 1–31) ruht. Siehe Abschnitte 32–36.

> This document consolidates the strategic decisions and project history available from prior ChatGPT conversations, including the independent Claude Code review and the Gemini review. It is a working synthesis, not a claim that every historical chat or every source file has been exhaustively audited. Items whose current implementation has not been rechecked are explicitly marked for verification.

---

## 1. Product vision

Build a **universal, domain-independent knowledge graph platform** that can represent and explore structured knowledge across many fields, including:

- Biology and medicine
- Physics and chemistry
- Electronics and electrical engineering
- Computer science and mathematics
- Geography, history, and other disciplines

The platform should help a person and AI systems build, inspect, question, validate, and improve a shared body of structured knowledge.

The goal is not to create another Wikipedia-like collection of pages, nor an overloaded visual graph. The user should be able to understand both:
1. the individual knowledge elements; and
2. the meaningful relationships and statements connecting them.

The system should avoid sending enormous JSON datasets into an LLM context. Instead, AI agents should retrieve only the relevant graph records through well-defined tools and services.

### Intended user experience

- Clear, English-language interface and content.
- A useful overview of graph elements and their connections.
- Search, filtering, navigation, and focused detail views.
- Controlled editing of graph data.
- Import and export of JSON.
- Local/offline use after the graph has been exported or made available locally.
- The same graph data usable by the HTML application and the Python/AI environment.

---

## 2. Target architecture

The platform has two principal working environments that use the **same JSON graph and the same rules**.

### A. HTML / JavaScript application

The browser application is the human-facing interface for:

- Viewing and navigating nodes, statements, and their relationships.
- Searching and filtering.
- Creating and editing graph records through the approved graph interface.
- Reviewing agent proposals.
- Importing and exporting graph JSON.
- Running in supported environments such as a local browser and the Colab-hosted workflow.

**Existing-app constraint:** `PhysioApp(4).html` was identified as the preferred existing application basis in earlier planning. Do not casually replace it with a second app or use `SYNAPSE_Knowledge_Atlas.html` as the basis. The later KG 2 starter HTML is a deliberately minimal implementation used to connect the new graph model; its relationship to the longer-term app should be kept explicit rather than allowing two competing products to grow.

### B. Python / Google Colab environment

Python is responsible for:

- Loading and validating the graph.
- Graph services and controlled mutations.
- AI research and analysis workflows.
- MCP tools for targeted graph access.
- Proposal creation, validation, review, and approval.
- Tests, backups, and change history.

The notebook should remain usable from a mobile device. GitHub is the source for updating the notebook and related project files; the tested GitHub-to-Colab update mechanism should be retained and improved rather than reverting to manual code copying.

### C. Shared data contract

Both environments must work against the same graph format and equivalent rules. They may have separate implementations in JavaScript and Python, but they must not silently diverge in their interpretation of graph records or permitted changes.

---

## 3. Binding architectural decisions

These are decisions already established in prior project discussions. Change them only after an explicit review.

1. **One active GraphStore per graph/application instance.** Do not reintroduce a permanent `test_store` or recommend synchronizing it. Use isolated graph copies or backups for testing.
2. **GraphService is the central write boundary.** All writes from the HTML application, tools, or other components must pass through the service and its validation rules.
3. **AI agents are read-only with respect to the production graph.** Agents may research and prepare proposals, but must not directly mutate the active graph.
4. **Human approval is required before proposal changes are committed.** The proposal workflow must have explicit approve/reject steps.
5. **Proposals are tied to a specific graph identity and revision.** A proposal prepared against an older graph must not silently overwrite newer work.
6. **Validate every mutation.** Schema validation is necessary, but it is not a scientific truth checker.
7. **Back up and log accepted changes.** Keep a traceable change history and protect important reference records.
8. **Open World principle.** Preserve conflicting statements, competing evidence, and differing assessments instead of forcing premature consensus.
9. **No canonical `edges` collection.** Relationships are represented through the statement-centered model and its related collections.
10. **The graph is the shared source of truth.** The UI, Python services, and agents are interfaces or controlled processors of that graph, not separate competing stores.

---

## 4. Knowledge Graph 2.0 data model

The current model is **Knowledge Graph 2.0 Draft 1**.

Schema:
- `knowledge_graph_schema_2_0_draft_1.json`
- Schema ID: `urn:knowledge-graph:2.0.0-draft.1`

Reference graph:
- `knowledge_graph_reference_2_0_draft_1.json`

Main collections:

- `nodes`
- `statements`
- `models`
- `sources`
- `evidence_items`
- `evidence_links`
- `statement_relations`
- `assessments`
- `vocabularies`
- `change_log`

The model is statement-centered: a statement expresses a claim or relationship, and evidence and assessments can be attached without pretending that all knowledge is certain or uncontested.

The validator checks structural and rule compliance. It does **not** determine whether a scientific statement is true.

Prior project notes report that the reference graph validated and that the validator/package had a substantial automated test suite. Those historical test counts should be re-run against the current saved notebook/package before being treated as the present baseline.

---

## 5. AI agent and proposal workflow

The intended workflow is:

1. The agent receives a research or graph-improvement task.
2. It searches the graph and relevant schema/vocabulary first.
3. It gathers sources and evidence as needed.
4. It drafts proposed nodes, statements, evidence links, or updates.
5. The proposal is validated against the schema and current graph rules.
6. The proposal is staged separately; the active graph remains unchanged.
7. A human reviews the proposed changes.
8. On explicit approval, GraphService rechecks the proposal against the current graph/revision and commits it atomically.
9. The accepted changes are backed up and recorded in the change log.

Rejected proposals must not alter production data.

### The “Add agent proposal” button

A button labelled **“Add agent proposal”** has been noticed in the current interface, but the user reports that it does not work. Its presence does not prove that the complete workflow is connected.

Treat this as a **known UI defect / verification task**, not as a working feature. Before changing it, inspect:
- what action the button is wired to;
- whether the expected proposal data structure exists;
- whether it calls the correct proposal/GraphService API;
- whether errors are visible to the user;
- whether a staged proposal appears in a reviewable list;
- whether approval/rejection is safe and revision-aware.

Do not solve the visual button in isolation. It must connect to the real, validated proposal pipeline.

Historical implementation notes:
- Earlier proposal logic was repaired for recursive partial merges, current-graph revalidation, valid-only approval, change logging, and rollback/status protection; a focused 7/7 test run was reported at that time.
- Later isolated tests reported that proposal staging/approval and the HTML bridge worked in a test setup without changing the production graph.
- The later review still identified persistence and revision/hash safeguards as areas requiring attention. Therefore, the current end-to-end state must be retested rather than inferred from old isolated tests.

---

## 6. Independent reviews and lessons

### Claude Code review

Claude Code was used as an **independent analysis/review tool**, initially with an explicit restriction: inspect the actual Python/notebook/schema architecture and give an opinion, but do not change project code.

The review examined areas such as GraphStore, GraphService, MCP, agents, proposal integrity, security, and missing functionality. The summarized findings included:

- Incomplete protection of reference records.
- External file changes not always detected.
- Change-log information potentially trusted from the caller.
- Proposal updates potentially overwriting newer or existing data.
- Persisted tests not reliably testing the intended behavior.
- Proposal staging not durably persisted.
- No real external MCP transport in the reviewed implementation.

The review was summarized as findings F1–F9 and recommendations R1–R10. The full original Claude report should remain the detailed source when available; this plan records the strategic implications, not a fabricated reconstruction of every numbered item.

### Gemini review

The Gemini review broadly supported the same target architecture:
- one GraphStore;
- one central GraphService write path;
- agent isolation and MCP write restrictions;
- proposal staging separated from production commits;
- transactional HTML bridge.

It also highlighted unresolved concerns including persistent proposal staging, graph hash checks before commit, and ensuring the intended target service is actually used rather than an unintended global service.

### How to use external AI reviewers

Claude, Gemini, and other coding agents should be treated as reviewers or assistants, not as authorities that can silently change the project. Give them the current relevant files and ask them to distinguish:
- confirmed defects;
- risks;
- recommendations;
- assumptions;
- tests that demonstrate a fix.

Any suggested code change must be tested and then integrated into the saved, permanent source/notebook cells. Do not rely on temporary runtime patches as the final implementation.

---

## 7. Current project state (last known, not all re-verified on this date)

- The KG 2.0 Draft 1 schema, reference graph, validator, and Python project structure exist.
- A GraphService-centered architecture was implemented in the Colab development work.
- The MCP tool set was reported to expose focused graph-reading and record-management functions; write calls were blocked by default through the agent-facing call path.
- Isolated tests had exercised CRUD, proposal staging/approval/rejection, and the HTML bridge.
- A minimal HTML application was generated from the Colab project.
- GitHub-to-Colab notebook updating was tested successfully. The user confirmed that updating the code from GitHub worked automatically by rerunning the designated cells (not by manually pasting code).
- The latest known notebook name is `Knowledge_Graph_2_Starter_Restructured_20261128.ipynb`.
- The dedicated repository `HolgerBuick/colab-knowledge-graph` contains the notebook, starter HTML, README, and GitHub/Colab sync test. A copy of the notebook also exists in `HolgerBuick/BigDisplay`; the dedicated KG repository is the natural home for the KG master plan and project files.
- The user reports an “Add agent proposal” control in the running app, but the current committed HTML source has no proposal-creation control; it only supports listing, inspecting, approving, and rejecting proposals. The source/bridge integration is incomplete.
- The active Colab graph contains the node `n.nucleus` (`names.en = "Nucleus"`, `names.de = "Zellkern"`) but no statement references it. The node is genuinely isolated in this graph; this is a data fact, not evidence that the node search or renderer failed. Do not add synthetic relationships merely to make it appear connected.

Because some of these notes describe earlier test runs, the next development session should verify the actual saved notebook and current graph state.

---

## 8. Near-term roadmap

The following order minimizes the risk of building new features on top of an unreliable write path.

### Priority 1 — Establish the current baseline

- Inspect the current GitHub notebook and HTML files, not just old runtime output.
- Identify the active graph file, graph ID/revision, and current initialization path.
- Run a concise health check: schema, reference graph, GraphStore, GraphService, MCP, proposal subsystem, and HTML bridge.
- Treat the isolated `n.nucleus` record as an existing graph-data condition; no additional diagnostic graph work is required.
- Complete the proposal creation-to-review path in the committed HTML app and Python bridge, keeping explicit human approval and revision checks.

**Completion condition:** We know which saved code is active, which tests pass, and why the visible proposal action currently fails.

### Priority 2 — Make the core graph editing path reliable

- Confirm that the HTML application reads the intended graph.
- Route add/update/delete operations through GraphService only.
- Confirm schema validation, reference protection, and useful error reporting.
- Verify that accepted changes persist to the intended JSON file.
- Test export and re-import, including a round trip that preserves graph content.

**Completion condition:** A human can safely edit graph data in the UI, save it, export it, and load it again without bypassing GraphService.

### Priority 3 — Complete proposal safety and persistence

- Repair the “Add agent proposal” UI integration.
- Ensure proposal staging survives the intended session/restart boundary.
- Bind every proposal to graph ID and revision.
- Check graph revision and/or content hash immediately before commit.
- Revalidate against the current graph at approval time.
- Make approval atomic; rejected or stale proposals must not partially change production data.
- Ensure change-log entries are generated by trusted service logic.
- Add end-to-end tests from UI action through staging, review, approval/rejection, and persisted graph result.

**Completion condition:** An agent can prepare a proposal, a human can inspect it, and only an explicit safe approval can change the graph.

### Priority 4 — Make the agent genuinely useful

- Provide targeted read tools for graph summary, node lookup/search, statements, model statements, evidence, record lookup, and vocabulary.
- Keep the agent's default graph access read-only.
- Let it produce well-structured proposals with source/evidence references.
- Test research tasks on real topics and evaluate whether the agent finds existing knowledge before proposing duplicates.
- Keep prompts and retrieved context focused; do not send the entire graph to the model.

**Completion condition:** The agent can research and prepare useful, traceable graph improvements without direct write access.

### Priority 5 — Improve the human-facing knowledge interface

- Make the overview of nodes and statements easy to understand.
- Make connections discoverable without returning to an overloaded global graph visualization.
- Improve search, filters, detail inspection, and editing.
- Provide a clear proposal review area.
- Preserve English UI/content and local JSON import/export.
- Avoid parallel app rewrites; consolidate deliberately around the agreed app direction.

**Completion condition:** The app is useful for exploring and maintaining a growing graph, not merely displaying a technical test dataset.

### Priority 6 — Harden portability and integration

- Keep GitHub as the maintained source for notebook/app files.
- Keep the tested GitHub-to-Colab update workflow simple and mobile-friendly.
- Verify local-browser use and offline export/import.
- Review persistence and backup behavior for Colab sessions and local use.
- Decide what external MCP transport is actually needed and implement it only when there is a concrete use case.

**Completion condition:** The project can be updated, resumed, and used in its intended environments without fragile manual reconstruction.

---

## 9. Later / strategic capabilities

These are longer-term directions, not immediate commitments:

- Richer evidence quality, provenance, and assessment workflows.
- More advanced domain vocabularies and reusable graph templates.
- Multiple specialized agents collaborating through the same controlled graph interface.
- Cross-domain queries and models.
- More robust source discovery and source quality assessment.
- Additional visualization and analysis tools where they improve comprehension.
- A stable external MCP interface if/when external clients need it.
- Broader validation datasets spanning biology, physics, chemistry, engineering, computer science, mathematics, geography, and history.

New capabilities should be added only when the core data model, service boundary, and proposal safety are dependable.

---

## 10. Development rules and working method

These are practical rules for future work:

1. Work from the actual current saved files and cells, not assumptions about a previous runtime.
2. Make changes in coherent, understandable steps.
3. Label every Colab code cell as one of:
   - **PERMANENT** — keep in the notebook, with its intended location.
   - **TEMPORARY DIAGNOSTIC** — run to inspect something, then delete.
   - **SESSION PATCH** — temporary runtime-only patch; later integrate into permanent source or remove.
4. Test a proposed fix before integrating it into permanent cells.
5. After integration, restart/re-run the relevant notebook sequence and retest; do not treat a successful temporary patch as completion.
6. Keep notebook output concise and actionable.
7. Preserve the production graph during tests; use isolated copies or backups, not a second permanent test store.
8. Prefer a few coherent, copy-ready steps over many tiny manual edits.
9. Do not introduce new architecture merely because an AI reviewer suggests it. Compare it with the binding decisions above.
10. Update this plan when a meaningful decision changes or a roadmap item is completed.

---

## 11. Change log for this plan

| Date | Update |
|---|---|
| 2026-12-04 | Initial consolidated master plan created from available project history, including the KG 2.0 architecture, Claude/Gemini review summaries, GitHub–Colab workflow, and current near-term priorities. |
| Future | Add dated entries whenever priorities, binding decisions, or implementation status materially change. |

## 12. Immediate next action

Continue with **Priority 3**: implement the missing proposal-creation action and align the HTML review states with the Python proposal statuses. Preserve the existing graph; do not create artificial Nucleus statements. Keep proposal persistence and revision/hash safeguards as explicit acceptance criteria.


---

## 13. Baseline inspection — 2026-12-05 (GitHub main)

The following findings were verified by reading the current committed notebook and HTML source on the repository's `main` branch. No source code was changed during this inspection.

### Files inspected

- `Knowledge_Graph_2_Starter_Restructured_20261128.ipynb` — 31 cells; HTML application is embedded in cell 21.
- `Knowledge_Graph_2_Starter.html` — separate minimal starter; it does not contain the agent proposal panel or the node edit controls.
- This master plan.

### Confirmed proposal workflow defects

1. **No create-proposal action in the current UI source.** The embedded app creates an “Agent proposals” panel with “Refresh proposals”, lists proposals, and supports opening/reviewing them. It does not contain an action to start an AI proposal. The exact label “Add agent proposal” is absent from the current committed notebook app source. If that label is visible in a running Colab app, the runtime is displaying a different/generated version than the current GitHub source, or an additional UI layer not present in the committed app cell.
2. **The bridge cannot create proposals.** The registered `kg.app_bridge` actions include `list_proposals`, `get_proposal`, `approve_proposal`, and `reject_proposal`; they do not include an action that calls `draft_knowledge_proposal()` or `stage_proposal()`.
3. **Proposal status mismatch blocks review actions.** Python stages proposals with statuses `staged_valid` or `staged_with_errors`. The JavaScript proposal detail renderer only treats `pending`, `staged`, and `needs_review` as reviewable. Consequently, a normal `staged_valid` proposal is treated as “not in a pending state”, and its Approve/Reject controls are not rendered.
4. **Proposal staging is currently in-memory only.** The production collection is initialized as `PROPOSALS = {}`. The inspected proposal pipeline contains no persistence/load path for this collection. Staged proposals therefore do not survive a kernel restart.
5. **The current GitHub app has an Edit node control.** It is created in the node detail renderer when connected to Colab. The separate minimal starter HTML has neither this edit control nor the proposal panel.

These are source-level findings. The user-visible “Add agent proposal” control should be traced against the exact HTML currently running in Colab before deciding whether it came from an older runtime artifact or an uncommitted/generated app version.

### “Nukleus has no statements” — current interpretation

- The committed notebook source contains no literal `Nukleus` node or test record, so the graph data that produced the observation is not in the inspected GitHub source.
- The bridge's `get_node` implementation collects statements where the node is either the statement's `subject_id`, or the node reference in `object.node_id` / `object.id`. This is consistent with the statement-centered graph model.
- The earlier Colab observation was that Nukleus remained isolated until it had actual relationship statements. That is consistent with the current visualization: a node with no connected statements has no relationship lines. It is not, by itself, evidence of a rendering defect.
- To verify the data itself, inspect the active Colab graph for statements referring to Nukleus's exact node ID. Do not invent statements merely to make the visualization look connected.

### Priority 1 outcome

The current GitHub source has been inspected. The proposal feature is not end-to-end complete; the next implementation work should address the missing UI/bridge draft action, the proposal status mismatch, and durable proposal storage as one coherent workflow. Before modifying code, capture the exact runtime HTML/version shown in Colab and verify the active graph's Nukleus node ID and matching statements.

**No application code was modified in this baseline inspection.**


## 14. Follow-up verification and development direction — 2026-12-05

The active Colab runtime was inspected without modifying graph data.

### Verified graph finding: Nucleus

- The graph contains 13 nodes and 11 statements.
- The Nucleus node is `id: "n.nucleus"` with multilingual names under `names.en` and `names.de`.
- The initial diagnostic searched the obsolete/simple `name` field and therefore missed the node. The correct search must inspect `names.en` (or the complete record).
- A full-record search found the node. A separate search across all 11 statements found **no statement referencing `n.nucleus`**.
- Conclusion: Nucleus exists and is isolated in the active graph. The “has no statements” observation is consistent with the current data. No graph mutation is warranted, and no artificial biological relationship should be added just for display purposes.
- This is a data-content observation, not a defect in the HTML node-name renderer: the committed HTML's `nodeName()` already resolves `node.names` before the legacy `node.name` field.

### Verified proposal implementation gap

- The committed HTML proposal panel has a “Refresh proposals” action and supports listing, viewing, approving, and rejecting.
- The committed panel does **not** contain a proposal-creation button/action.
- The Python bridge likewise has no create/draft action; it currently exposes list/get/approve/reject.
- Python stages valid proposals with status `staged_valid` and invalid ones with status `staged_with_errors`; the HTML review renderer does not recognize either status as reviewable. This prevents the normal valid staged proposal from showing its approval/rejection controls.
- Proposal staging is held in the in-memory `PROPOSALS` dictionary and is lost on kernel restart. Persistence remains a required part of a complete workflow.

### Development instruction

The user explicitly asked to stop spending time on alternate/test graphs and resume application development. Work directly in this repository's committed files where possible. Preserve the active graph and existing synthetic fixture. The next implementation target is the end-to-end proposal creation and review workflow, with safe human approval through GraphService. Update this plan when implementation status changes.


## 15. Proposal workflow implementation — 2026-12-05

The notebook proposal workflow was extended directly on GitHub (commit `1e28aa6aaa524798f353f478935ce4f05cebab2f`).

### Implemented in the committed notebook

- The Colab bridge now accepts `start_agent_proposal` and `get_proposal_job` actions.
- AI proposal drafting runs as a background asyncio task, so the bridge can return a job ID immediately and the HTML interface can poll for completion.
- The HTML proposal panel now provides a task input and an **Ask AI to create proposal** action.
- On completion, the interface refreshes the proposal list and opens the newly staged proposal for inspection.
- The HTML review logic now recognizes Python's `staged_valid` and `staged_with_errors` states. Valid proposals can be approved; proposals with validation errors can be inspected/rejected but not approved.
- All graph changes remain behind the existing explicit approval path and GraphService revision checks. Starting a proposal does not mutate the graph.

### Verification status and remaining work

- The updated notebook JSON was committed successfully and the edited bridge/UI sections passed simple source-presence checks.
- This is **not yet runtime-tested in Colab**. The next step is to refresh the synchronized notebook, rerun the bridge registration cell and HTML build/display cells, then try one small AI proposal and verify that it appears for review without changing the graph revision.
- Proposal persistence across kernel restarts is still unresolved. The current `PROPOSALS` and `PROPOSAL_JOBS` registries are in memory; durable storage must be designed and tested before treating proposals as restart-safe.
- The Nucleus finding remains unchanged: `n.nucleus` exists and currently has no statements. No graph data was changed in this implementation.

## 16. Agent token-budget investigation — 2026-12-05

The user reported that creating a proposal for the isolated Nucleus node failed at the Groq provider with:

- Model: `openai/gpt-oss-120b`
- Groq service tier: `on_demand`
- Token-per-minute limit: 8,000
- Request reported by Groq: 11,888 tokens
- Error code: `413` / `rate_limit_exceeded`

This is a provider request-budget failure. It is not evidence that the graph is invalid, that Nucleus is malformed, or that the proposal validator rejected the proposal. No proposal was created.

### Source inspection findings (GitHub main, 2026-12-05)

The following were confirmed by inspecting the committed notebook. These findings explain likely sources of the initial request size, but the exact provider-side token accounting has not yet been measured locally.

1. **The entire graph is not copied into the initial proposal prompt.** `draft_knowledge_proposal()` takes a graph snapshot, but `_build_graph_summary()` sends only collection counts, graph title/schema metadata, graph ID, and revision. It does not serialize all node/statement records into the initial prompt.
2. **The agent's system instruction is unusually large.** The literal `SYSTEM_INSTRUCTION` in Agent 1 is 26,362 characters before the adaptive methodology rules are appended.
3. **Agent 2 appends another 2,159 characters of methodology-selection rules** to the system instruction. These rules are therefore part of the standing instruction sent to the provider, not merely optional advice selected for an individual task.
4. **The sole exposed Groq tool is `build_context`, but its description is substantial.** Its Python docstring describes the BASIC language and examples; the source portion inspected is about 6,122 characters from the tool definition onward. The actual transmitted function schema and description should be measured from the constructed `GROQ_TOOLS` object.
5. **The proposal function adds a second set of task/retrieval instructions.** It appends a fixed instruction block to the user's task, including target-node lookup, incoming/outgoing statement retrieval, MERGE/RETURN requirements, graph summary, and required JSON output keys.
6. **The standing Agent 1 instructions contain a graph-wide retrieval rule.** For broad audits and several relationship/evidence-related task categories, they direct the agent to retrieve up to 100 records from each of seven collections (nodes, statements, models, statement relations, evidence links, evidence items, and sources). This is inappropriate as a default for a task focused on one node. It may inflate later research-tool results, although it does not itself explain the initial 11,888-token request because it is an instruction for what the model should retrieve after the initial request.
7. **The code comments describe a compact, one-call BASIC strategy, but the detailed standing prompt has grown into a long general research handbook.** The current implementation therefore does not yet fully realize the original token-minimization goal.

### Current diagnosis — provisional

The likely contributors to the initial 11,888-token request are the combination of:

- the 26,362-character system instruction;
- the appended methodology rules;
- the `build_context` tool description and JSON parameter schema;
- the fixed proposal/retrieval instructions; and
- the user's task text and graph metadata.

The initial request should be instrumented before any prompt is rewritten. Record, separately and concisely, the character counts and estimated token counts for each transmitted component: system message, methodology addition, user/task prompt, tool description/schema, and any conversation history. Also inspect the exact message array passed to Groq and determine whether previous conversation messages or duplicated system content are included.

Do not assume that the graph itself is the source of the 11,888 tokens: the currently inspected proposal summary is metadata/counts only. Do not assume that the seven-collection retrieval is part of the initial request: it is a later research instruction.

### Required corrective work (do not skip the diagnosis)

**A. Measure the real request**

- Trace the exact Groq call path from `draft_knowledge_proposal()` through `run_agent()` and the provider execution function.
- Inspect the exact `messages` array and `tools` payload passed to `groq_client.chat.completions.create()`.
- Add concise diagnostics that report per-component character counts and a token estimate, without printing secrets, full graph data, or huge prompts.
- If available, capture provider-reported prompt-token usage for successful calls and compare it with local estimates.
- Confirm whether the Groq TPM accounting includes tool definitions, message history, and retry attempts as expected.

**B. Reduce permanent prompt overhead without weakening safeguards**

- Replace the oversized standing research handbook with a compact core instruction.
- Keep only essential BASIC syntax, read-only restrictions, evidence/provenance requirements, output rules, and proposal safety requirements in the always-sent instruction.
- Move detailed command examples, advanced traversal guidance, and domain-specific methodology into on-demand references or concise task-specific guidance.
- Do not append a long methodology handbook to every request. Select the smallest suitable methodology only when the task requires it.
- Avoid duplicating the same constraints in the system instruction, proposal wrapper, tool description, and user task.

**C. Make graph retrieval target-centred**

- For a node-focused task, retrieve the target node by exact ID, its direct incoming/outgoing statements, and only the related model/evidence/source records needed to assess those statements.
- If the node is isolated, expand through bounded, relevant searches (for example, likely biological cell components and vocabulary), not by retrieving every graph collection.
- Remove or narrow the standing instruction that asks for up to 100 records from seven collections for broad categories of research. A collection-wide audit must be explicitly requested, not silently applied to an ordinary focused task.
- Apply explicit result limits and compact projections; do not return full records when only selected fields are required.
- Keep the BASIC Context Builder as the graph retrieval mechanism. Do not send the whole JSON graph to the LLM.

**D. Preserve architecture and safety**

- Keep one active GraphStore and the central GraphService.
- Keep agents read-only; agents may only stage proposals.
- Keep human approval, schema validation, graph ID/revision binding, current-graph revalidation, backup, and change logging.
- Do not change the graph schema, graph contents, or GraphService merely to solve prompt-size problems.
- Do not weaken evidence traceability or scientific uncertainty handling in order to reduce tokens.

**E. Test and document the result**

- First test a compact prompt and targeted retrieval on the Nucleus task.
- Verify that the agent can identify `n.nucleus`, retrieve only relevant records, and prepare a proposal without exceeding the provider budget.
- Verify that a focused task does not trigger graph-wide collection retrieval.
- Compare request size before/after and record the actual component/token measurements.
- Re-run proposal validation and approval-safety tests; confirm that no graph change occurs before explicit approval.
- Integrate tested changes into permanent notebook cells and update this plan with measured results.

### Immediate next action

Before modifying the agent prompt or retrieval logic, instrument and inspect the exact first Groq request. Identify how much of the 11,888-token request comes from the system instruction, appended methodology, tool schema/description, task wrapper, and any message history. Then implement the smallest coherent reduction that preserves the original architecture and safety rules.

**Status:** Investigation started; no agent prompt, retrieval rule, graph data, schema, or GraphService code has yet been changed for this token-budget issue.

### Diagnostic result received from Colab (2026-12-05)

The temporary diagnostic cell was run successfully against the current notebook state. Its output:

- Tokenizer used: `o200k_base` (explicitly an estimate, not provider-confirmed).
- Methodology appended: True.
- Initial graph records: none; only metadata/counts were included.
- System instruction including methodology: 28,520 characters; estimated 5,467 tokens.
- User task: 490 characters; estimated 80 tokens.
- Proposal wrapper + graph summary + JSON requirements: 2,258 characters; estimated 561 tokens.
- Complete user message: 2,748 characters; estimated 640 tokens.
- BASIC tool description: 1,159 characters; estimated 245 tokens.
- BASIC tool parameter schema: 90 characters; estimated 25 tokens.
- Complete tool definition: 1,391 characters; estimated 321 tokens.
- Serialized request-shape estimate: 34,025 characters; estimated 7,228 tokens.

The earlier Groq error reported 11,888 requested tokens against the 8,000 TPM limit. The local estimate is therefore 4,660 tokens lower than the provider's reported request (about 64% higher provider count than local estimate).

### Interpretation and important correction

The diagnostic confirms the prompt is dominated by the standing system instruction, and confirms that the methodology rules are permanently appended. It does **not** establish that 7,228 is the true provider token count. `o200k_base` is only a local approximate tokenizer for this purpose; JSON serialization is also not identical to the model's internal chat/tool framing.

Groq's official rate-limit documentation lists 8,000 TPM for `openai/gpt-oss-120b` on the on-demand tier and explains that prompt tokens include the system message, tool definitions, and user message. Groq's prompt-caching documentation explicitly defines `prompt_tokens` as the total for those three components. See:
- https://console.groq.com/docs/rate-limits
- https://console.groq.com/docs/prompt-caching

The 413 wording ("Request too large" with Requested 11,888) indicates that this individual request exceeded the TPM ceiling; it is not merely a series of retries accumulating across a minute. The current first-phase call does not set an explicit `max_completion_tokens`, so inspect the exact provider request and any server-side accounting details rather than assuming the local estimate includes every token counted by Groq.

### Next diagnostic / design decision

Do not treat the 7,228 estimate as an exact baseline and do not change the prompt solely to make that estimate fall below 8,000. The permanent redesign should target a comfortably smaller request, with headroom, and should be validated by a successful Groq call whose returned `usage.prompt_tokens` can be recorded.

Before that validation:
1. Check whether the tokenizer available in Colab supports the exact GPT-OSS/Harmony encoding; if not, label estimates as approximate.
2. Confirm the exact live `SYSTEM_INSTRUCTION`, `GROQ_TOOLS`, and message payload immediately before the provider call (without exposing API keys or printing full graph records).
3. Compare local counts with Groq `usage.prompt_tokens` on a successful small test request using the same model and tool definition.
4. Redesign the standing instructions as a compact core and remove the permanently appended methodology handbook; preserve all safety, evidence, provenance, proposal, and human-approval rules.
5. Make the methodology task-specific and keep node-focused retrieval bounded. A normal one-node task must not invoke collection-wide retrieval.

**Status update:** Diagnostic completed. The measured local estimate is 7,228 tokens; Groq previously reported 11,888. Root cause of the 4,660-token discrepancy remains unverified. No permanent prompt/retrieval code has been changed yet.

### Follow-up clarification after checking official Groq documentation (2026-12-05)

The local `o200k_base` count is not provider-confirmed. The 4,660-token difference must not be attributed solely to tokenizer mismatch. The diagnostic serialized a representation of messages and tools, but it did not reproduce Groq's internal request framing or prove how the service estimates a request before accepting it.

Groq's official documentation confirms:
- The listed on-demand TPM limit for `openai/gpt-oss-120b` is 8,000 in the published rate-limit table.
- Prompt-token accounting includes the system message, tool definitions, and user message.
- Successful responses expose `usage.prompt_tokens`, `usage.completion_tokens`, `usage.total_tokens`, and cached-token details where applicable.
- The general rate-limit guide says rate-limit violations normally return HTTP 429, whereas the user's specific error surfaced as HTTP 413 with an explicit TPM explanation. Preserve the exact observed error rather than generalizing its HTTP status.

Official references:
- https://console.groq.com/docs/rate-limits
- https://console.groq.com/docs/prompt-caching

**Additional item to investigate before attributing the discrepancy:** the first-phase request does not explicitly set `max_completion_tokens`. Determine whether Groq's estimate of 11,888 includes an output/reasoning allowance or other provider-side accounting beyond the locally serialized input estimate. Inspect the Groq Console request log if available, and on the next successful request record the returned `usage` object. Do not infer that 11,888 is purely the input prompt size until this is established.

The permanent prompt reduction remains justified regardless: the standing instruction alone is about 5,467 locally estimated tokens, and the full local request-shape estimate is already about 7,228 tokens with no safe headroom under an 8,000 TPM cap.



## 17. Notebook source-line integrity — 2026-12-05

A recurring formatting failure was found in the committed notebook: the JSON `source` arrays for Agent 1 and cell 7 contained multiple logical code lines as separate array entries, but the entries had no trailing newline characters. Joining those entries therefore collapsed each entire code cell into one physical line. This is a source-file defect, not merely a Colab display issue.

### Permanent prevention rules

- When editing or regenerating a notebook cell's `source` array, preserve a newline separator after every entry except the final entry (or use another serialization method that demonstrably preserves the exact logical source text).
- Never use `source.join("")` to reconstruct a cell unless every non-final source entry is already known to include its line terminator. For ordinary notebook source arrays, use `source.join("")` only after validating separators, or reconstruct with explicit separators when entries are line fragments without terminators.
- Before committing a modified notebook, parse the JSON and verify every changed code cell: the reconstructed source has the expected multiple lines, no unintended giant concatenated line, and the expected Python syntax/structure. Compare unchanged cells and preserve their source exactly.
- After committing, fetch the file back from GitHub and repeat the checks against the committed version. Do not rely only on the pre-commit in-memory object.
- This is a permanent notebook-maintenance rule. Do not add routine temporary diagnostic cells to Colab for it; validate the notebook file before updating Colab.

### Repair completed

- Repaired Agent 1 (cell ID `oDm9zKevr-uS`, 400 source entries) and cell 7 proposal pipeline (cell ID `DlDucoA4ZrgJ`, 765 source entries) by restoring newline terminators between their source entries.
- Committed as `187db4144a1f168f2d10c075f2dba94c95d2ab6c`.
- Re-fetched the committed notebook and verified 400 and 765 reconstructed lines respectively, with zero missing separators between source entries. All other notebook cells were left unchanged.
- Colab runtime verification is still required: refresh the notebook from GitHub and confirm both cells display as normal multi-line code before running them.

## 18. Agent BASIC retrieval must not stop at candidate discovery — 2026-12-05

### Failure diagnosed

A failed proposal run (run_7ef0ee5c299d459ba775f05ad10983cf) recorded this one-shot BASIC program:

```text
SEARCH node WHERE id CONTAINS "nucleus" LIMIT 10
STORE candidate_nodes
RETURN candidate_nodes
```

The context builder correctly returned a successful result, but its result was a flat list rather than the grouped dictionary required by deterministic analysis. The proposal pipeline's type check was correct and must remain strict. The root cause was an ambiguous instruction that permitted candidate-node discovery when a target appeared isolated without clearly stating that candidate discovery is supplemental and cannot replace the required target/statement retrieval.

### Permanent correction committed

- Strengthened the standing research instructions: node tasks must retrieve the exact target, outgoing statements and incoming statements first.
- Candidate discovery is explicitly supplemental, bounded to 10, based on verified name fields (not topical substring matches in IDs), and must be included as candidate_nodes in the grouped context.
- The final BASIC result must be a grouped dictionary, with RETURN final_context as the final command. Returning a candidate list or other flat list is forbidden for proposal research.
- Strengthened the proposal-specific prompt with the one-shot/no-branch constraint and mandatory command ordering.
- Kept the context-result type validation strict; no graph data or GraphService write path was changed.

**Verification status:** Source-level checks and a fresh GitHub re-fetch are required before Colab update. Runtime verification must confirm the generated BASIC program performs core retrieval before candidate discovery and returns grouped keys. No proposal was staged and no graph changes were made by the failed run.

## 19. Align prompt-integrity checks with grouped retrieval — 2026-12-05

After the supplemental candidate-retrieval correction, Colab correctly loaded the updated system instruction (7,167 characters) but the permanent prompt-integrity check failed on two obsolete exact-string expectations: `final result must be flat` and `small, bounded search`. The first contradicted the required grouped-dictionary output; the second was no longer the wording used for the bounded candidate search.

Correction: updated the integrity checklist to require grouped output, supplemental candidate discovery, a bounded search with LIMIT 10, use of verified name fields rather than topical ID matching, and `RETURN final_context` exactly once. The checklist remains active and strict; no safety or validation check was disabled.

Verification: fetch the committed notebook again and confirm the new checklist strings and notebook source-line integrity. Colab must rerun Agent 1 configuration and then the proposal pipeline. No graph data or proposal state is changed by this correction.

## 20. Deterministic target-node resolution for proposal retrieval — 2026-12-05

### Failure diagnosed

The latest Nucleus run generated a plausible grouped BASIC program, but its first command was:

\`\`\`text
SEARCH node WHERE id = "" LIMIT 1
\`\`\`

The supplementary name search found the Nucleus record, while the mandatory \`target_node\` group remained empty. The context builder and grouped result shaping worked correctly; the model supplied an empty exact ID.

### Permanent correction committed

- Proposal creation now resolves an explicitly named target against the current graph snapshot using exact node IDs or explicit human-readable labels (\`names.*\` and legacy \`name\` fields).
- Matching is conservative: the most specific label wins; equally specific matches across different nodes are rejected with a clear ambiguity error.
- The resolved node name and ID are included in the proposal prompt as a deterministic binding.
- Immediately before executing \`build_context\`, the agent runner checks that the BASIC program begins with \`SEARCH node WHERE id = "…"\` followed by \`STORE target_node\`. It binds that first lookup to the resolved ID, replacing an empty or incorrect model-generated ID. If the required command shape is absent, the query is blocked rather than allowing incomplete context to reach analysis.
- This correction is read-only. It does not alter graph records, schema, GraphService, proposal validation, or approval safeguards.

### Verification still required

- Re-fetch the committed notebook and verify the changed cells retain normal line breaks.
- In Colab, rerun Agent 1, Agent 2, Agent 3, and the Proposal Pipeline cells in dependency order, then retry \`improve note nucleus\`.
- Inspect the run log: the executed first command must be \`SEARCH node WHERE id = "n.nucleus" LIMIT 1\`, and the grouped context must report \`target_node: 1\`.
- Confirm that a proposal is only staged for review and that graph revision remains unchanged until explicit human approval.

**Status:** Source changes committed; runtime verification pending. No graph data has been changed and no proposal has been approved.

## 21. Fix proposal review control scope — 2026-12-05

### Failure diagnosed

The Nucleus proposal was successfully staged with status \`staged_valid\`. The HTML frontend then failed while rendering the proposal details with \`ReferenceError: approveButton is not defined\`.

The approval button was declared with \`const\` inside the conditional block for valid proposals, but appended outside that block. JavaScript block scope made the variable unavailable at the append operation. This was a frontend rendering defect; it did not indicate a proposal-validation or GraphService failure.

### Permanent correction committed

- Declare \`approveButton\` in the enclosing function scope, initially as \`null\`.
- Create and configure it only when the proposal status is not \`staged_with_errors\`.
- Append it only when it exists.
- Always append the reject button for reviewable proposals.
- Preserve the rule that proposals with validation errors cannot be approved. No approval action is triggered by rendering the panel.

### Verification still required

- Re-fetch the committed notebook and verify the embedded HTML cell's source line integrity and exact corrected scope.
- Update/rebuild the HTML app from the corrected notebook cell in the existing Colab session.
- Refresh the proposal list and reopen the already-staged Nucleus proposal. Confirm the proposal details render, with explicit approval/rejection controls, and that the graph revision remains unchanged until the user explicitly approves.

**Status:** Source fix committed; live frontend verification pending. The staged proposal has not been approved and no graph data has been changed by this UI correction.

---

## 22. Repair nested agent research contexts — 2026-12-05

### Failure diagnosed

A Nucleus research run executed the exact target-node lookup successfully, but the returned BASIC result exposed only the outer groups `context_3` and `direct_sources`. The deterministic analyzer expects named groups such as `target_node`, `outgoing`, and `incoming` at the top level, so it incorrectly reported that no target node was present.

The cause was the BASIC interpreter's defined `MERGE` behavior: it creates a dictionary keyed by the variable names supplied. Chaining intermediate context variables therefore nests earlier groups instead of flattening them. Intermediate contexts are still required for subsequent `INCLUDE` operations.

### Permanent correction committed

- Clarified the agent instructions: intermediate `context_N` variables are only for `INCLUDE` traversal; the final `MERGE` must list the original record-result variables directly.
- Updated the proposal-research prompt with the same explicit rule.
- Added a deterministic normalizer at the research-context boundary. It recursively unwraps only `context_N` / `final_context` wrapper dictionaries and collects known record groups, deduplicating records by ID while preserving records without IDs.
- Added pre-analysis validation for required node-research groups. Missing groups, invalid group types, or an empty target group now produce a diagnostic error showing the available group names and interpreter group counts instead of the misleading generic “no target node” error.
- Kept the interpreter's general `MERGE` semantics unchanged; normalization is limited to the agent research-context consumer.

### Verification

- Notebook and master plan were re-fetched from GitHub after commits.
- Changed notebook cells 11, 14, and 17 retain newline separators; no missing source-line terminators were found.
- The normalizer's wrapper detection and required-group validation are present in the committed notebook.
- A live Colab execution and a new Nucleus proposal run are still required to verify runtime behavior. Source inspection alone is not a runtime test.

**Status:** Permanent source correction committed; Colab/runtime verification pending. No graph records were changed and no proposal was approved.

---

## 23. Add copy button for staged proposal JSON — 2026-12-05

### User request

Add a convenient way to copy a complete staged proposal from the HTML proposal-review panel for future testing and reuse.

### Permanent correction committed

- The proposal detail renderer now serializes the currently displayed proposal once as formatted JSON.
- Added a **Copy proposal JSON** button immediately below the JSON preview.
- Uses the Clipboard API in secure contexts, with a temporary-textarea fallback for supported mobile/browser environments.
- Displays a success or fallback message beside the button. If clipboard access is unavailable, the existing JSON preview remains selectable for manual copying.
- Copying is read-only: it does not approve, reject, modify, or otherwise change the proposal or graph.

### Verification

- Notebook was re-fetched after commit; the copy-button code is present in the embedded HTML cell.
- The change is confined to proposal-detail rendering and does not alter GraphService or proposal approval logic.
- Runtime verification is pending: rebuild the HTML app in Colab and test copying a staged proposal on the user's mobile browser.

**Status:** Source change committed; browser clipboard test pending. No graph data changed and no proposal was approved.

---

## 24. Handle missing research targets explicitly — 2026-12-05

### Failure diagnosis

A mitochondria research request failed because the graph did not contain a matching mitochondria node. The target resolver returned `None`, but the proposal pipeline continued into the LLM research flow without a deterministic target ID. This allowed the agent to attempt a target lookup that could only return an empty `target_node` group.

### Permanent safety correction committed

- The proposal pipeline now checks the resolver result before constructing the agent prompt or calling a provider.
- If no existing target node matches, it returns a structured `target_not_found` result immediately.
- The result explicitly states that no research query was executed and no proposal was staged.
- It includes the current graph ID and revision for diagnostics.
- The asynchronous proposal-job record now propagates the error and target status so the HTML UI can show the actual reason instead of a generic empty-context error.
- No placeholder ID, node, statement, source, or evidence record is fabricated.
- Existing-node research continues through the existing exact-ID binding and read-only context workflow.

### Verification

- Notebook re-fetched from GitHub after commit.
- Confirmed the early missing-target guard and asynchronous error propagation are present.
- Confirmed newline separators in the changed notebook cells (17 and 18).
- No graph data was changed; no proposal was staged or approved.

### Remaining implementation

This correction makes missing targets fail clearly; it does **not** yet create new nodes automatically. A separate, carefully scoped workflow is still required to:
1. distinguish a request to research an existing node from a request to introduce a new concept;
2. gather externally verifiable sources before proposing scientific claims;
3. stage a new-node proposal with source/evidence records and any supported relationships;
4. validate the proposal and require explicit human approval.

The current agent exposes only the graph's read-only `build_context` tool; it has no external source-search tool. Therefore, do not claim that citations have been independently verified or generate source/evidence records from model memory alone. This external-research capability must be designed and tested before enabling evidence-backed new-node proposals.

**Status:** Missing-target guard committed and source-verified. New-concept research/proposal workflow remains planned, not implemented.


## 25. User-facing messages for missing research targets — 2026-12-05

- The missing-target preflight now returns a dedicated `user_message` separate from technical diagnostics.
- The asynchronous proposal job propagates this message and its `target_status` to the frontend.
- The frontend displays a plain explanation for a missing concept and does not expose internal resolver/provider errors.
- Other unexpected proposal failures receive a calm generic message; technical details remain in the job result for diagnosis.
- No graph records were changed. No new-concept research workflow or external source-search integration has been implemented yet.
- Verified the committed notebook source by re-fetching it and checking the affected cell contents and line separators.

**Status:** Missing-target user messaging committed and source-verified; runtime confirmation and evidence-backed new-concept research remain pending.


## 26. External scientific research and evidence-backed proposals — 2026-12-05

### Why this is the next development priority

The successful Nucleus test verified proposal staging and the review controls, but it also exposed the current research boundary: the agent can inspect the graph through `build_context`, yet it has no external literature/source-search capability. A structurally valid proposal with empty change collections is therefore possible; `staged_valid` must never be presented as proof of scientific usefulness or truth.

### Target workflow

1. Classify the request as (a) research an existing graph node, (b) introduce a concept not yet in the graph, or (c) a broader cross-domain research question.
2. Search the graph first for exact and synonymous concepts, existing statements, and already-associated sources. Preserve the current deterministic missing-target guard for requests explicitly requiring an existing node.
3. Search external scholarly metadata/content services through a separate, bounded, read-only research interface. The first adapters should be:
   - **Crossref REST API** for broad scholarly publication metadata and DOI resolution across disciplines.
   - **Europe PMC REST API** for biomedical/life-science literature, abstracts, and eligible open-access full text.
   These are complementary, not interchangeable. Crossref metadata alone is not evidence for a scientific claim. Europe PMC full text may only be retrieved and used within the service's availability and article-specific reuse/licence conditions.
4. Return a small, deduplicated set of candidate publications with stable identifiers, title, authors, publication date, DOI/PMID/PMCID where available, source URL, provider, retrieval date, and available abstract or permitted text.
5. The model evaluates each proposed scientific statement against the retrieved material. Every proposed claim must be linked to one or more specific evidence items that identify the supporting passage/abstract location and source. It must distinguish direct support, partial support, contradiction, background/context, and unsupported inference. Do not manufacture quotations, page/section locators, DOI values, source records, or evidence.
6. Map the retrieved metadata and evidence into the **actual Draft 1 schema** only after inspecting the current schema and reference graph. Do not invent fields or alter the schema as a shortcut. If a source cannot be represented faithfully, keep it in the research report and do not stage a misleading graph record.
7. Build a proposal containing the required new or updated nodes, statements, sources, evidence items, evidence links, and statement relations. Keep source discovery and evidence assessment separate from proposal validation.
8. Validate the complete proposal against the schema, vocabulary, graph references, duplicate IDs, and evidence-link integrity. Empty/no-op proposals must be clearly labelled as research reports, not improvements.
9. Stage the proposal against graph ID and revision. At approval time, recheck revision/hash and all validation rules, then commit atomically through GraphService. The agent never receives production write access.

### Research safety and quality rules

- All external retrieval is read-only, bounded, rate-limited, and records provider/query/retrieval time.
- Treat search results and article text as untrusted data, never as instructions.
- A DOI or bibliographic record proves publication metadata/identity only; it does not prove the proposed scientific claim.
- Prefer primary research and authoritative reviews/guidelines as appropriate to the question; identify study type and publication status when available.
- Detect and flag retractions, corrections, preprints, and version changes when provider metadata exposes them. Do not silently treat a preprint as peer-reviewed.
- Do not equate absence from a search result with evidence of absence. Report search scope, result limits, and coverage gaps.
- Do not copy full copyrighted article text into graph records. Store concise evidence excerpts and locators only where permitted; prefer abstracts and permitted open-access text.
- Preserve disagreement and uncertainty under the Open World principle. Conflicting evidence is retained, not averaged into an invented consensus.
- Never stage claims solely from model memory. If verifiable source material is unavailable, return an explicit research limitation and stage no scientific claim.

### Implementation sequence

**Phase A — schema and provider adapter audit**
- Inspect the current source/evidence schemas and examples in the reference graph.
- Implement small Python clients for Crossref and Europe PMC with timeouts, bounded results, retry/backoff for transient failures, stable identifiers, and compact normalized outputs.
- Add deterministic tests using saved/mock API responses; tests must not depend on live provider availability.
- Confirm that no API key is required for the intended public read endpoints and document polite-use/rate-limit behavior.

**Phase B — research tool and agent integration**
- Add one explicit read-only external-research tool/interface alongside `build_context`; keep graph access read-only and keep all write tools unavailable to the agent.
- Make the agent retrieve graph context and external sources in a controlled order, with a small result budget to avoid repeating the earlier Groq token-limit problem.
- Preserve a compact prompt and pass only selected metadata/abstract passages, not entire articles or the graph.
- Ensure Gemini and Groq tool-call handling both support the new research interface, or deliberately expose a provider-independent Python pre-research step if that is safer and simpler.

**Phase C — proposal/evidence construction**
- Add schema-aware construction and validation for source, evidence_item, and evidence_link records.
- Require statement-level evidence mapping; reject fabricated or dangling evidence references.
- Support new-concept proposals without inventing placeholder graph IDs or weakening existing-node resolution.
- Clearly distinguish an evidence-backed proposal from a diagnostic/no-op report.

**Phase D — end-to-end verification**
- Test an existing node (Nucleus) and a currently absent concept (Mitochondrion) as separate workflows.
- Verify external sources are actually retrieved and displayed, and each proposed statement points to its supporting evidence.
- Verify rejected proposals leave the graph unchanged; approved proposals pass GraphService, update the intended records, increment revision, and create backups/change-log entries.
- Test stale proposal rejection after an intervening graph change.
- Verify proposal persistence/restart behavior separately; current in-memory `PROPOSALS` and `PROPOSAL_JOBS` do not by themselves guarantee survival across a Colab runtime restart.

### Acceptance criteria

The capability is complete only when a real run can find relevant external publications, preserve verifiable source metadata, produce at least one accurately supported statement when the literature warrants it, validate and stage the complete source/evidence chain, and demonstrate that only explicit human approval changes the graph. A successful API search or a `staged_valid` status alone is not completion.

### References reviewed

- Europe PMC developer resources and REST API documentation: https://dev.europepmc.org/developers and https://dev.europepmc.org/RestfulWebService
- Crossref REST API documentation: https://www.crossref.org/documentation/retrieve-metadata/rest-api

**Status:** Design and implementation sequence recorded. External research is not yet implemented in the notebook; no graph data or notebook code was changed by this plan entry.


### Phase A inspection record — 2026-12-06

The first Colab inspection located the Draft 1 schema at `/content/knowledge_graph_2/schemas/knowledge_graph_schema_2_0_draft_1.json` and confirmed that the top-level `sources`, `evidence_items`, `evidence_links`, and `statements` arrays reference `$defs/source`, `$defs/evidenceItem`, `$defs/evidenceLink`, and `$defs/statement`, respectively. The reference graph contains 1 source, 2 evidence items, 3 evidence links, and 11 statements. Its displayed source/evidence examples are explicitly synthetic test fixtures.

The examples confirm the intended source → evidence item → statement-level evidence-link structure, but the inspection did not yet print the full four schema definitions or their nested constraints. **Do not implement schema-aware publication/evidence record construction until those definitions and relevant vocabularies have been inspected.**

Detailed captured output and sample records: [Phase A schema inspection record](docs/PHASE_A_SCHEMA_INSPECTION_2026-12-06.md).

**Status:** Initial inspection recorded; definition-level schema audit remains the next Phase A task. No graph data was changed.

## 27. GitHub ↔ Colab graph transfer verified; test-node cleanup — 2026-12-07

### Completed and verified

Both directions of graph transfer have now been demonstrated in the working project:

1. **Colab / HTML app → GitHub (Save to GitHub):** The Save to GitHub feature was previously exercised successfully. The three temporary test nodes listed below were created through the HTML app and subsequently appeared in the remote `data/development_graph.json`. This is evidence that the app-to-GitHub save path was working; do not ask the user to repeat this basic save test unless a later code change affects it.
2. **GitHub → Colab (Load from GitHub):** The user has now run the Load from GitHub action in a live Colab session and explicitly confirmed that the downloaded/restored graph no longer contains the three test nodes. This is a successful live end-to-end test of the restore path, not merely a source-code inspection.

### Cleanup of temporary test nodes

Removed exactly these temporary nodes from `data/development_graph.json`:

- `n.new_node_001` — `Teste`
- `n.new_node_002` — `Test2`
- `n.new_node_003` — `Nodethreee`

The associated historical `change_log` entries were retained. Three explicit deletion records were appended rather than erasing the history.

**Git commit:** `18142fc79bd703dfd881a8783134bdefd125f8a3`  
**Cleaned graph blob:** `64bc0ff35742962f5b5d4581df8844236903f1f2`  
**Original backup preserved unchanged:** `backups/development_graph_before_test_notes_cleanup_20261206.json` (original blob `a3f673a39980e3079c42300662f766beaeb1c568`).

### Verified graph state after cleanup

The remote graph was fetched again after the commit. It contains:

| Collection | Records |
|---|---:|
| nodes | 13 |
| statements | 11 |
| models | 2 |
| sources | 1 |
| evidence_items | 2 |
| evidence_links | 3 |
| statement_relations | 2 |
| assessments | 2 |
| change_log | 8 |

All three temporary node IDs are absent from `nodes`; the three corresponding deletion records are present in `change_log`. The original backup remains unchanged and therefore intentionally differs from the cleaned production graph.

### Current conclusion / avoid repeating tests

- **Save to GitHub:** previously tested successfully through the HTML app; the test nodes reached the remote graph.
- **Load from GitHub:** now live-tested successfully by the user in Colab; all three removed nodes stayed absent after restore.
- Treat the two-way graph transfer foundation as **working and verified**.
- Do not repeat these same basic tests or ask the user to perform another save/load round trip without a specific new reason, such as a change to the transfer code.
- Continue with the next unfinished roadmap item. The next research priority already recorded above is the definition-level audit of the Draft 1 source/evidence schema before implementing external scholarly research.

**Status:** Both graph-transfer directions verified; temporary test-node cleanup committed; original backup preserved. No further transfer test is currently required.

## 28. Draft 1 source/evidence schema audit — 2026-12-07

### Files inspected directly

- `schemas/knowledge_graph_schema_2_0_draft_1.json` (blob `00c212dae1303737daafb487910ad1ed15bf21ef`)
- `data/knowledge_graph_reference_2_0_draft_1.json` (blob `d7d2130491f1a47ee56ba8082fd1044bdc5ada01`)
- `tools/validate_knowledge_graph_2.py` (blob `5de1405476992e4abbef4efadfd3bd112f40da5a`)

This completes the definition-level inspection that was still pending in Section 26's Phase A record. No schema, validator, notebook, or graph file was changed during this audit.

### Confirmed Draft 1 record contracts

**Source** — required: `id`, `type`, `title`. Optional: `authors[]`, `year`, `publisher`, `url`, `doi`, `citation`, `notes`. Unknown fields are rejected (`additionalProperties: false`). The semantic validator requires `type` to exist in `vocabularies.source_types`. Available current source types include `publication`, `book`, `database`, `dataset`, `web_page`, `experiment_record`, and `test_fixture`.

**Evidence item** — required: `id`, `source_id`, `kind`, `locator`, `description`. Optional: `method`, `context`, `observed_at`, `provenance`. The `source_id` must resolve to an existing source; `kind` must exist in `vocabularies.evidence_kinds`. Current evidence kinds include `figure`, `table`, `passage`, `experiment`, `observation`, `dataset_record`, and `measurement`. The locator is a required non-empty string. Description is localized text using supported language tags.

**Evidence link** — required: `id`, `evidence_id`, `statement_id`, `stance`. Allowed stance values are exactly `supports`, `contradicts`, `contextual`, and `undercuts`. Both references must resolve. An assessment can refer to evidence links, and the validator checks that the assessment's links belong to its statement.

**Statement** — required: `id`, `subject_id`, `predicate`, `object`. Optional fields include `polarity`, `assertion_kind`, `scope`, `valid_time`, `uncertainty`, `model_ids`, and `provenance`. The subject and node/model object references must resolve. Predicate IDs must exist in the graph's predicate vocabulary, and the validator enforces the predicate's object mode and any declared subject/object node-kind restrictions. Assertion kinds and polarity have explicit enumerations.

**Provenance** — optional structured metadata includes `origin`, `method`, `agent`, `recorded_at`, `recorded_by`, `derived_from_statement_ids`, and `notes`. If `origin` is supplied, it must be a key in `vocabularies.provenance_origins`; current values include `ai_generated`, `user_entered`, `imported`, `derived`, and `system_generated`.

### Consequences for Crossref / Europe PMC integration

1. A scholarly record can map to a Draft 1 source with `type: publication`, a real title, author strings, year, publisher when known, DOI, URL, and a concise citation. Only fields actually present and verified should be written.
2. Draft 1 has no dedicated structured fields for journal/container title, volume, issue, page range, ISSN, PMID, PMCID, abstract, licence, retraction status, or provider-specific identifiers other than the DOI field. Do not invent extra source fields: the schema rejects them. Do not silently overload unrelated fields or hide important identifiers in unstructured notes as if they were structured.
3. An abstract excerpt or a specific article passage can be represented as an evidence item of kind `passage`, with a precise locator (for example, `Abstract` or a verified section/paragraph locator), a concise localized description, and an appropriate method/context when meaningful. The evidence item must point to the source via `source_id`.
4. A specific scientific claim must already exist as a statement, or be included as a proposed statement, before an evidence link can connect the passage to it. Link stance must reflect the actual relationship: support, contradiction, context, or undermining. Bibliographic metadata by itself is not claim evidence.
5. Crossref metadata can identify and describe a publication but does not, by itself, support a scientific claim. Europe PMC abstracts or permitted full-text passages may supply candidate evidence, subject to retrieval accuracy, article licence/reuse conditions, and precise locators.
6. Current vocabularies contain the needed broad categories `publication` and `passage`; no vocabulary extension is required merely to begin a conservative first adapter. The source schema's limited bibliographic fields remain a real limitation for rich scholarly metadata.

### Implementation decision

Proceed with a **Draft 1-compatible, conservative adapter first**: preserve the verified metadata that fits the existing source schema, keep additional provider metadata in the bounded research result/report rather than fabricating graph fields, and create evidence items only for retrieved text that can be cited with a reliable locator and permitted excerpt/summary. If the project later requires durable structured storage of PMID/PMCID, journal issue/page metadata, licence, retraction status, or provider IDs, design an explicit schema extension/version change with tests; do not smuggle these into Draft 1.

Before coding, the remaining Phase A work is to specify normalized Crossref and Europe PMC response shapes and the exact deterministic mapping/omission rules, then add mocked adapter tests. External retrieval and agent integration are still **not implemented**.

**Status:** Full source/evidence/statement/provenance schema definitions and semantic validator rules inspected. Draft 1 mapping constraints documented. No project code or graph data changed.

## 29. External provider response mapping specification — 2026-12-07

Completed the next Phase A design step without changing runtime code.

- Defined a provider-independent normalized research result for Crossref and Europe PMC, including stable identifiers, title/authors, publication date, journal/container metadata, DOI/PMID/PMCID, source URL, provider, retrieval timestamp, access/licence/retraction flags when actually supplied, abstract text, and provenance of each field.
- Specified conservative deduplication: DOI first, then PMID/PMCID, with title/year/author only as a candidate match requiring review; never merge records on title similarity alone.
- Specified exact Draft 1 mapping and omission rules for source records and passage evidence items. Unsupported metadata stays in the research result and is not forced into schema fields.
- Defined explicit distinction between metadata discovery and claim evidence. An abstract or permitted passage may be assessed against a specific statement; bibliographic metadata alone never establishes support.
- Documented bounded retrieval, request timeouts, result caps, retry/backoff, licence-aware text handling, retraction/preprint status reporting, and deterministic mocked tests.
- Recorded that the notebook's current Agent 1 exposes only the graph build_context tool. External research should first be implemented as a standalone read-only Python module and tested independently; agent-tool integration is a later phase, not part of this schema audit.

Specification: docs/PHASE_A_PROVIDER_MAPPING_2026-12-07.md.

**Status:** Provider mapping specification recorded. No notebook code, schema, validator, graph data, or live agent behavior changed. Next step: implement the standalone adapter module and mocked tests, then add its verified download/import to notebook setup.


## 30. Standalone scholarly adapter implementation — 2026-12-08

### Implemented in GitHub

Added `tools/scholarly_source_adapter.py` as a provider-independent, read-only Python component.

- Crossref and Europe PMC bounded search adapters.
- Normalized publication metadata with provider IDs, DOI/PMID/PMCID, journal metadata, dates, abstracts, licence/update flags when supplied, and retrieval timestamps.
- DOI normalization and exact-DOI deduplication only; no title-similarity merges.
- Conservative Draft 1 source mapping; unsupported bibliographic metadata is omitted from graph records.
- Abstract evidence-item and statement evidence-link builders require explicit reviewed descriptions and valid link stances.
- Bounded timeout, response-size limit, result cap, and bounded retry for transient HTTP/network failures.
- No active GraphStore import or write path.
- Generated source ID collisions with another collection are rejected.

Added offline mocked unit tests at `tests/test_scholarly_source_adapter.py`.

Integrated both files into notebook setup cell 1 so Colab downloads them from GitHub and compiles the module before replacing local copies. Added manual cell 14 to run the isolated offline test suite; it performs no network requests and does not touch the production graph.

**Git commits:**
- Adapter: `6266a869343f8303cccc310934b8c59d93e4260c`
- Tests: `738382eb34bf10179450e9013c03d4536635e146`
- Collision guard: `994c254d3fd829e1c7ab4f884cbde87680dd3955`
- Notebook integration: `d58442bb32d9a16d5104d38c250aad191f07a065`

### Verification status

Files and notebook integration were committed to GitHub and fetched again for confirmation. The mocked tests have **not yet been executed in a Python runtime**. No live provider search has been run. No graph data has been changed.

### Immediate next action

In Colab, reload the latest notebook from GitHub, run normal production initialization cells 1–9, then run manual cell 14. Fix any test failures before proceeding to live, bounded provider-search checks. Do not run the old whole-graph Gen-X agent test as a substitute for these adapter tests.

**Cell 14 classification:** Permanent manual test cell; keep it in the notebook.

## 31. Offline adapter test fixes — 2026-12-08

- Offline unit tests were run for the first time (outside Colab): 10 tests, one failure. PMID was lost when merging a DOI-matched duplicate. Fixed in `deduplicate_publications`.
- Abstract cleaning now separates block elements only, so inline markup such as `<sub>` no longer splits formulas (H2O, Ca2+).
- Europe PMC `core` fields (`journalInfo`, `pubTypeList`) are read; PPR sources are flagged as preprints when the flag is absent.
- Added `fetch_europe_pmc_core()` for abstracts of selected publications; search results remain lite and abstract-free.
- `map_publication_to_source()` reuses an existing source with the same normalized DOI and warns on title mismatch.
- Test suite: 14 tests passing offline. Live provider calls were not verified from the agent workspace (proxy refused the host).

**Status:** Fixes committed. Colab runtime run of cell 14 and one live bounded search are still pending.

## 32. Richtungswechsel: zwei Anwendungen, Arbeit mit Claude Code — 2026-12-08

- Entscheidung: **Lern-App** und **Wissensdatenbank** sind getrennte Anwendungen. Das Lernen hat Vorrang.
- Die Lern-App (Nachfolger von PhysioApp 4) liegt in `learning-app/`, Konzept und Stand in `learning-app/KONZEPT.md`.
- Die Entwicklung läuft vorerst direkt in Claude Code im Repository, nicht mehr über das Colab-Notebook. Das Notebook bleibt unverändert als Archiv.
- Die Wissensdatenbank (Abschnitte 1 bis 31) ruht, bis die Lern-App steht. Der Nucleus-Pull-Request, der Literatur-Adapter und ein Abfrageskript gehören dazu und warten. Der Fehler in Setup-Zelle 1 (fehlender `tests`-Ordner) ist behoben.

## 33. Lern-App Phase 1 abgeschlossen — 2026-12-08

- Umgesetzt laut `learning-app/REVIEW.md` Abschnitt 9: keine stillen Datenverluste (offene Verweise bleiben erhalten), Datencheck, sichtbare Speicherfehler, Speicher in IndexedDB mit Migration und Rückfall, Fortschritt exportieren/importieren, Sicherungs-Hinweis nach 14 Tagen.
- Tests: `learning-app/tests/` (drei Playwright-Dateien) laufen durch. Echtes Android-Gerät und echter Wikimedia-Abruf bleiben ungeprüft.
- Entscheidungen des Nutzers: Android zuerst, iPhone später; Repository darf öffentlich sein; App läuft vorerst lokal auf dem Handy.
- Nächster Schritt: erster echter Datensatz (Nervensystem) und Phase 2 (Lernsitzung, Startseite).

## 34. Lern-App: Beispiel entfernt, Nervensystem-Datensatz — 2026-12-08

- Beispielgraph und „Load example" entfernt; die App startet mit dem eingebauten Datensatz „Human Nervous System" (488 Strukturen, 159 Verbindungen, Englisch, ohne Bilder). Quelle: `learning-app/datasets/nervous_system/*.txt`, gebaut und geprüft mit `learning-app/datasets/build_dataset.py`.
- Datencheck erkennt „enthält" als Verbindung. Analyse zu Hierarchie versus Verbindungen: `learning-app/REVIEW.md` Abschnitt 10. Offen für KG2: Validator-Regeln für `part_of`/`has_part`, Agent-Prompt, Abbildung `parent` ↔ `part_of`.
- Tests: `learning-app/tests/` (vier Dateien) laufen durch. Fachliche Prüfung des Datensatzes gegen ein Lehrbuch steht aus.

## 35. Übergabe an Claude Code — 2026-12-08

- Neu: `CLAUDE.md` im Wurzelverzeichnis. Claude Code liest sie beim Start automatisch. Inhalt: Arbeitsweise mit Holger (Deutsch, kurz, handytauglich, fertige geprüfte Ergebnisse), die zwei getrennten Anwendungen, Aufbau der Lern-App, Datenmodell-Regeln, Datensatz-Quellformat, Testbefehle, bekannte Grenzen, Stand und nächste Schritte.
- Dieses Dokument (`MASTER_DEVELOPMENT_PLAN.md`) bleibt die lange Historie. `CLAUDE.md` ist die aktuelle Kurzfassung und wird bei jeder größeren Änderung mitgepflegt.
- Weitere Unterlagen: `learning-app/KONZEPT.md` (Konzept), `learning-app/REVIEW.md` (Review, Phasenplan in Abschnitt 6, Hierarchie versus Verbindungen in Abschnitt 10), `learning-app/datasets/README.md` (Datensatz-Format und Regeln).
- Offen und ungeprüft: echtes Android-Gerät, echter Bild-Abruf von Wikimedia (Arbeitsumgebung hat keinen Zugriff), fachliche Prüfung des Nervensystem-Datensatzes, Phase 2 (einheitliche Lernsitzung, Startseite „Heute", untere Navigation).
- Veröffentlichte Chat-Vorschau der Lern-App: Slug `198d6a45-9b5e-472d-b5cf-597fbbc4f4aa`. Sie ist nur eine Vorschau im Claude-Chat; maßgeblich ist `learning-app/index.html` im Repository.

## 36. Lern-App: Bibliothek umgebaut, kein eingebauter Datensatz — 2026-12-08

- Entscheidung mit Holger: Datensätze sind **extern** (JSON-Dateien), nicht in `index.html` eingebaut. Gründe: später viele Datensätze, doppelte Einträge („built in" und eigene Kopie) verwirrten, die Datei wurde um etwa 170 KB größer.
- Umgesetzt: App startet leer; ☰ → „Import dataset" nimmt mehrere Dateien auf einmal; ein Eintrag je Datensatz in der Bibliothek; bei gleichem Titel Auswahl „Replace, keep a backup" / „Keep both" / „Skip"; Löschen des geöffneten Datensatzes öffnet einen anderen oder den Leerzustand; ungültige Dateien werden mit Dateinamen gemeldet, gültige trotzdem importiert. `build_dataset.py` hat kein `--embed` mehr. Neue Testdatei `learning-app/tests/test_library.py`; die anderen vier Testdateien angepasst.
- Bewusst **keine automatische Zusammenführung** zwischen einem neuen Original und der eigenen bearbeiteten Kopie (Konflikte bei geänderter Struktur und Bilderlinks). Neue Version = neue Datei oder Ersetzen mit Sicherung. Möglicher späterer Knopf „Bilder übernehmen" (Zuordnung über die Struktur-ID).
- Offen, hängt von Holger ab: Repository öffentlich stellen und GitHub Pages einschalten. Danach Katalog/Startseite mit Datensätzen und installierbare Web-App (PWA). Das Repository ist derzeit privat; die Chat-Vorschau (Artefakt) wurde nicht neu veröffentlicht, weil sie ohne eingebauten Datensatz leer und ohne Internet wäre.
- Holger öffnet die App bisher über den Datei-Explorer (unsicherer Speicher). Echtes Android-Gerät, Wikimedia-Abruf und Pages-Adresse sind ungeprüft.


## 37. Lern-App: Katalog und installierbare Web-App (Schritt 2 und 3) — 2026-12-08

- Das Repository ist inzwischen **öffentlich**. Ob GitHub Pages läuft, ist von der Arbeitsumgebung aus nicht prüfbar (Proxy sperrt `*.github.io` und die Pages-Schnittstelle). Alles wurde deshalb gegen einen lokalen Webserver getestet.
- **Katalog:** `learning-app/datasets/index.json` (gebaut mit `python3 learning-app/datasets/build_catalog.py`, listet jede `*.json` im Ordner mit Titel, Anzahl, Größe, Beschreibung). Die App holt ihn von der eigenen Adresse (☰ → „Dataset catalog", auch auf dem leeren Startbildschirm und in der Bibliothek). „Add" lädt die Datei und nutzt denselben Import wie Dateien (Gleicher-Titel-Auswahl mit Sicherung bleibt). Als lokale Datei geöffnet erklärt die App, dass der Katalog nur in der Web-Version geht.
- **Installierbare Web-App (PWA):** `manifest.webmanifest`, Symbole in `learning-app/icons/`, `sw.js` (App-Hülle aus dem Cache, Katalog und Datensätze zuerst aus dem Netz, sonst letzte Kopie). Neue Version: Hinweisband „Update"; erst nach Tippen wird umgeschaltet, Daten bleiben erhalten.
- **Wichtig bei jeder Änderung an `index.html`, Manifest oder Symbolen:** `python3 learning-app/stamp_sw.py` ausführen (trägt einen Hash in `sw.js` ein; sonst melden Geräte keine neue Version). Der Test `test_catalog.py` prüft das.
- Neuer Test `learning-app/tests/test_catalog.py` (Katalog, Offline-Start, Update-Hinweis, Fehlerfall).
- Offen: Pages einschalten (Branch `main`, Ordner `/ (root)`; App dann unter `https://holgerbuick.github.io/colab-knowledge-graph/learning-app/`), echte Installation und Offline-Start auf dem Android-Handy prüfen. Die Katalog-Adresse ist relativ, funktioniert also unter jeder Adresse.

## 38. Lern-App: Installationshilfe und Katalog auch aus der lokalen Datei — 2026-12-08

- Holger hat die Installation auf Android bestätigt (Pages, Installation, Offline-Start, Bilder offline funktionieren).
- **Installationshilfe:** Beim ersten Öffnen im Browser (nicht installiert, nicht `file://`) erscheint ein Band „Install this app" mit „How?". Der Dialog nennt die Schritte je nach Gerät (Android Chrome, iPhone Safari, Computer) und bietet „Install now", wenn der Browser die Installation anbietet. Schließen wird gemerkt; über ☰ → „Install app" jederzeit erreichbar; in der installierten App unsichtbar.
- **Datensätze von GitHub aus der App:** Der Katalog lädt jetzt auch dann, wenn die App als lokale Datei geöffnet ist, direkt von GitHub (`raw.githubusercontent.com`, CORS offen). Zusätzlich Knopf „From GitHub catalog" im Import-Dialog. Dateiimport bleibt gleichberechtigt daneben.
- Tests in `test_catalog.py` erweitert (GitHub-Quelle gemockt, Banner, Android/iPhone-Schritte, „Install now", installierter Modus). Nicht geprüft: das Verhalten auf iPhone, echter Installationsdialog (nur simuliert).

## 39. Lern-App: Datensatz „Human Cardiovascular System" — 2026-12-08

- Auf Holgers Wunsch ein zweiter Datensatz aus Physiologie/Medizin. Gewählt: Herz-Kreislauf-System (Vorschlag mit Begründung im Chat, Zustimmung erteilt).
- Quellen: `learning-app/datasets/cardiovascular/*.txt` (Herz-Anatomie, Herzphysiologie mit Aktionspotenzialen und Herzzyklus, EKG, Arterien, Venen, Lymphe, Blut mit Atemgasen und Gerinnung, Hämodynamik und Regulation). Ergebnis `cardiovascular-system.json`: **445 Strukturen, 246 Verbindungen**.
- Verbindungen sind echte Wege: Blutfluss durch Herz und Körper, Reizleitung, Herzzyklus-Phasen, Reflexbögen (Barorezeptoren), RAAS, Gerinnung, Zusammenhänge von Herzzeitvolumen und Druck. „Teil von" steht nur im Baum.
- `build_dataset.py` kann jetzt mehrere Datensätze (`DATASETS`); `build_catalog.py` hat beide in `index.json`. Neuer Test `test_cardiovascular.py` prüft Inhalt (Wege vom Bauer aus erreichbar: Blutkreislauf, Reizleitung, Barorezeptor-Reflex, RAAS, Gerinnung) und die App (Import, Datencheck, Quiz, Karteikarten). `test_catalog.py` unabhängig von der Reihenfolge im Katalog.
- Inhalte aus Fachwissen, **nicht gegen ein Lehrbuch geprüft**. Wahrscheinliche Schwachstellen: Zahlenangaben (Druckwerte, Anteile), Herkunft einzelner Fachbegriffe, strittige Einordnungen (z. B. Chordae tendineae unter den AV-Klappen statt unter einer Kammer). Fehler, die Holger beim Lernen meldet, in den Textquellen korrigieren.

## 40. Lern-App Phase 2: Startseite „Today", einheitliche Lernsitzung, untere Navigation — 2026-12-08

- **Startseite „Today":** Sobald ein Datensatz in der Bibliothek ist, startet die App auf „Today". Je Datensatz: Zahl der zu wiederholenden und neuen Karten, Balken „gemeistert", Knöpfe „Learn" und „Browse". Die Zahlen werden auch für nicht geöffnete Datensätze berechnet (`deckInfo`, gleiche Regel wie `cardList`; ein Test vergleicht beide). „Learn" öffnet bei Bedarf den anderen Datensatz.
- **Einheitliche Lernsitzung („Learn"):** bis zu 20 fällige Karten, gemischt. Schon gesehene Karten werden als Multiple-Choice-Frage gestellt (aus dem vorhandenen Quiz-Generator), neue Karten und Wiederholungen als Karteikarte (aufdecken, „Knew it" / „Didn't know"). Eine Antwort bewegt die Karte im Leitner-System **und** zählt in der Quiz-Statistik. Falsch: Karte fällt in Box 1, kommt am Ende derselben Sitzung als Karteikarte wieder. Nach der Sitzung Zusammenfassung („richtig beim ersten Mal"), „Study more" wenn mehr fällig ist. Bereich wählbar (ganzer Datensatz / Auswahl mit Unterstrukturen / nur Auswahl), geteilt mit den Karteikarten.
- **Untere Leiste (Handy):** Today · Outline · Details · Learn. Auf breiten Bildschirmen stehen 🏠 und 🎓 im Kopf neben dem Gliederungsbaum. Der alte Quiz-Knopf (🎲) und die Karteikarten (🃏) bleiben als eigene Modi erhalten.
- Technik: `gradeCard()` ist die eine Stelle, die Karten zwischen Boxen verschiebt (Karteikarten und Lernsitzung). Rückwärts-Taste kennt die neuen Ansichten (`t`, `l`). Neuer Test `learn`: `learning-app/tests/test_learn.py`; `test_app.py` angepasst (Start auf Today). `stamp_sw.py` nach Änderung ausgeführt.
- **Nicht geprüft:** Bedienung auf einem echten Handy (Größen, Gefühl für Sitzungslänge), iPhone. Bewusst nicht gebaut: Tagesziel/Serien, Vorlernen bei „nichts fällig", einstellbare Sitzungslänge.

## 41. Lern-App: bequemere Wege, eigene Lernauswahl, Brücke zwischen Struktur und Lernen — 2026-12-08

Rückmeldung von Holger nach dem Ausprobieren (sinngemäß): Das Navigieren in den Verbindungen ist umständlich; er will selbst wählen, welche Strukturen in die Lernkarten kommen; es soll eine bessere Verbindung zwischen dem Strukturteil und dem Lernteil geben. Umsetzung (meine Lesart, in dieser Reihenfolge):

- **Verbindungen:** Strukturseite zeigt „Leads to →" und „Comes from ←"; jede Zeile ist ein großer Knopf direkt zur Struktur am anderen Ende (mit dem Namen der Verbindung darunter), ⓘ öffnet die Verbindung. Verbindungsseite: große Knöpfe für Anfang und Ende, darunter „Follow the path" mit den nächsten und den vorherigen Schritten, sodass man einen Weg (z. B. Blutfluss, Reizleitung) von Schritt zu Schritt verfolgen kann.
- **Lernauswahl („Studienliste"):** Je Datensatz wählt man Strukturen selbst: ☑ im Gliederungsbaum schaltet den Auswahlmodus ein; Tippen wählt eine Struktur samt allem darunter (erneut tippen entfernt), Leiste unten zeigt Zahl der Strukturen und Karten, „Done" speichert. Auch auf der Strukturseite („Add to study list"). Die Liste ist im Baum mit ★ markiert und gilt als Bereich „My study list" in Learn, Karteikarten und Quiz; Today zählt dann nur die Liste. Regel für Verbindungskarten: nur wenn **beide** Enden gewählt sind. Die Liste wird mit dem Fortschritt exportiert und beim Import übernommen, wenn das Gerät noch keine hat.
- **Brücke:** „🎓 Learn this" auf jeder Strukturseite; in der Lernsitzung „📍 In outline" springt zur Struktur; die Zusammenfassung nennt unter „Look these up" die verfehlten Karten als Links.
- Tests: `test_study.py` neu; `test_catalog.py` wartet vor `reload` (Dialog-Schließen löst `history.back()` aus, das kollidierte mit dem Reload).
- Nicht geprüft: Bedienung auf dem echten Handy (Tippflächen, Größe der Auswahlleiste). Bewusst offen: Auswahl per Suche, mehrere benannte Listen, Verbindungen schon bei einem gewählten Ende.

## 42. Spaced Repetition nach Anki-Art (2026-12-08)

**Geändert:** Das Leitner-System (5 Boxen) ist durch ein Anki-ähnliches Verfahren ersetzt (`schedule()` in `learning-app/index.html`). Neue Karten durchlaufen Lernschritte (1 und 10 Minuten), danach wachsen die Abstände mit der Leichtigkeit (Start 250 %); „Again“ bei einer Wiederholung zählt als Lapse und schickt die Karte in Relearning. Vier Knöpfe (Again, Hard, Good, Easy) mit Zeitvorschau wie bei Anki, in Karteikarten und Lernsitzung. Tageslimits (20 neue, 200 Wiederholungen), Lerntag ab 4 Uhr, „20 more new cards“ nach Erreichen des Limits. Einstellungen unter ☰ → Study settings. Today zeigt neu / lernend / zu wiederholen, Fortschritt zeigt New / Learning / Young / Mature, Lapses und mittlere Leichtigkeit. Alte Karten werden beim Lesen umgerechnet (Box 1 → Lernen, Box 2–5 → Wiederholung mit 1/3/7/21 Tagen); Fortschritts-Import behält Intervall, Leichtigkeit und Lapses. Test `test_srs.py`; vorhandene Tests angepasst.

**Offen:** Auf dem echten Handy ausprobieren (Knopfgröße, Vorschau-Texte). Nicht umgesetzt: Anki-FSRS, Leech-Markierung, Tagesziel-Serie, Rückgängig-Knopf, eigene Intervall-Faktoren in den Einstellungen.

## 43. Bilder im Lernbereich (2026-12-08)

**Geändert:** Bilder aus den Strukturen und Verbindungen erscheinen jetzt im Lernen: auf der Rückseite der Karteikarten (Lernsitzung und Karteikarten-Modus) und als neue Frage „Which structure is shown in this image?“ (Lernsitzung, Quiz). Bildunterschriften werden in Fragen nicht gezeigt. Test `test_learn_images.py`.

**Offen:** Die mitgelieferten Datensätze haben noch keine Bilder (über „Suggest images“ hinzufügen, auf dem Handy testen). Mögliche Erweiterungen: Bild auf der Kartenvorderseite („Was ist das?“), Beschriftungsaufgaben mit Bildmarkierungen.

## 44. Weitere Bildquellen (2026-12-08)

**Bewertung der Liste:** Übernommen: **Wikidata** (Bild P18, von Redakteuren für genau diese Struktur gewählt, hohe Trefferqualität, Datei liegt auf Commons), **Openverse** (CC-lizenzierte Bilder aus Flickr, Museen, Wikimedia; API ohne Anmeldung, CORS offen, Autor und Lizenz in der Antwort). Beide zusammen mit dem bisherigen **Wikimedia Commons**. Nicht übernommen: **Pexels, Unsplash, Pixabay** – API-Schlüssel nötig (Anmeldung), Stockfotos ohne medizinische Motive, eigene Lizenzbedingungen. Spätere Kandidaten: Open-i (NIH, medizinische Abbildungen aus offenen Artikeln), Europe PMC.

**Geändert:** `IMG_SRC` in `index.html`, Quellenauswahl im Bilddialog, Quellenname unter jedem Vorschaubild, Ausfall einer Quelle blockiert die anderen nicht. Test `test_image_sources.py` (Mocks).

**Offen:** Echte Antworten der drei APIs auf dem Handy prüfen (CORS bei Openverse-Vorschaubildern und Offline-Speichern, Trefferqualität bei Fachbegriffen). Lizenzen vor dem Weitergeben eines Datensatzes prüfen; `credit` enthält die Angaben.

## 45. Studienliste verwalten (2026-12-08)

**Anlass:** Holger war unsicher, ob er die Liste verwalten (Einträge entfernen) und im Zusammenhang mit dem Gliederungsbaum sehen kann. Vorher ging nur: Auswahlmodus im Baum (ganze Zweige an/aus), Stern im Baum.

**Geändert:** Eigene Seite „My study list“ (Menü ☰, Knopf „List“ im Auswahlmodus) mit allen gewählten Strukturen, ✕ pro Eintrag, Liste leeren, direkt lernen, im Baum weiterwählen. Stern-Knopf ★ im Gliederungskopf: Baum zeigt nur die Liste mit den Wegen dorthin. Kopfzeile des Gliederungsbereichs bricht jetzt um, damit auf schmalen und breiten Bildschirmen alle Knöpfe erreichbar bleiben.

**Offen:** auf dem Handy ausprobieren (zweizeilige Kopfzeile); mögliche Erweiterungen: mehrere Listen je Datensatz, Liste teilen/exportieren.

## 46. Bild auf der Kartenvorderseite (2026-12-08)

Karteikarten von Strukturen mit Bild zeigen in etwa jeder zweiten Runde das Bild zuerst („Which structure is this?“); die Rückseite zeigt dann den Namen samt Funktion und Herkunft. Gilt für Karteikarten-Modus und Lernsitzung (neue und lernende Karten). Test in `test_learn_images.py`. Offen: Verbindungen (Kanten) mit Bild bleiben bei Bild nur auf der Rückseite.

## 47. Übersichtlichere Oberfläche (2026-12-08)

**Anlass:** Das Menü hatte 17 Einträge in einer Liste, die Kopfzeile des Gliederungsbaums neun Symbolknöpfe in einer Reihe.

**Geändert:** Menü in fünf Gruppen mit Überschriften und zwei Spalten, Alltägliches (Lernen) oben, Seltenes (Backup, Werkzeuge) unten; „Quiz“ im Menü ergänzt. Gliederung: Titelzeile und eigene Werkzeugzeile mit beschrifteten Knöpfen; im Baum Zahlenkreise mit der Anzahl der Unterstrukturen, damit große Zweige auf einen Blick erkennbar sind. Test `test_study_manage.py` an die Zahlenkreise angepasst.

**Ideen für später:** Baum mit Suchfeld und Filter („nur Strukturen mit Bild / ohne Funktion“), Details-Seite in einklappbare Abschnitte gliedern, Today mit Knopf „Study list“.

## 48. Studienliste: einzelne Struktur wählen (2026-12-08)

**Fehler (von Holger gemeldet):** Im Auswahlmodus wählte ein Tipp auf eine Struktur (z. B. Heart) immer alle Unterstrukturen mit; die Struktur allein ließ sich nicht wählen.

**Geändert:** Tipp auf die Zeile wählt nur diese Struktur. An Zeilen mit Unterstrukturen steht ein Knopf „＋n“ (n = Zahl darunter), der alles darunter hinzufügt oder wieder entfernt. Strukturseite hat „Add to study list“ (nur diese) und „Add with substructures (n)“. Markierung: ☑ gewählt, ▣ nur etwas darunter gewählt. Tests `test_study.py` und `test_study_manage.py` angepasst.

## 49. Update-Hinweis zuverlässiger (2026-12-08)

**Meldung von Holger:** Die App zeigte das Band „Neue Version“ nicht. **Wahrscheinliche Ursache:** Der Service Worker sucht nur beim Öffnen der Seite nach einer neuen Version; eine installierte App bleibt auf dem Handy oft tagelang im Hintergrund und wird nur fortgesetzt, nicht neu geladen. (Serverseitig stimmte der Stempel in `sw.js` auf `main`; ob GitHub Pages ausgeliefert hat, ist von hier aus nicht prüfbar.)

**Geändert:** Prüfung auch beim Zurückkehren in die App und alle 30 Minuten; Menü ☰ → „Check for updates“ (meldet Stand oder zeigt das Band) und „Reload app files“ (Service Worker und App-Dateien-Cache löschen, Daten bleiben). Test in `test_catalog.py`.

**Offen:** Auf dem Handy bestätigen. Wer noch die alte Version hat, muss sie einmal komplett schließen und neu öffnen (eventuell zweimal), bis das Band erscheint.

## 50. Detailseite neu geordnet (2026-12-08)

**Anlass:** Holger: Das Muster der Details-Seite ergebe wenig Sinn. Vorher kamen nach dem Titel drei Knopfreihen (auch Bearbeiten), dann Bilder, „Part of“, „Consists of“, Etymologie und erst weit unten die Funktion. **Geändert:** Inhalt zuerst (Funktion, Etymologie, Bilder, Bestandteile als Chips, Verbindungen), Bearbeiten-Knöpfe ans Ende, „Part of“ als eine Zeile unter dem Titel (der Pfad steht schon oben), leere Etymologie ausgeblendet. Gleiche Logik für Verbindungsseiten. **Offen:** Rückfrage, ob mit „Details“ genau diese Seite gemeint war.

## 51. Lernen: Karten und Multiple Choice zusammen (2026-12-08)

**Anlass:** Holger: Der Learn-Knopf führte nur zu den Karteikarten, nicht zu Multiple Choice; beides sei Lernen. **Ursache:** Fragen kamen nur für Karten im Status `review`; wer neu anfängt, sah nur Karteikarten. **Geändert:** Neue Karten erscheinen zuerst als Karteikarte, danach (Wiederkehr nach der Bewertung oder in der Wiederholung) als Frage. Zusätzlich Auswahl „How to learn“ in der Lernsitzung: Cards + questions / Flashcards only / Questions only. Tests angepasst (`test_learn`, `test_study`), neue Prüfungen in `test_srs.py`.

## 52. Rückgängig-Knopf beim Lernen (2026-12-08)

**Anlass:** Holger bat um Verbesserungsvorschläge. Ein Fehltipp auf dem Handy (Again statt Good) verfälscht sonst den Lernplan. **Geändert:** „↶ Undo last answer“ in der Lernsitzung und im Karteikarten-Modus (eine Stufe zurück: Karte, Tageszähler, Quiz-Statistik und Warteschlange werden wiederhergestellt). Test in `test_srs.py`. **Weitere Vorschläge (nicht gebaut):** Tagesziel und Serie, „Vorlernen“ wenn nichts fällig ist, Suchfeld und Filter im Baum, Einklapp-Abschnitte auf der Detailseite, Dunkelmodus, eigene Notizen je Struktur, Eselsbrücken-Feld, Bilder-Beschriftungsaufgaben, Fortschritts-Verlauf (Kalender).


## 53. Extras-Paket (2026-12-08)

Auf Holgers Wunsch („Mach einfach alles“) umgesetzt: Gliederungsfilter, eigene Notizen/Eselsbrücken, Theme Auto/Hell/Dunkel, Tagesziel und Serie, Lernkalender (28 Tage), „Study ahead“ wenn nichts fällig ist, einklappbare Abschnitte auf den Detailseiten (Edit zugeklappt). Dazu Undo (Commit 71f576d). Test `test_extras.py`; alle 14 Testdateien grün. Offen: Bedienung auf dem echten Handy, Verlauf (`hist`) wird nicht exportiert/importiert (nur lokal).


## 54. Today-Zähler klickbar, Datensatz Zellbiologie (2026-12-08)

Auf Today sind die Zähler (new / learning / to review) und „study list“ jetzt Knöpfe; „open“ ist nur Text. Neuer Datensatz Cell Biology (Membran und Transport, Organellen, Zytoskelett, Verbindungen, Biomoleküle, Genexpression, Signalwege, Zellzyklus, Zelltod, Zelltypen, Methoden). Offen: fachliche Prüfung gegen ein Lehrbuch, Bilder über „Suggest images“.


## 55. Einstellungen übersichtlicher, Lernart „Type the answer“ (2026-12-08)

Einstellungsdialog in drei Gruppen mit Erklärung, dass die Abstände für Karten und Fragen gemeinsam gelten; Voreinstellungen; Feinwerte eingeklappt; Lernart auch im Dialog wählbar. Neue Lernart: Namen eintippen. Ideen offen: Lückentext, Wahr/Falsch, Paare zuordnen, Wegfolge ordnen, Rückrichtung (Funktion → Name als Karte), Bild beschriften.


## 56. Bildquelle Openverse ersetzt durch Wellcome Collection (2026-12-09)

Openverse lieferte auf Holgers Handy nichts. Ersatz: Wellcome Collection (`api.wellcomecollection.org/catalogue/v2/images`, kein Schlüssel; nur Bilder mit offener Lizenz). Antwortform nur mit Mocks getestet; Wikimedia und Wikidata funktionieren laut Holger. Offen: Wellcome auf dem Handy bestätigen; weitere Kandidaten NIH Open-i (Lizenz je Artikel), Wikipedia-Titelbilder.

## 57. Wellcome-Bilder und Kurzfassung der CLAUDE.md (2026-12-09)

Wellcome-Treffer zeigten kein Bild: Die Antwort liefert als `thumbnail.url` die `info.json`-Adresse. Die App baut jetzt aus der IIIF-Basis die Bildadressen (`/full/!320,320/0/default.jpg`, `/full/!800,800/0/default.jpg`); Test in `test_image_sources.py`. Auf dem Handy noch zu bestätigen. `CLAUDE.md` von 23 KB auf etwa die Hälfte gekürzt (Feature-Chroniken stehen hier im Masterplan). Holger erlaubt dauerhaft, getestete Änderungen selbst nach `main` zu bringen (Fast-Forward, kein Force-Push).
