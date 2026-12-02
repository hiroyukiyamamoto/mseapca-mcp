# Database provenance and terms

The requested source is `hiroyukiyamamoto/AI/apps/mseapca-db-web/seed_data/default_pathways.json`, pinned to commit `1fa2e6b7a479429e2842c60c15208d105e8473db`, blob `e51a166b71647a1bcdaf9c3ac0a3e9e393620c24`. The source repository requires access. No application code, accounts, authentication files or monitoring jobs are copied.

The immutable normalized snapshot is `data/catalog.json.gz`; `data/manifest.json` records provenance and counts. From 5,046 records, 305 KEGG-origin sets are excluded. All KEGG cross-reference fields (75,117), restricted identifiers and incompatible metadata are removed; 35 metabolite records lacking independent usable identification are dropped. The build allowlists eight sources and retained fields; unknown sources are rejected. Tests scan every retained string and key. Raw source exports remain ignored and must not be committed. The audit is a technical exclusion check, not a legal determination about every upstream record.

| Source | Sets | Terms / status |
|---|---:|---|
| Reactome | 1,731 | Data CC0: https://reactome.org/license |
| WikiPathways | 599 | Content CC0: https://sandbox.wikipathways.org/terms.html |
| PathBank | 870 | Noncommercial terms; commercial permission required: https://pathbank.org/about/ |
| integMET | 2,115 | No general redistribution/commercial license verified in this audit |
| ILDMDB | 60 | No general redistribution/commercial license verified in this audit |
| MACdb | 17 | No general redistribution/commercial license verified in this audit |
| ProMENDA | 514 | No general redistribution/commercial license verified in this audit |
| MetSigDis | 18 | No general redistribution/commercial license verified in this audit |

Source attribution and supplied descriptions remain in the snapshot. Study metadata is not a verified chemical or disease-direction assertion. Exclusion of KEGG does not license other sources. The project's MIT license covers wrapper/site code, not these data. License clearance for unrestricted commercial redistribution remains unresolved for the sources indicated above; do not advertise this snapshot as universally unrestricted. Source-provider terms and relevant original-study rights continue to apply.

To rebuild with authorized source access, download the pinned JSON locally into `.reference/default_pathways.json`, then run `Rscript scripts/build-database.R`. Never use bundled mseapca `pathway` or `fasting_mseapca` pathways as a fallback. No live external identifier resolution or AI search is performed.

## Immune cell differential profiles

583 UP/DOWN sets from 439 contrasts are added from the filtered web snapshot:
`AI/apps/mseapca-db-web-no-kegg/seed_data/catalog.json.gz`. Source statistics:
`AI/apps/immune-cell-metabolomics-web/catalog-data/immune-search/all-feature-changes.sqlite.gz`.
The manifest records both input hashes and selection thresholds (Welch status=ok,
BH FDR <= 0.05, fold change >= 1.5). The source index contains 96 studies and 2,554
contrasts from Metabolomics Workbench and MetaboLights; only eligible contrasts
produce sets. Original study URLs and comparison/sample metadata are retained in
descriptions. Existing 4,741 base sets are preserved, giving 5,324 sets/nine sources.
Source feature names are used without inferred IDs or species. Independent source
and original-study terms apply; this addition grants no new redistribution rights.
Rebuilding the eight-source base removes immune sets until the Python importer
is run again. This snapshot does not contain original quantitative matrices.

## integMET DiffProf update

Release 1.0.2 publishes 2,136 DiffProf IDs. The prior snapshot already contained
433 of them alongside 499 legacy iDMET sets. This update appends 1,183 new sets
from the [official DiffProf API](https://integmet.org/api/diffprof) and keeps the
existing records. The catalog now contains 6,507 sets in total.

The API exposes a `topHits` list. For 542 added profiles it yields fewer usable
members than the reported significant-feature count. Another 520 profile IDs
have no usable public hit and are omitted. Study and metabolite labels come
from the official exports. The manifest records export URLs and SHA-256 hashes.

To reproduce the update from the original catalog, download the three exports
listed in `data/manifest.json`, then run:

```sh
python scripts/import-integmet.py --profiles diffprof.json --studies studies.json --metabolites metabolites.json --release 1.0.2 data
```
