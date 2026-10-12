# U2B3_PERSONAS — U2b.3 persona specs (5 personas)

- Plan: audit/phase1/PLAN.md v1.19, sha256 e2ad59cf21d978ed94e33a8d09f3942f123ad0e3c51a359051b6f2a4dc4ea0b0 (matches e2ad59cf)
- Written: Mon Oct 12, 2026 06:59 PM ET
- **Specced by Research Arbiter, not builder.** No builder code, B-files or recommender source were read.
- Count: 5, fixed by PLAN v1.15. PLAN U2b.3 (line 32) requires: personas "research-backed" and "grounded in real papers"; every judgment cites a real arXiv ID; specs written and hashed before any run. PLAN gives no seed size, no file path and no hard-negative rule. Seed size 6 + 2 near-misses is the Arbiter's choice.
- Every ID below was fetched live from https://arxiv.org/abs/<id> this session; the title is the exact <title> text. 40 verified, 0 dropped.
- Separability: the 5 seed sets are disjoint, and each near-miss is an adjacent-topic paper that the persona's skip rule rejects. Near-misses are the Arbiter's addition (not required by the plan).
- Rule (PLAN line 42): the implementation must not reference these IDs or persona names. Any grep hit fails the unit.

## P1 — Reasoning-RL researcher
Interest: LLM reasoning: chain-of-thought, process supervision, RL for reasoning, search over thoughts. Saves papers that improve multi-step reasoning or train it with RL/verifiers. Skips general LM scaling and fine-tuning tricks.

| role | arXiv ID | exact title (live) |
|---|---|---|
| seed | 2501.12948 | DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning |
| seed | 2305.20050 | Let's Verify Step by Step |
| seed | 2201.11903 | Chain-of-Thought Prompting Elicits Reasoning in Large Language Models |
| seed | 2203.11171 | Self-Consistency Improves Chain of Thought Reasoning in Language Models |
| seed | 2402.03300 | DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models |
| seed | 2305.10601 | Tree of Thoughts: Deliberate Problem Solving with Large Language Models |
| near-miss (expect skip) | 2005.14165 | Language Models are Few-Shot Learners |
| near-miss (expect skip) | 2106.09685 | LoRA: Low-Rank Adaptation of Large Language Models |

## P2 — Efficient-systems engineer
Interest: Fast and memory-efficient training/inference: attention kernels, serving, state-space alternatives, decoding speedups. Saves papers with wall-clock or memory gains. Skips architecture/theory papers with no efficiency result.

| role | arXiv ID | exact title (live) |
|---|---|---|
| seed | 2205.14135 | FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness |
| seed | 2307.08691 | FlashAttention-2: Faster Attention with Better Parallelism and Work Partitioning |
| seed | 2407.08608 | FlashAttention-3: Fast and Accurate Attention with Asynchrony and Low-precision |
| seed | 2312.00752 | Mamba: Linear-Time Sequence Modeling with Selective State Spaces |
| seed | 2309.06180 | Efficient Memory Management for Large Language Model Serving with PagedAttention |
| seed | 2211.17192 | Fast Inference from Transformers via Speculative Decoding |
| near-miss (expect skip) | 1706.03762 | Attention Is All You Need |
| near-miss (expect skip) | 2001.08361 | Scaling Laws for Neural Language Models |

## P3 — IR / recommender builder
Interest: Retrieval and recommendation: dense/late-interaction retrieval, RAG, sequential recommenders, LLM relevance labeling. Saves papers about ranking items for users or queries. Skips general NLP pretraining.

| role | arXiv ID | exact title (live) |
|---|---|---|
| seed | 2004.12832 | ColBERT: Efficient and Effective Passage Search via Contextualized Late Interaction over BERT |
| seed | 2004.04906 | Dense Passage Retrieval for Open-Domain Question Answering |
| seed | 2005.11401 | Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks |
| seed | 1708.05031 | Neural Collaborative Filtering |
| seed | 1808.09781 | Self-Attentive Sequential Recommendation |
| seed | 2309.10621 | Large language models can accurately predict searcher preferences |
| near-miss (expect skip) | 1810.04805 | BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding |
| near-miss (expect skip) | 1301.3781 | Efficient Estimation of Word Representations in Vector Space |

## P4 — Code-agent practitioner
Interest: LLM agents that act: SWE benchmarks, agent-computer interfaces, tool use, reflection loops, code-eval. Saves papers about agents doing tasks end to end. Skips code models with no agent or eval loop.

| role | arXiv ID | exact title (live) |
|---|---|---|
| seed | 2310.06770 | SWE-bench: Can Language Models Resolve Real-World GitHub Issues? |
| seed | 2405.15793 | SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering |
| seed | 2107.03374 | Evaluating Large Language Models Trained on Code |
| seed | 2210.03629 | ReAct: Synergizing Reasoning and Acting in Language Models |
| seed | 2302.04761 | Toolformer: Language Models Can Teach Themselves to Use Tools |
| seed | 2303.11366 | Reflexion: Language Agents with Verbal Reinforcement Learning |
| near-miss (expect skip) | 2308.12950 | Code Llama: Open Foundation Models for Code |
| near-miss (expect skip) | 2203.13474 | CodeGen: An Open Large Language Model for Code with Multi-Turn Program Synthesis |

## P5 — Vision representation learner
Interest: Visual/multimodal representation learning: contrastive and masked self-supervision, ViTs, image-text alignment, representation convergence. Saves papers about learned features. Skips generative image synthesis.

| role | arXiv ID | exact title (live) |
|---|---|---|
| seed | 2103.00020 | Learning Transferable Visual Models From Natural Language Supervision |
| seed | 2010.11929 | An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale |
| seed | 2304.07193 | DINOv2: Learning Robust Visual Features without Supervision |
| seed | 2111.06377 | Masked Autoencoders Are Scalable Vision Learners |
| seed | 2002.05709 | A Simple Framework for Contrastive Learning of Visual Representations |
| seed | 2405.07987 | The Platonic Representation Hypothesis |
| near-miss (expect skip) | 2112.10752 | High-Resolution Image Synthesis with Latent Diffusion Models |
| near-miss (expect skip) | 2006.11239 | Denoising Diffusion Probabilistic Models |

## Swipe protocol (per PLAN U2b.3 and lines 41-42)
- Each persona sees cards only (never scores, rankings or source). It is run by a different model/session from the U2 builder.
- For every card: save/skip plus a one-line reason citing the card's arXiv ID.
- Cold start: seeds are the persona's prior saves and are given before the first card. Near-misses are used only for evaluation and are never given to the recommender.
