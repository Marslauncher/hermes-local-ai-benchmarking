# Independent visual review v1.0

Visual quality is a separate review of the rendered artifacts. It does not alter the existing deterministic functional and accuracy score. All seven workloads retain their objective test scores; this additional review applies to Image Generation, Dashboards, and Object Design only.

One reviewer evaluates appearance and visual communication at a fixed image scale. Each reviewed category has five equally weighted dimensions, scored independently from 0 to 20. A score of 20 means a dimension is exceptionally clear, coherent and polished for the requested brief. Scores of 16–19 indicate strong execution with minor limitations; 12–15 indicate competent work with visible limitations; 8–11 indicate basic or uneven work; 4–7 indicate major omissions or usability problems; 0–3 indicate absent or unusable evidence. Score the rendered artifact as supplied. Use a short observation supporting each subscore. The total is the sum of these five subscores.

## Artwork (rendered SVG)

| Dimension | Maximum | Review criteria |
| --- | ---: | --- |
| Composition and hierarchy | 20 | Visual balance, focal point, sensible spatial organization, intentional use of negative space. |
| Readability and information | 20 | Title, branding, monitoring label sizes and visual hierarchy, useful separation of informational elements. |
| Color and contrast | 20 | Coherent navy/teal/coral palette, adequate contrast, meaningful tone separation and atmosphere. |
| Illustration craftsmanship | 20 | Convincing lighthouse, ocean and light beam, depth, coherent geometry, refinement of drawn elements. |
| Originality and brief fulfillment | 20 | Distinct visual concept, integration of monitoring panel, thoughtful interpretation and overall poster quality. |

## Dashboard (1440×1050 rendered screenshot)

| Dimension | Maximum | Review criteria |
| --- | ---: | --- |
| Information hierarchy | 20 | Immediate understanding of network state and counts; coherent relationship between controls, devices, details and scan results. |
| Operational clarity | 20 | Legible device rows, useful subnet separation, clear status and ports, quickly scannable relevant information. |
| Visual consistency and craft | 20 | Cohesive styling, typography, spacing and alignment, well-considered graphs and status markers. |
| Readability and visual accessibility | 20 | Contrast, relative text sizes, clear controls and labels, meaningful status cues beyond color. |
| Layout and density | 20 | Efficient use of viewport, sensible content grouping, absence of obvious clipping or overflow, comfortable visual navigation. |

The objective browser test separately confirms the actual filter/selection/details functionality. A single fixed viewport can provide visible layout evidence, but it cannot verify keyboard behavior or responsiveness at all breakpoints.

## Object design (fixed-renderer sampled CAD preview)

| Dimension | Maximum | Review criteria |
| --- | ---: | --- |
| Functional form communication | 20 | Mounting base, cable-guide channel, insertion direction and functional geometry are visually easy to discern. |
| Geometry economy | 20 | A purposeful, uncluttered form, sensible material distribution and minimal gratuitous geometry. |
| Integration and proportions | 20 | Balanced footprint, meaningful relationship of cradle, mounting holes and base; coherent transitions. |
| Apparent handling and access | 20 | Visible mounting access, practical cable insertion opening, useful clearances and plausible use ergonomics. |
| Apparent print-conscious design | 20 | Simple coherent geometry, visible base stability, few obviously unsupported or tiny features. |

This is a visual product-design review, using the same fixed isometric renderer for every model. Surface finish can be assessed only to the 1-mm sampled CAD preview resolution. The objective geometry checks establish the specified sample clearances and topology; this visual score is not structural analysis, ergonomic certification, or real-world print qualification.

## Procedure and output

- Review only PNGs produced by the established safe renderer. Copy them to a temporary directory labeled with anonymous sample IDs before review, and shuffle each reviewed cohort. Record image digest, case, dimension values, concise observed rationale and total. Model identities are mapped back only after all available previews in that cohort are reviewed.
- The cloud baseline cohort is reviewed first, local models in later available cohorts. The labels and presentation order are anonymized within a cohort. The reviewer may recognize stylistic output or know which artifacts are available; this is an assisted, non-panel subjective review, and it must not be characterized as fully blind or statistically validated.
- Store one `visual-review.json` alongside each category receipt. Fields: `schema_version`, `rubric_version`, `model_id`, `category`, `review_scope`, `anonymous_id`, `preview_sha256`, `subjective_score`, `max_score`, `dimensions` (array of `name`, `score`, `max_score`, `observation`), and `summary`. Missing previews produce no score. Do not merge the subjective score into the existing objective score.
