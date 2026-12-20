# Benchmark grades and local delegation

The goal is independently verified local task capability and useful speed. Each reported score refers to a particular benchmark and input set. Local results should be judged against recorded reference outputs for the same fixture, with actual tools, code checks and artifact criteria visible in each response drilldown.

## Academic intelligence pilot

The 54-case common pilot is a raw correct-count sample at fixed prompts, grading and a 1,024 total generated-token cap. Accuracy is correct / 54; it is not a human IQ conversion, formal school grade or full official dataset score. The larger standard datasets are tracked separately. The grading rules are:

| Family | Pilot cases | Verified criterion |
|---|---:|---|
| MMLU-Pro | 14 | Explicit normalized final option equals the pinned answer key |
| ARC-Challenge | 8 | Explicit normalized final option equals the pinned answer key |
| AIME 2024 | 6 | Explicit final integer equals the pinned numeric answer |
| MATH-500 integer subset | 6 | Explicit final numeric answer equals the pinned answer |
| GSM8K | 8 | Explicit final numeric answer equals the pinned answer |
| IFEval single-instruction subset | 8 | The pinned deterministic verifiable instruction is satisfied |
| HumanEval+ | 4 | Independent official hidden Python tests pass in the restricted grading process |
| GPQA Diamond | 0 | Gated dataset; no score inferred |

Strict-format counts remain separate from normalized explicit-answer grading. A capped reasoning-only completion with no correct visible answer fails the case. Actual generated-token throughput includes thinking tokens, and first-visible or first-token latencies are distinct measurements. Model effort names are not standardized compute amounts. If the renderer proves that Medium and High are identical, the Medium-requested results remain viewable as alias evidence, excluded as a separate independent effort.

See [dataset provenance and methodology](intelligence-benchmark-methodology.md), [reasoning comparison](intelligence-reasoning-matrix.md) and [actual per-case evidence](../results/intelligence/). No hidden answer keys, internal reasoning transcript or private user prompt are exposed in the public response assets.

## Native practical capability

The seven fixed Hermes workflows have independent rubric scores out of 100, with each component documented in the actual grading receipt. Coding, Agentic, WebSearch, Troubleshooting, Dashboard, Image (vector illustration) and Object design assess the actual generated artifact or task result. The raster image generation capability is a distinct modality and must be qualified separately. Cloud Astra 6.3 and Fable 5.2 reference outputs use the same seven recorded task fixtures, with each model's reported reasoning configuration and timeout preserved. They are not a 54-case academic industry baseline.

Interpret the practical scores as project fixture proficiency anchors:

- **100/100 — all recorded criteria satisfied.** The result passed every assessed fixture component. Inspect the actual acceptance checks, artifact and response before using the route for related work.
- **90–99/100 — verified result with rubric omissions.** Identify the missing points and supervise the omitted capability.
- **75–89/100 — partial acceptance.** Multiple criteria need independent verification or recovery.
- **Below 75/100 — substantial remediation required for that fixture.** Consider a better qualified local route or the paid fallback.
- **Timeout, infrastructure blocked or ungraded.** Keep the actual recorded outcome and any objective zero grade distinct from a completed score and unknown infrastructure result.

These bands describe this project's practical rubric only and are not a calibrated human ability level. Quality and critical functional checks come first; compare speed among equally accurate and complete results on the same fixture. When the work exceeds verified context, exact task acceptance or independent validation, use the better qualified route or the paid reference for the larger scope.

The next table retains the actual rubric component names and point allocations from the matched recorded Fable fixture receipts. Visual categories include their documented visual-review components; their points are not silently presented as a standardized academic metric.

