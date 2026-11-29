# QTrack release versioning

QTrack uses `MAJOR.MINOR.PATCH` for application releases. Choose the version by comparing everything in the candidate with the last release distributed to users. Use the highest applicable change level and assign one version to the entire release.

## Choose the version bump

| Bump | When to use it | QTrack examples |
| --- | --- | --- |
| **Patch** | Fix or refine existing behavior while preserving supported workflows and compatibility. Small additions to an existing capability also qualify. | Correct a turnout dimension while preserving existing plan behavior, fix an undo bug, update a bundled dependency without changing platform requirements, or add a few sections to an already supported track system. |
| **Minor** | Add a distinct capability or substantially expand what users can do while preserving existing workflows and compatibility. Several smaller changes qualify when together they enable a meaningfully broader workflow. | Add a parts inventory, introduce a new editing workflow, add support for another operating system, or expand catalog coverage enough to plan with a previously unsupported scale or track system. |
| **Major** | Make an intentional breaking change to a supported workflow or compatibility commitment. Use `1.0.0` for the first release that explicitly establishes the stable compatibility commitments. | Drop a supported platform, remove a supported workflow, or change plan or catalog data so existing supported layouts require manual conversion or lose information when opened. |

Judge the size of a change by its practical effect. Consider which workflows, track systems, platforms, and saved plans are affected. Commit count, lines changed, and time spent do not determine the bump. A large set of fixes can qualify for a patch. A small change that breaks existing plans requires a major bump.

Apply the same rules while QTrack is on `0.x`. For example, from `0.8.1`, a patch becomes `0.8.2`, a minor becomes `0.9.0`, and a major becomes `1.0.0`. A minor bump resets the patch to zero. A major bump resets both the minor and patch to zero.

## Check compatibility

Review the supported behavior of the previous release where the candidate changes it:

- Existing plan libraries, native `.trackplan` files, and supported `.trackapp` imports and exports.
- Catalog part IDs, connector ordering, and the geometry of parts already used in saved layouts.
- Supported platforms, installation requirements, and the upgrade path.

An automatic migration can preserve compatibility if existing plans retain their data and meaning and the upgrade preserves any documented rollback or exchange guarantees. Verify those behaviors with representative plans when a migration affects them. Application versions, [plan format versions](docs/files-and-data.md#portable-plan-contract), and catalog revisions are separate identifiers.

## Assign the release number

1. Identify the last distributed release and the source revision or bundle that represents it.
2. List the candidate’s shipped changes, including application code, packaged catalogs, dependencies, and installer behavior. Documentation, tests, and CI changes alone do not require an application release when the distributed product is unchanged.
3. Select the highest applicable bump. For example, a new editing workflow shipped alongside catalog corrections gets one minor bump.
4. Record the reason for the bump, any compatibility changes, and the verification results in the release notes. Use the assigned version consistently in the [bundle build](docs/phase-4-review.md#build-and-reproduce), release notes, and Git tag if one is created.

Use a suffix such as `0.9.0-rc.1` for a distributed release candidate. Increment the suffix for each changed candidate. Once a version has been distributed, assign a new version to any changed bundle.

## Worked example — `0.8.1` to `0.9.0`

1. **Baseline.** The `0.8.1` Ubuntu amd64 bundle contains 88 track definitions across 10 system records. [Release baseline](docs/releases/0.9.0-rc.1.md#version-decision)
2. **Candidate changes.** Catalog revision `sectional-11` contains 886 definitions across 42 system records. It adds track in HO, S, and Z and supports new junction types, including three-way turnouts and double slips. [Catalog coverage](docs/files-and-data.md#native-compatibility) · [Turnout geometry](docs/turnout-drawing-review.md)
3. **Compatibility evidence.** All 88 baseline definitions retain identical geometry and connector ordering in SQLite and JSON. The plan reader, writer, and installer match the `0.8.1` bundle. The 55 regression tests passed with each backend. An installed upgrade from `0.8.1` was unverified when the version was selected.
4. **Decision.** Assign `0.9.0`. The new scales and junction types substantially expand the layouts users can plan, and the compatibility review found no breaking change.
