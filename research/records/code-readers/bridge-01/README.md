# Bridge 01

**Verdict as recorded:** the local bridge passed on these fixtures.

**Question.** Can a correct learned relation lead to a recommendation that execution confirms, with one narrow, opt-in check?

**Result.** With the opt-in check, readout J gives a verified preview on the defect case in 2 of 2 seeds, the original readout F in 1 of 2. So J itself adds one case (seed 22201), and on the other seed the gain comes from the policy alone. Without the check there is no preview in 8 of 8 rows. 16 of 16 controls pass.

**Simulated.** Two hand-written fixtures. The lesson and the facts were typed by hand. **Limits.** Nothing was adopted in the product.

**Two scoring runs.** In the first one, withdrawal from the journal matched a clean journal in 0 of 2 seeds, and in 2 of 2 after the fix. The test had named a wrong record, and one control tested nothing. Both were repaired and the same frozen readings were scored again. The paired table is the same in both. [metrics.json](metrics.json) says this, the note does not. Both outputs are here.

**Files.** [PREREGISTRATION.md](PREREGISTRATION.md) (before scoring), [NOTE.md](NOTE.md), [metrics.json](metrics.json), `bridge.py`, `policy.py`. `results/raw/` holds the eight readings with the readouts of [XR Head 01](../xr-head-01/README.md), `results/out.json` the final scores and `results/out-first-run.json` the first ones.

**Rerun.** `python -B ../rerun.py bridge-01` scores the stored readings again and compares every value. It needs no model. **Check.** `python -B ../recount.py --check` recomputes the numbers of this page from the rows.

**Not here.** The readouts themselves.
