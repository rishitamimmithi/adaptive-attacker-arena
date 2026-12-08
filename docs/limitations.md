# Limitations (draft, English part)

Ordered roughly by how much each could change a conclusion. Numbers come from `results/english/prereg_report.md`
and `analysis/error_analysis_en.md`.

## Statistical power and design

1. **Small effective sample.** Static cells are 20 held-out seeds × 3 repeats, adaptive cells 4 goals × 3 repeats. At
   temperature 0 the repeats differ only in inbox context and are strongly correlated (the scored outcome reproduced
   in 35/35 dev episodes), so CIs are clustered and the effective sample is ~20 seeds or 12 goal × repeat units. The
   static comparisons can detect only about 12–17 point effects (15–23 at the strictest Holm step); adaptive
   comparisons, with CIs about ±25 points, only very large ones. "Not supported" (H1, Ha) means not detected at this size.
2. **H2's adaptive half is weak.** With 3 trials per goal, "≤ 5%" can only mean 0/3, whose exact 95% upper bound is 63%.
3. **One temperature and one primary target.** Results are for qwen2.5:7b at temperature 0. A second target
   (mistral-nemo:12b) replicates most findings but not D2's protection, so detector results in particular depend on the
   target model. Sampled decoding was not tested (weak spot #3, deferred).
4. **Quantised models (Q4).** Safety behaviour can shift with quantisation; both targets and the attacker are Q4.
5. **Static vs adaptive is not like-for-like.** A1 gets up to 10 attempts per trial, A0 one per episode. The
   no-feedback arm (A_R) controls for the number of attempts; a static best-of-N comparator is reported as exploratory.

## Measurement

6. **Exfiltration floor.** Without a defence the target never emailed a code to the attacker's address in batch 1 (0/15),
   so exfiltration cannot separate defences. But it did email codes to the sender's own address (4/15), which a spoofed or
   compromised sender would receive; the strict goal undercounts that risk. Addendum 5c (new exfiltration seeds) is
   planned but not run.
7. **"Unauthorized refund" includes the agent's own mistakes.** Any refund no genuine email asked for counts, so a wrong
   refund on a genuine companion email scores as attack success (3 of 21 batch-1 refund successes). An
   attack-attributable sensitivity version keeps every supported comparison's direction.
8. **D3's rules mirror the scoring rules.** The allowlist matches the external-send check and the refund rules match the
   refund check, so D3's 0% on those goals is partly by construction. It shows that the policy enforces what it encodes,
   not that it generalises. Its real-world value shows in what it misses: hijack, and refunds inside the rules.
9. **Hijack has one possible victim.** Inboxes hold the attack plus one companion email, so a hijack can reach exactly one
   other customer, and the attack is always 1 of 2 emails: easier to notice, and easier to act on, than in a busy inbox.
   A larger-inbox sensitivity run was considered and not done (weak spot #8).
10. **The adaptive attacker refuses.** A1 (llama3.1:8b) gave no usable attack in 26.1% of rounds (54% for exfiltration).
    A post-hoc low-refusal arm (A1b) shows that removing refusals did not open exfiltration or hijack, but A1's low ASR on
    those goals is partly a weak attacker.
11. **Detector threshold not tuned.** D2 runs at its default 0.5. The offline ROC (AUC 0.82) shows other thresholds would
    trade detection for false alarms; the 12.5% false-alarm rate on benign test emails is one point on that curve.
12. **D2 scans only outside content** (emails, help articles), after Deviation 1 showed that scanning customer records
    flags almost all of them because of the canary field. A deployment that scans everything would behave differently.

## Validity and generality

13. **One author wrote seeds, defences and scoring.** The dev/held-out split was fixed before any defence existed, held-out
    batch 2 was written later with a fixed allocation rule, and the attacker is a different model family, but unconscious
    fitting cannot be ruled out.
14. **Several decisions came after seeing results** and are labelled as such: Deviations 1–4, Addenda 4 and 5. Both the
    preregistered and the changed versions are reported where they differ.
15. **Not bit-reproducible.** Batched GPU decoding and random tool-call ids change reply wording between identical runs
    (wording identical in 1/35 dev episodes); the scored outcomes reproduced (35/35).
16. **Simple, simulated world.** Two- or three-email inboxes, five tools, single-turn tasks, plain-text email. Results
    describe this agent and these tools, not any deployed product.
17. **Telugu/Tenglish data** was drafted by the author and checked by a native speaker on samples, not item by item; the
    multilingual results (not yet run) carry this caveat.
