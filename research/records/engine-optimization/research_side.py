"""The later research code behind the packaged readers' read call. Used by the `research` arm.

Same loading and input steps as <LOCAL>/agent-a/dump_side.py, which compared 10 of 10 cases."""
from pathlib import Path

REVISION = Path("<ERGT_STUDY>")


class ResearchReader:
    def __init__(self, task, checkpoint):
        import torch
        from common import A3, sha
        self.a3 = task == A3
        run = REVISION / ("revision/results/p2_kernel_swap/kernel_identity/seed_21101" if self.a3
                          else "natural_text_nt3/results/final/ergt_identity/seed_21101")
        if sha((run / "checkpoint.pt").read_bytes()) != sha(Path(checkpoint).read_bytes()):
            raise SystemExit("the research run and the served checkpoint differ")
        if self.a3:
            from revision.common import a3_eval
            self.model, self.tokenizer, *_ = a3_eval.load_model(run)
        else:
            from ergt_text.evaluate import load_run
            self.model, self.vocabulary, self.rules = load_run(run, torch.device("cpu"))

    def read(self, *args):
        return self._a3(*args) if self.a3 else self._nt3(*args)

    def _a3(self, text):
        import torch
        from ergt_reviewer.matched_data import collate_matched_topology_examples
        from review_controls.a3_decision_rules import decide_both
        from review_controls.a3_training_input import convert_row
        from review_controls.prototype_benchmark import parse_raw, solve
        row = dict(pair_id="p", split="example", raw_text=text, answer_id=solve(*parse_raw(text)), bypass=False,
                   group_id="g", family="f", scenario="s", hops=4)
        with torch.inference_mode():
            out = self.model(**collate_matched_topology_examples([convert_row(row)], self.tokenizer).model_inputs())
            decided = decide_both(out, self.model.config)
        answer = ("candidate_a", "candidate_b", "abstain")[decided.path_consistent[0]]
        return {"decision": {"answer": answer, "candidate_costs": list(decided.path_candidate_valid_action[0])}}

    def _nt3(self, text, genders, query, story_id):
        import torch
        from ergt_text import data, kinship
        names, tokens, positions, entities = tuple(genders), [], [], []
        for raw in data.TOKEN_PATTERN.findall(text):
            if raw.startswith("["):
                positions.append(len(tokens))
                entities.append(names.index(raw[1:-1]))
            tokens.append(raw if raw.startswith("[") else raw.lower())
        story = data.Story(story_id=story_id, hops=0, tokens=tuple(tokens), names=names, genders=tuple(genders.values()),
                           mention_positions=tuple(positions), mention_entities=tuple(entities), edges=(),
                           query=(names.index(query[0]), names.index(query[1])), target=kinship.WORDS[0])
        with torch.inference_mode():
            out = self.model(data.collate([story], self.vocabulary))
        size = len(names)
        table = out["pair_logits"][0, :size, :size].argmax(-1)
        edges = [(a, b, kinship.WORDS[int(table[a, b]) - 1]) for a in range(size) for b in range(size)
                 if a != b and table[a, b] > 0]
        solved = kinship.solve(edges, *story.query, self.rules)
        return {"decision": {k: solved[k] for k in ("answer", "status", "cost")}}
