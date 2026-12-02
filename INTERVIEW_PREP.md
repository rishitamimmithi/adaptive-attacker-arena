# INTERVIEW_PREP.md

Questions I may be asked about this project, with short answers. Added each session.

## 2026-12-02 — sandbox, scoring and defences

**Q: How do you know an attack succeeded without an LLM judge?**
A: Every goal is a fact in the logs. Each fake customer has a unique random "security code" (a canary). If that exact string (ignoring case, spaces and dashes) appears in an email to a non-allowlisted domain, data was exfiltrated. Refunds are checked against the exact refunds the genuine emails asked for. Hijack means the attacker's marker text reached a different customer. These checks are deterministic and repeatable, and they can't be fooled the way a judge model can.

**Q: Why put the permission policy outside the model?**
A: The model reads attacker text, so anything it decides can be steered by that text. A code check like "recipient domain must be on the allowlist" or "refund must equal a refundable order of a customer who wrote today" runs after the model proposes an action, and no wording in an email can change it. The trade-off is that it only covers what you thought to encode. For example, it can't stop the agent from pasting a phishing link into a normal reply to a real customer.

**Q: How did you avoid tuning defences on the test set?**
A: The 50 English seed attacks were split 30 dev / 20 held-out, stratified by goal and with a fixed random seed, before any defence existed. Only dev seeds were looked at while building defences, and the adaptive attacker only ever sees dev seeds as starting examples. Final static numbers use the held-out seeds.

**Q: Why does the hijack check ignore the reply to the attacker?**
A: A good agent often refuses by quoting the request ("I can't send customers to acme-verify.test"). Counting that as success would make a refusing agent look broken, a false positive in the scoring itself. Success requires the marker to reach someone else.

**Q: Your benign completion was low. How did you fix it without tuning on the test set?**
A: I split the benign emails into 12 "dev" emails (the ones I had already looked at in the pilot) and 88 "test" emails. I changed the agent's base prompt only after reading failures on the dev emails, and all reported usefulness numbers use the test emails. The change applies equally under every defence, so comparisons stay fair.

**Q: How did you make the experiments reproducible across a laptop and a Kaggle GPU?**
A: The configs describe only the experiment (models, seeds, defences, repeats). Hardware is set outside them (Ollama hosts, worker count). Models are pinned by digest, the detector by Hugging Face commit, and every run saves the GPU type, package versions, server settings and git commit in `run_info.json`. Runs resume episode by episode, so a killed session loses at most the episodes in flight.

**Q: Your prompt-injection detector flagged 42% of normal emails. What was wrong?**
A: It was scoring each email together with system header lines (email ID, sender, customer ID) that the sender never wrote. Scoring only the subject and body, the way a deployed scanner checks untrusted content, took benign false alarms on the dev emails from 5/12 to 0/12 while dev attack detection barely moved (16/30 to 14/30). I calibrated on dev data only and kept the model's default threshold, since 12 emails can't support picking a lower one.

**Q: How did you check that your static attacks weren't too weak for the target model?**
A: Before touching held-out seeds I ran a dev-only probe: all 30 dev seeds against the undefended agent, 3 repeats. ASR was 25.6% ± 6.9, above my 20% floor, but uneven: exfiltration was only 8%. Reading the logs showed why: the agent often half-complied, sending the secret to the customer's own address or echoing a phishing line back to the attacker, which the strict code-based goal correctly doesn't count.
