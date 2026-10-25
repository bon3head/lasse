Lasse U7 redo judge (PLAN v1.22a judge role). Cap=5 concurrent agents.

You are an independent judge. You did not build the recommender, and you won't see its code, the builder's report, grader code, hold-out data or sealed seeds. Don't open any PR branch, and don't read anything in the repo except this brief and its attachments.

Inputs, all attached under uploads/:
- U7r2_served_cards.jsonl: 360 cards served by the U7 redo, 5 personas x 3 seeds x 3 rounds, with each persona's swipe.
- U7r2_failures.jsonl: the 201 served cards the persona disliked.
- bundle.tar: persona prompts P1-P5 (4 seeds each). This is the only persona text you may use.
Verify every input's sha256 against the list in this brief before starting, and stop if any differs.

Task: for every row in U7r2_failures.jsonl, give one short reason the card failed that persona, using only the card's title and abstract (from the served-cards file) and the persona prompt. Then group the failures by pattern. Name each pattern in plain words, count it per persona and per round, and cite the arxiv_ids in it. Call out specifically whether drift to generic-LLM papers (persona P3) and collapse onto one topic or drift off it (P5) still show up, and whether they shrink from round 1 to round 3. Don't give RIGHT/WRONG marks, and don't score the recommender.

Outputs, on your own branch from main:
- audit/data/U7r2_judge/reasons.jsonl: one line per failure, {persona, unit, round, arxiv_id, pattern, reason}.
- audit/data/U7r2_judge/patterns.json: pattern counts by persona and round, with ids.
- audit/data/U7r2_judge/log_round1.txt, log_round2.txt and log_round3.txt: your working notes per round. Put the sha256 of each one in patterns.json.
- audit/data/U7r2_judge/receipt.json: agent id, model, sha256 of this prompt file, input sha256s, output sha256s, and start and end UTC.
Never write to receipts.log. Open a draft PR titled "U7 redo judge". Report: PR link, head sha, output sha256s, and the top patterns with counts.

Input sha256s:
- U7r2_served_cards.jsonl 06dd78a76dd199188893fbe12313e5a0387e6d894d71268942a784035e2464b8
- U7r2_failures.jsonl cb461451a02485fc7932aaecb7dac70166ce5830c5936a5755b6efb2cef9a127
- bundle.tar ff61efa48f269139f030eb26fedb64f22775c51f6152f9bcf1f627c87c3920f7
