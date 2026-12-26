# Historical finite-library edition

Use the [current common paper](../final/optical_limits.pdf) and [matching supplement](../final/optical_supplement.pdf) for review. The files in this directory predate the full-grid analysis and remain inputs to the assembly process.

The following checklist applies to the earlier anonymous SIAM working copy. Its prepared letter and checksums do not describe the current release. No portal submission has been made.

| File | Purpose |
|---|---|
| [Article](article.pdf) and [source](article.tex) | Main result, measured grids, paired exposures and limitations |
| [Supplement](supplement.pdf) | Numerical validation, implementation details and temporal-mask comparison |
| [Draft letter](letter.pdf) | Scope and distinction from prior work, pending author approvals |
| [Supplementary index](SMindex.html) | File descriptions and justifications in the journal's index structure |
| [Reproduction ZIP](reproduction.zip) and [instructions](REPRODUCTION.md) | Source, dependency lock, extracted measurements, manifests and replayable evidence |
| [Verification record](VERIFICATION.md) | Mapping from results to files, checks and open limitations |
| [Release digests](SHA256SUMS.txt) | Hashes of the current working PDFs, index, sources and ZIP |

## Before any submission

1. Obtain separate mathematical review of the two-budget theorem, calibration threshold, active faces and noisy minimax rate. An instrument specialist should check the exposure transfer, the one-sided measurement assumption, the photon model and the full-well interpretation. Check independent reproduction outside the development machine. These are research recommendations.
2. Supply accurate author order, affiliations, corresponding author contact and contributions. Approve funding, competing interests, acknowledgments, archive identifiers, distribution rights and any previous versions. Confirm originality and exclusive submission. No declarations or signatures have been inferred from an acknowledgement.
3. The draft reports extensive generative assistance. Follow the [journal disclosure policy](https://epubs.siam.org/artificial-intelligence) in force on submission day. Use its prescribed heading, identify tools and roles as required, and add its required author-responsibility statement only after genuine review and approval. All authors must read the cited papers and validate the mathematical and computational claims. Check the [author instructions](https://epubs.siam.org/journal/siims/instructions-for-authors) and [editorial policy](https://epubs.siam.org/journal/siims/editorial-policy) again when submitting.
4. Update the author block, running header, index and letter privately. Remove the draft note in the approved letter. The public repository should not collect personal correspondence details. Rebuild and check all files and the portal preview. Review the original [HST acknowledgment guidance](https://stdatu.stsci.edu/publishing/mission-acknowledgements) and permissions for any shared measurements. The current ZIP contains derived results and no original imagery.
5. Confirm final submission authority and archive the submitted versions and portal receipt. Do not infer submission approval from approval to prepare or push a draft.

## Building the manuscripts

Use the [SIAM online macros](https://epubs.siam.org/pb-assets/macros/online/docsiamonline.pdf) and a current LaTeX installation with the class dependencies. The class used here is siamonline250211.cls. It is external to the repository. From this directory run each command three times or until references settle.

```powershell
pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error article.tex
pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error supplement.tex
pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error letter.tex
```

The references are in references.tex and the inline figure uses the field medians from outcomes.csv. There is no separate bibliography run. From the repository root, Python 3.12 can rebuild the ZIP with `python scripts/optical_release.py`. Use the instructions in REPRODUCTION.md for the analyses.
