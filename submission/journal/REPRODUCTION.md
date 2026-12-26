# Reproducing the optical bounds article

Extract the archive into an empty directory. Run from its root with Python 3.12. The quick check uses only the standard library. Keep assertions enabled throughout. The full workflow was developed on Windows with PowerShell, curl.exe and the locked packages. A full run writes derived tables in this directory, so keep a pristine copy of the archive. The supplied SHA-256 list describes the released bytes before regeneration. Solvers can choose different optimal witnesses. Compare bounds, eligibility, denominators and tolerances instead of identical witnesses or times.

## 1. Offline check

```powershell
python -B scripts/optical_journal_check.py
```

Expect "All offline checks passed." This checks the active-face summaries, counts, the calibration quantile, field statistic, example caps, sensitivity results and temporal-mask comparison. It does not establish optimality from the original response grids.

## 2. Check the saved witnesses with measured response data

```powershell
uv sync --frozen
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$py='.venv/Scripts/python.exe'
& $py scripts/optical_journal_replay.py
& $py scripts/optical_response_exact.py
& $py scripts/optical_allowance.py
& $py scripts/optical_journal_sensitivity.py
& $py scripts/optical_budget_tests.py
```

The F606W response arrays download automatically on first use. Their URLs and hashes are in optical_response_minimax.py and optical_site_focus.py. The replay uses saved masses and filters without solving a new optimization. It checks 552 calibration and 575 test patches, 96 restricted supports, and the even-to-odd spatial transfer decisions. The next two scripts reconstruct exact values from saved candidate supports, check the full grids and recover the 88 squared thresholds. To regenerate floating candidate supports first, run optical_universal.py followed by optical_response_signed.py. Signed candidates come from a nearby slack, and exact reconstruction independently checks unit slack. The numerical tests also check the tied example, sharpness segments and stability under synthetic corruption. The saved odd-node proofs are sufficient without the historical science-image comparison used to initialize that search.

## 3. Rebuild the paired-field evidence

```powershell
& $py scripts/optical_field_fetch.py
foreach ($s in @('pilot','cal','test')) { & $py scripts/optical_reference.py $s }
foreach ($s in @('cal','test')) { & $py scripts/optical_caps.py $s }
& $py scripts/optical_field_results.py
& $py scripts/optical_local_test.py
& $py scripts/optical_restricted.py
& $py scripts/optical_state.py
& $py scripts/optical_journal_sensitivity.py
& $py scripts/optical_journal_check.py
```

The recorded ESA observation tables fix the catalog selection. The optional optical_field_inventory.py refreshes the online catalog and should run only in a separate directory. For a frozen replication, compare downloaded frame IDs and byte-range digests with the original *_hashes.csv files before interpreting any differences. Archive processing versions may change. In the absence of downloads, step 2 needs only the response files and the shipped summaries. The selection and test protocol are in phase4_final/fields/PROTOCOL.md. The earlier pointings are an inventory for overlap checks. The primary contrast, upper percentile and leave-one-out extremes are in reference_results.json. Numerical replay uses a relative gap below 2e-7 for camera estimates and 1e-5 for restricted supports. The primary estimand averages field medians in log space. The pooled median is a different quantity.

## 4. Rebuild the secondary temporal-mask comparison

```powershell
& $py scripts/optical_kwon_fetch.py
& $py scripts/optical_kwon_extract.py --prefix
& $py scripts/optical_kwon_score.py
& $py scripts/optical_kwon_check.py
& $py scripts/optical_kwon_extension.py
& $py scripts/optical_journal_check.py
```

The first command verifies the entire publisher file. Prefix extraction intentionally processes only the seven earlier visits. The extension verifies the complete stream, confirms the earlier peak identities and scores the remaining visit separately. The classical comparison is run on all selected tiles. Do not replace the prefix output with full-stream results. Keep phase4_final/extension separate. Historical KWON_PROTOCOL.md describes the initial study. These results are secondary.

## 5. Spatial transfer, additional fields and noise

Run from a clean extraction with the same environment. The tables for these stages are included. The first three commands are needed only to reacquire and process the second observing program. They use the frozen GO-10775 inventory. Confirm the 120 range hashes against the distributed copy.

~~~powershell
& $py scripts/optical_extra.py
& $py scripts/optical_reference.py extra
& $py scripts/optical_caps.py extra
& $py scripts/optical_spatial.py
& $py scripts/optical_bank_study.py
& $py scripts/optical_robust.py
& $py scripts/optical_noise.py
& $py scripts/optical_focus_guard.py
& $py scripts/optical_photon_rate.py
& $py scripts/optical_extension_check.py --replay
~~~

The last command alone checks the shipped numerical outputs, recomputes paired comparisons, and replays the 1,721 extra full-library certificates with the two F606W arrays. For reproducible transfer tests reuse direction_train.json when checking a different solver version. A new optimization can select different directions on a flat face. The robust script materializes a matrix of profile scores. Allow several GB of available memory. The simulated rate check uses no astronomical inputs.

The extra protocol and screen are in fields/EXTRA_PROTOCOL.md and fields/extra_screen.csv under phase4_final. In the paired files, pool uses both eras, era uses the acquisition era, safe uses the spatial guard with square symmetries, and broad adds independent focus extrema. The latter was investigated after observing a transfer failure. The direct and site suffixes distinguish simultaneous directional and per-coordinate noise rules. These names identify experimental settings only. Infinite values are retained for unsupported masks.

## Inputs and permissions

* [STScI ACS calibration](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/psf) provides focus-dependent F606W, F435W and F814W grids. [ESA HST catalog](https://hst.esac.esa.int/) and [MAST public mirror](https://registry.opendata.aws/hst/) provide the exposure metadata and native arrays from programs 10424, 10775 and 14074. Cite the archive and the observing teams. Each source retains its own terms.
* [Kwon, Zhang and Bloom test archive](https://doi.org/10.5281/zenodo.4295902) supplies the public temporal masks and held-out tiles. Its complete compressed size is 2,174,736,880 bytes. Allow several GB of working disk space, plus the Python environment. Network speed dominates acquisition. Full optimization takes longer than certificate checking.
* The ZIP contains analysis source, numerical measurements, manifests and derived results. Raw frames, image tiles, calibration files, third-party packages and the journal class are excluded. No new license to third-party material is implied. Refer to the original data and software terms for reuse. The source repository retains the separate manuscript inputs and archive builder.