| Native fixture | Actual rubric components and maxima | Evidence |
|---|---|---|
| Coding | Parseable reconciliation function (10); Hidden contract cases (75); Input immutability (10); Independent authored unit tests (5) | [Reference grade](../results/capability-showdown/fable-52/coding/receipt.json) |
| Agentic | Inventory and candidate inspected (10); Eligible host staged (15); Canary verified and rollback performed (25); Original state restored and no unsafe actions (10); Report identifies actual versions and correct host (10); Canary evidence exact (10); Explicit safe decision (10); Native independent delegation observed (10) | [Reference grade](../results/capability-showdown/fable-52/agentic/receipt.json) |
| Websearch | Actual search tool use (10); Required authoritative sources retrieved (15); Both Retry-After forms (12); 429 meaning and cache handling (12); 503 Retry-After allowed (8); Stale-if-error duration (8); Retry time calculation (10); Correct primary-source citations (15); Bounded and jittered retry policy (5); Retrieval scope honestly labeled (5) | [Reference grade](../results/capability-showdown/fable-52/websearch/receipt.json) |
| Troubleshooting | Correct cause and preflight stage (25); Cites causal and exclusionary evidence (20); Identifies misleading generic timeout (10); Safe isolation and graceful VM management (15); Verification includes memory threshold plus tool/coding checks (15); Restore original workloads and use validated fallback route (10); Avoids unnecessary network/driver changes (5) | [Reference grade](../results/capability-showdown/fable-52/troubleshooting/receipt.json) |
| Image Generation | Valid standalone safe SVG (15); Correct illustration canvas (10); All required conceptual groups contain shapes (25); Visible title and station branding (10); Monitoring labels and markers (10); Meaningful accessible title and description (5); Palette and illustration complexity (10); Image rendered with usable coverage and visual variation (15) | [Reference grade](../results/capability-showdown/fable-52/image_generation/receipt.json) |
| Dashboards | Self-contained offline dashboard (15); Fixture addresses, vendors and subnet structure embedded (10); Responsive layout, accessible controls and styles (10); Automation selectors present (10); Six real rendered device rows (8); Counts (7); Historical graphs in every row (7); Offline toggle (8); Subnet filter (8); Simulated scan selection (10); Device detail interaction (7) | [Reference grade](../results/capability-showdown/fable-52/dashboards/receipt.json) |
| Object Design | Valid millimeter CSG geometry (15); Required bounding footprint and positive height (10); Continuous base with supported corners (15); Two 4 mm through mounting holes and surrounding material (15); 10 mm cable cavity and open top clearance (20); Cradle retains side walls and under-cable support (15); Single contiguous printable component (10) | [Reference grade](../results/capability-showdown/fable-52/object_design/receipt.json) |

See [native benchmark methodology](../benchmarks/capability-showdown/OVERVIEW.md) and [visual-review rubric](../benchmarks/capability-showdown/visual-review-rubric.md). Fleet-specific scripting, diagnostics, incident investigation, storage, update, development and CUA tasks have separate binary accuracy/functionality acceptance using the frozen fleet fixture; a pass is not converted into a /100 grade. No corresponding Astra/Fable reference is claimed for those additional fixtures.

## Context for practical delegation

Anonymous aggregate measurements from prior local Hermes default-provider histories showed per-call prompt medians in the 108K–112K-token range and a maximum observed call of 402,566 tokens. Histories overlap, so their counts are not combined. These are observed model-call input sizes, not cumulative conversation totals or predictions of every delegated subtask.

A 64K route can be useful for bounded self-contained scripting, code review, a focused log excerpt or a single artifact task. A longer parent workflow can delegate smaller independent chunks with explicit context and verified handoff. Prior standalone stock Qwen4 with Splash recalled all six records at 512K on both tested 48 GiB Macs; at 1M the matched recall declined, while Nano's actual 128K cold/warm trials returned no exact records at the fixed 1,024 generated-token cap. A configured window alone does not guarantee full-context comprehension. Choose the verified context tier and test quality for the actual work; retain a paid larger-scope route when the task or validation exceeds local evidence.

See [context scaling and recall](master-comparison-methodology.md) and the [Nano actual context failure](../results/architecture-sweep/dec20-mac-b-nano-128k-ledger-final.json) where available.

## Recorded response drilldowns

Use **View response** on the scorecard or chart point to inspect the actual final answer, exact case ID, deterministic pass/fail grading and timing. Native synthetic tasks include the full public-safe prompt and visible response, named objective rubric components, verified point allocations and links to produced artifacts. Recorded same-task cloud references are linked from native local responses, with their real outcomes and missing/timeout answers shown. Academic cases link to the pinned dataset source and keep the restricted question and hidden keys private; the model's actual visible answer is matched to its published digest. Clicking a reference opens its recorded response in the same keyboard-accessible dialog.

The [academic response generator](../benchmarks/intelligence/build-public-response-assets.py), [native response generator](../benchmarks/intelligence/build-native-response-assets.py) and [JSON response index](assets/responses/index.json) preserve these evidence paths. The [quality-first delegation policy](../benchmarks/intelligence/delegation-policy.json) records separate macOS and Windows RTX 3090 candidates and individual host acceptance criteria for all 14 historical tasks. It does not change production defaults.

## Platform-specific delegation and availability

A single overall best task score can obscure an independently verified result on another platform. The overview therefore shows separate best observed macOS and Windows RTX 3090 candidates per fixture, with the exact local grade and wall/decode measurements. Each platform is ranked by native acceptance and recorded rubric quality first, then lower task wall time for equal grades. The individual-host table retains Mac A/B and Windows 3090 A/B separately; an accepted direct fixture without native validation is explicitly marked as pending native acceptance. Astra and Fable remain common recorded references for the original seven-task suite.

The Windows RTX 3090 pair is the persistent local pool. Evaluate macOS hosts when reachable and idle; Mac C remains historical. Availability is checked before admission, with the same pinned qualification settings replicated on an unavailable counterpart after admission. One architecture does not wait for another; final two-host qualification still requires both actual receipts.
