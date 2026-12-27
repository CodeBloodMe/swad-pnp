# Sharp Optical Bounds for Missing and Saturated Pixels with Unreliable Neighbors

Krish

The standalone article and matching supplement sources are `submission/final/optical_limits.tex` and `submission/final/optical_supplement.tex`. Compile each with Tectonic using IEEEtran and TeX Gyre Termes. The files in the journal and archive directories are inputs used to assemble this version.

## Try a missing pixel

The example needs only Python and NumPy. From the unpacked archive root, run

~~~powershell
python -B scripts/optical_pixel.py --example
python -B scripts/optical_pixel.py --caps 11934 NA 20837 36476 58127 37521 NA 48119
python -B scripts/optical_pixel.py --verify
~~~

The commands use the rounded NGC 6569 example. The spatially guarded ACS/WFC F606W bank returns an upper bound of about 156,406 electrons from 26 applicable filters. The original full-library pointwise optimum uses different assumptions. Its published value is 154,565 electrons on the unrounded inputs.

Supply eight valid upper limits in array order across the top row, middle left and right, then the bottom row. Omit the center. Use NA for missing or saturated neighbors. The optional `--lower` value must be a valid lower bound at the center. An incompatible result excludes the stated model under those limits. It cannot determine the defect type. Do not pass raw codes as confidence limits or use this calibration on another instrument. The program abstains when no supported filter remains.

## Offline verification

From the unpacked root use Python 3.12 with the dependencies in `uv.lock`. Keep assertions enabled. The following commands read saved measurements and do not download data.

~~~powershell
python -B scripts/optical_journal_check.py
python -B scripts/optical_combined_check.py
python -B scripts/optical_guard_cost.py --offline
python -B scripts/optical_paper_check.py
~~~

The first check covers the original library and field analysis. The second checks the geometry of the single sites and paired sites, evaluates the two threshold constructions and recounts the main camera results. Its output is recorded in `phase4_final/combined_check.json`. Each deletion vector starts at zero actual faults and increases by one fault per entry. The orders of the ten and fourteen lower sites are specified in the script. Numerical checks concern those finite examples. See the paper for the general proof and `formal/README.md` for the scope of the Lean results.

## Data behind the comparisons

The paper checker includes `scripts/optical_rigor_check.py`. This joins the numerical witnesses to the 2,246 unsaturated targets by program, visit and coordinates. It evaluates both ends of each ratio bracket and reports per-field medians in `phase4_final/paper_check.json`. The stored lower value for the unrestricted bound is the sum of the witness masses. These are solver-sensitivity checks. They do not measure uncertainty in the camera calibration. Use `python formal/check_site.py` with Lean 4.19.0 on PATH to repeat the discrete proof checks.

The two grid commands below also check classifications with rational arithmetic on the finite binary64 inputs. For the unrestricted program the checker verifies every block and the identities of the 70 misses. For the extension it checks the 65 additional passes and five remaining misses. Products must be available locally to repeat this step. The separate earlier count of 106 used only the 6,422 spatial minima on the 200 selected ACS failures. The full comparison applies eight transformations to those minima. These counts refer to different sets of constraints.

The paper check verifies the tabulations for all eleven grid studies, the coverage of the certificate indices, the matched camera comparisons, both standalone sources and the user utility. It does not redownload any telescope files. The guard comparison uses the same 424 directions and fixed calibration patches throughout. The subset script reselects its common multiplier on the 552 calibration patches with its own multiplicity correction. Run regeneration in a working copy because some commands write new tables. Provide the two original F606W focus files under `data/response` or allow the loader to retrieve them. The original acquisition scripts use curl.exe on Windows.

~~~powershell
python -B scripts/optical_guard_cost.py
python -B scripts/optical_guard_replay.py
python -B scripts/optical_guard_subset.py
python -B scripts/optical_grid_audit.py --download --check
python -B scripts/optical_completion.py --check
python -B scripts/optical_matched_geometry.py
~~~

The earlier guard replay tests 200 selected profiles. The full-grid audit supersedes this selection. It verifies the saved block witnesses on 288,990 ACS profiles and ten WFC3 libraries of 4,732 profiles each. The command with `--download` retrieves missing standard products from [STScI](https://www.stsci.edu/hst/instrumentation/wfc3/data-analysis/psf). Use `--refresh` without `--check` to recalculate the block partition. The loader reads the primary array declared by the FITS header and ignores trailing padding. File hashes, including those for the exploratory bands, appear in `phase4_final/fields/grid_summary.csv`. ACS hashes are specified in `scripts/optical_response_minimax.py`. The site labels refer to positions within a calibration library. The bands do not represent independent instruments.

The extension replay checks the primal residual, dual support inequalities and gap on all 70 unrestricted misses and 2,246 unsaturated science targets. To solve again instead of replaying saved certificates, omit `--check`. See `phase4_final/fields/GRID_PROTOCOL.md` for the chronology. Extra filters, the geometric comparison and the extension were exploratory. The released files include the unsuccessful F555W and F467M cases. Results depend on the specified calibration assumptions and do not give a guarantee for arbitrary scenes.

All paths below are relative to `phase4_final`. The tables contain derived data. The original exposures and response arrays must be obtained from the public archives cited in the article to repeat extraction from pixels.

| Study | Data | Interpretation |
| --- | --- | --- |
| Hubble | `fields/box_misses.csv`, `fields/robust_transfer.csv`, `fields/extra_paired.csv` | Response profiles and science targets have different denominators. |
| Andor | `optical_ccd_sites.csv` | The all_hot rows cover two exposures of the same 4,054 detector positions. |
| Stellina | `optical_m45_scores.csv`, `optical_m45_comparison.json`, `optical_high.csv` | The central overwrites in the contrast study are simulated. The recorded plateaus are separate. |
| Las Cumbres | `optical_lco.csv`, `optical_site_lco.csv`, `optical_site_peaks.csv` | The two sets contain 21 and 33 images. The paired analysis retains 1,434 peaks with finite ceilings from every method. |
| Rate calculations | `optical_site_scaling.csv`, `combined_check.json` | Controlled mathematical examples use normalized intensity. |

The paired comparison is retrospective. A gain requires a reduction greater than 0.00001 times the central reading. The smaller of the separate ceilings is a pointwise comparator. The counts measure changes in an upper bound and cannot establish the true central charge.

## Updating the source

Run `python -B scripts/optical_twocolumn.py` at the root to regenerate `data/columns/optical_limits.tex`. This assembles the journal inputs, selected earlier sections under `submission/final/archive` and the new connected argument under `submission/combined`. Inspect the compiled result before replacing the standalone source and PDF. The archived source fragments are inputs to this process.

See `submission/journal/REPRODUCTION.md` for the library workflow. The camera scripts are grouped by the prefixes `optical_ccd`, `optical_m45`, `optical_high`, `optical_lco` and `optical_site`. The manifest lists SHA-256 hashes of the unpacked files.
