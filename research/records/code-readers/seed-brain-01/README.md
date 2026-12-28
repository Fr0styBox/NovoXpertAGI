# Seed Brain 01 (clean summary)

**Verdict as recorded:** the reader does not yet turn this teacher code into usable knowledge.

This page is a summary written for publication. The original note, protocol and metrics also describe material held back for a blind human review and are not published.

**Question.** What does the frozen reader produce on code written by a teacher model, taken from a public corpus?

**Result.** Twelve rows were frozen before inference. Four gave no output, six gave spans without a relation, one gave an unverified event, one gave a relation that breaks the reader's own type rule. That makes two relations and 0 admitted events. A second reader also gave relations on 2 of 12 rows. The storage test (restart, repeated append, withdrawal, rebuild) passed on the two events.

**Why.** An ordinary parser finds the exact form the reader was trained on in 1 of 3,578 rows of the frame. A wider pattern, a membership test in a loop that also updates the same container, appears in 1,189.

**Source of the rows.** nvidia/OpenCodeInstruct, first shard, CC BY 4.0 on its card. No row is included here, none was executed and none was used for training.

**Limits.** Twelve rows from one keyword family. No reviewed labels exist, so no accuracy is given. After the predictions, the 12 sampled functions were shown in the coordinating session, against the data plan. They count as exposed.

**Rerun.** Not possible from here.
