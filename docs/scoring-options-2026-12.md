# Scoring options for blood_rss item relevance (research notes, 2026-12-23)

Status: COMPLETE (2026-12-23). Raw findings first, then personalization evidence, rerankers/embeddings, local, cost table, ranked shortlist, conflicts. All prices USD; "secondary" = third-party site, not vendor page.
Next: arxiv papers, other decision models, LLM prices, rerankers, local, cost table.

## Raw findings (to be organised)

### OpenRouter Decisions API
- Endpoint: POST https://openrouter.ai/api/v1/decisions (legacy /api/alpha/decisions same body). Body: model, state, questions (+assets, reference_date, provider, session_id...). Question types: noul (yes/no prob), choice, score, box, multi_choice, predicate, extract_*.  https://openrouter.ai/docs/guides/features/decisions
- Rankings (https://openrouter.ai/rankings/decisions, data to Dec 22 2026) weekly requests: Jev 1.13 992M, Jev 1.14 710M, Jev 1.16 303M (new), Decider V1.2 247M, Decider V1.3 free 225M, liquid d1.2 65.8M, Gemini Decision 2 60.6M, Gemini Decision 1 42.6M, liquid d1.3-ultra 37.3M, Microsoft-Decision-1.1 36.8M. Relevance category spend share: Jev 1.13 51%, Jev 1.14 34.5%, pplx Decider 1.2 3.1%, Gemini Decision 1 2.4%, GPT-6-Luna-Decisions 1.7%, Jev 1.16 1.6% ... Usage != quality (page says so).
- GET /api/v1/models?output_modalities=decisions returned a strange list of chat models (Claude/GPT/Gemini) with no pricing when fetched -> filter apparently not applied to my fetch; unreliable.

### Jev (TypeSafe)
- Jev launched 2026-09-15 (OpenRouter 2026-09-18). 1.14.0 released 2026-10-14 (box questions, 262k ctx). 1.16 (jev-1.16.0) released 2026-12-16: first "LTSafe" (support through >=2028-12-16), 262k ctx (64k default hosted), images. jev-latest STILL points to 1.14 per reports.
- Price: $0.042/M input, output free, all versions (typesafe.ai/pricing; OpenRouter jev-1.14 page). 1.16 50% off = $0.021/M through 2026-12-31, then $0.042. US-only endpoint 1.1x.
- Native API: POST https://api.typesafe.ai/v1/systemone, route jev-latest. Closed weights.
- Latency vendor claim 70-500 ms.
- TypeSafe expects to issue 1.13/1.14 deprecation notices ~within a month of 1.16 release.
- Independent: AA Decision Index 2.1: Jev 1.16 73.3 vs pplx-decider v1.3 70.4 (rank 18/37). Jev Decision Index 0.4.1: pplx v1.3 67.67, v1.2 67.98, Jev 1.14 60.24, Flash v1.3 55.14 (via systemonemodels.org - secondary). One small independent test: 1.16 fastest of 6 but 4th in accuracy (secondary).
Sources: https://typesafe.ai/pricing , https://openrouter.ai/typesafe/jev-1.14 , https://openrouter.ai/typesafe/jev-1.16 , https://cloudchangelog.com/models/jev , https://help.typesafe.ai/articles/5187202169-how-much-does-jev-cost

### Perplexity pplx-decider
- v1 27B 2026-10-01; v1.2 (27B) + Flash 4B 2026-10-16; v1.3 + Flash v1.3 2026-11-12 (current). Apache-2.0 open weights on HF. v1.3 on Qwen3.8-27B base; Flash v1.3 4.5B on Qwen3.5-4B.
- Price: v1.3/v1.2 $0.02/M input, Flash $0.01/M, output free. OpenRouter: perplexity/pplx-decider-v1.3:free (free, rate-limited; no paid OR endpoint), perplexity/pplx-decider-v1.2 $0.02. Flash v1.2 sunset 2026-12-28.
- Self-host: v1.3 ~49 GiB; Flash v1.3 ~8.5 GiB (bf16) -> does NOT fit 6 GB unquantized.
Sources: https://openrouter.ai/perplexity/pplx-decider-v1.3:free , https://openrouter.ai/perplexity/pplx-decider-v1.2 , https://systemonemodels.org/models/pplx-decider/

### Kev-4B (Jared Palmer)
- Apache-2.0, LoRA+pointer head on Qwen3.5-4B-Base, implements TypeSafe /v1/systemone API. Kev 1.0 published 2026-09-24; sizes 0.8B/4B/9B. Also on OpenRouter jaredpalmer/kev-4b. bf16 ~8.4 GB.
Sources: https://huggingface.co/jaredpalmer/kev-4b , https://github.com/jaredpalmer/kev , https://openrouter.ai/jaredpalmer/kev-4b

### Instinct-Reranker (arXiv 2612.00868, Xue/Zhang/Hu, v1 2026-12-01, v3 2026-12-22)
- 0.8B/2B/4B, pointwise P(yes) under task instruction, stable score scale; 4B beats open rerankers on 6 decision targets, matches/beats frontier decision models on some. Weights on HF.

### Papers (read)
- 2609.40241 Lyu & Xia, "Decision-Oriented Recommendation Reranking" (v1 2026-09-30, v2 2026-10-12). Amazon Reviews 2023 (Movies/Games/Books), K=20..200, NDCG@10. K=20: Jev 0.293/0.360/0.406; GPT-6-Sol listwise 0.307/0.380/0.444 (best in all 12); OpenAI Decisions (GPT-6-Luna) 0.262/0.331/0.361; Qwen2.5-7B pointwise 0.289/0.321/0.347. Jev 2nd in 11/12. Latency Jev 152-155 ms (K=20), Decisions 92-137 ms, GPT-6-Sol 1.3-1.6 s. With LightGCN retriever, OpenAI Decisions beat Jev. Jev more order-stable. "Specialization does not guarantee superior quality." https://arxiv.org/html/2609.40241v2
- 2611.11480 Zhuang, Ma, Petri, Lin "Beyond Ranking: Are Decision Models Calibrated Relevance Scorers?" (2026-11-08). Jev raw probs OVERconfident (DL21 pairs >0.9: only 66% relevant); 2-param (Platt-like) calibration fit on DL19 fixes it and transfers; after calibration Jev Brier < FLAN-UL2 and 3 cross-encoders. Jev and pplx-decider 27B rerank ahead of FLAN-UL2/cross-encoders. => calibrate on own thumbs. https://arxiv.org/abs/2611.11480
- 2611.35121 Gruber "Decision Models as Rerankers" (2026-11-25). 19 decision models/12 vendors vs 9 rerankers, 35 test sets. Family-mean nDCG@10: pplx Decider v1.2 (yes/no per passage) 0.540 = Voyage Rerank 3 0.540 = Cohere Rerank 4 Pro 0.540; Decider v1.3 0.532-0.538; Decider Flash v1.3 0.502; Microsoft Decision 1 0.535; Liquid d1-ultra 0.534; Liquid d1 0.529; Jev 1.14 0.528 (rank 10/31 by set mean) at $3.36/1k queries avg vs pplx v1.2 $1.27; Mercury Decide 0.520; GPT-6 Luna 0.497 (refuses 2.4%); Gemini Decision 1 0.497 (content filter blocks 6.8%); Cohere Rerank 3.5 0.481; Qwen3-Reranker-8B 0.522; bge-reranker-v2-m3 0.471. Prices: pplx v1.3 $0.02/M, Flash $0.01/M, Drex Max $0.03, Mercury Decide $0.04, Solar Decide Flash $0.10, Voyage rerank lite $0.02/M. https://arxiv.org/html/2611.35121v1
- 2611.21393 Lucca "Train After You Measure" (2026-11-16): LoRA on Tev1-0.8B/4B with one user's email labels (50-587) vs TF-IDF logistic regression: fine-tunes barely beat LR (+3.3 pts at 587 labels on one field), LR won on another field (0.931 vs 0.904), LR <1 ms vs 306-1681 ms. => with ~80 labels, a simple local classifier/embedding baseline is a serious contender; fine-tuning not worth it at this label count. https://arxiv.org/abs/2611.21393
- 2612.00868 Instinct-Reranker: license CC BY 4.0 (paper); HF collection https://huggingface.co/collections/srpone/zoowork-instinct-reranker. Abstract has no Jev numbers; no recommendation tasks.

### Other decision models
- OpenJev 2 (openjev/OpenJev-2, HF created 2026-12-06): MoE 35B-A3B (Qwen4 base), CC BY-NC 4.0 (non-commercial; commercial via loopai). BF16 113.7 GB; GGUF Q4_K_M exists but far too big for 6 GB VRAM. OpenJev 1/1.1 = 27B. Same accuracy as 1.1, 3x faster. https://huggingface.co/openjev/OpenJev-2
- Mapika decider-2b (Apache-2.0, Qwen3.5-2B-Base full FT + calibration RL; v12 2026-10-20; 32k ctx; GGUF Q4_K_M 1.3 GB, text only; TypeSafe /v1/systemone wire format; family 0.8b/2b/4b/12b/31b/35b-a3b). Decision Index 0.3 sample 38.17 (self-reported). https://huggingface.co/Mapika/decider-2b , https://github.com/Mapika/decider
- FlyMy.AI Decision 2B (flymy-ai/decision-2b-preview, MiniCPM5-2B base): EVALUATION-ONLY weights license (not commercial). JevBench v1.8.8 capability 54.8, rank 146/217 open-weights; calibration 86.77. https://benchmarkheaven.com/jev-models/decision-2b , https://github.com/fstandhartinger/jevbench/issues/43
- Jev-Style-2B (chaoliangUNSW, v4/v4.2, Qwen3.5-2B, Apache-2.0, 32k ctx, GGUF Q4_K_M 1.27 GB). Self-run Decision Index 0.3: 44.37 (v4) / 34.05 (v3); JevBench public 74.9%. Caveat: trained on train splits of index benchmarks. https://huggingface.co/chaoliangUNSW/Jev-Style-2B-Decision-v4.2
- APUS-OpenJev-v1 (apus-ailab; 4B/9B/35B-A3B; Qwen3.5; Apache-2.0; GGUF/MLX). Choice-only (2-16 candidates A-P). Self-reported Frozen80 panel: 4B 82.5%, 9B 85%, Jev API 82.5% (non-blind). https://huggingface.co/apus-ailab/APUS-OpenJev-v1-4B
- Julia-1 (Supersonic Labs): 144M mmBERT-small encoder, Apache-2.0, CPU, 2-20 options, GGUF (ggml-org). https://innfactory.ai/en/ai-models/supersonic-julia/
- Laya (Convai): 421M ModernBERT-large / 322M multilingual, Apache-2.0, ~33 ms T4, 512-token ctx (too short for 40+40 titles context!). Zero-shot 0.362 vs 0.318 chance (weak); ECE 0.466 raw. On Ollama (ollama.com/library/laya).
- Lev: 4B Qwen-arch decision model (per survey arXiv 2610.33775); served by llama.cpp PR #29818. Little info found.
- Kev-4B: see above; GGUF ggml-org/Kev-4B-GGUF (Q8_0 ~4.5 GB).
- Ant Digital LingDT-Decision-Fast-1.0 (MoE 7.9B total/1.3B active; open weights antdigital-ai/LingDT-Decision-Fast-1.0, ~2026-12-08). OpenRouter antdigital/lingdt-decision-fast-1.0:free (listed 2026-11-26), free, 32k ctx, max 32 questions/request, 2,000 req/day free cap. CONFLICT: OpenRouter decisions guide says "multi_choice only"; other sources say noul/choice/score. Self-reported 85.56% vs Jev 1.13 84.46% on 15 single-choice benchmarks. https://openrouter.ai/antdigital , https://pydantic.dev/models/list/lingdt-decision-fast-1.0/
- Liquid d1.2 (2026-11-16): OpenRouter liquid/d1.2 $0.02/M input, output free, 64k ctx, up to 128 questions/request; d1.2-ultra and d1.3-ultra (2026-11-30) $0.042/M. AA Decision Index v2.1: d1.2-ultra 74.8, d1.2 68.7. Open d1 weights under LFM Open License (revenue cap). Rejects reference_date. https://openrouter.ai/liquid/d1.2
- Gemini Decision 2 (Google, launched 2026-12-15): AA index 78.6 (#3), 123 ms, cost $341 per 1M index tasks (~2.2x Jev 1.16's $156). Price per token not confirmed from primary source (Gemini Decision 1 was $0.10/M per cellcog.ai). Gemini Decision 1 content filter blocked 6.8% of queries in 2611.35121.
- Tev1 (Together AI; Ollama library tev1:4b 4.5 GB Q8_0, tev1:0.8b 812 MB). Bespoke Labs 13 datasets: Jev 1.13 76.0%, Nimble 9B 75.7%, Tev1 4B 73.3%, Tev1 0.8B 63.5%.
- Others on OpenRouter: cloudflare/clef-flash, inception/mercury-decide ($0.04/M), microsoft decision, GPT-6-Luna-Decisions, Koa Decisions (Salesforce preview, AA #1 80.6), GLiDE v1.3 (Fastino, ~79).

### AA Decision Index v2.1 (benchlm.ai snapshot 2026-12-22; secondary aggregator of artificialanalysis.ai)
Koa Decisions (Preview) 80.6 #1; Gemini Decision 2 78.6 #3 ($341/1M tasks, 123 ms); d1.2-ultra 74.8 #9 ($133, 218 ms); Jev 1.16 73.3 #12 ($156, 83 ms); Decider v1.3 70.4 #18; Decider v1.2 69.8; d1.2 68.7 #20 ($63, 150 ms); Jev 1.14 66.2 #26 ($156, 92 ms); Gemini Decision 1 66.0. https://benchlm.ai/benchmarks/artificial-analysis-decision-index , https://artificialanalysis.ai/articles/decision-index-v2
=> Jev 1.14 (what user runs) is mid/low-pack now; Jev 1.16 is a clear step up at same/discounted price.

### Local servers
- llama.cpp PR #29818 "llama, server: add /v1/systemone API (models: laya, julia-1, lev, openjev, kev)", merged ~2026-10-02. `llama-server -hf ggml-org/Kev-4B-GGUF:Q8_0`. Question types choice/noul/score. TypeSafe-format, not OpenRouter's. https://github.com/ggml-org/llama.cpp/pull/29818
- Ollama v0.35+ (2026-09-29): TypeSafe-compatible /v1/systemone; library: tev1 (4B), tev1:0.8b, nimble (9B), laya, clef-flash (9B, 10.9 GB). 64 KiB/request, up to 64 named questions, GGUF only. https://modelsystem.one/news/ollama-systemone-decision-models/

### Decision API format notes
- OpenRouter Decisions request: questions = OBJECT keyed by your IDs; score question criteria = ordered array lowest-first; answer has score (fractional expected level e.g. 1.99), legend, probabilities, confidence. usage.cost in USD. https://github.com/OpenRouterTeam/skills/blob/main/skills/openrouter-decisions/references/decisions-api.md
- OpenRouter also exposes POST /api/v1/systemone taking the SAME body as TypeSafe's /v1/systemone (with `model` required). So TypeSafe-format clients (llama.cpp/Ollama /v1/systemone) and OpenRouter differ only by URL+key+`model` field -> one client can target both (verify `model` handling locally: llama.cpp likely ignores it). Same source.
- Decision models bill shared state once per call regardless of question count (Gemini Decision 2 docs per secondary; generally true for Jev - "reads the state once per request"). So batch 20 items as 20 questions over a single state.
- Gemini Decision 2 (gemini-decision-2, preview, 2026-12-15): $0.10/M input, output free; 262k ctx; up to 1,000 questions. OpenAI Decisions API: $0.10/M uncached, $0.01/M cached (secondary: https://www.rezolve.ai/blog/gemini-decisions-api ; NOT confirmed on OpenAI pricing page, which doesn't list Decisions).

### Cheap LLMs (Dec 2026)
- Claude Haiku 5.5 (claude-haiku-5-5): $0.10 in / $0.50 out (<=100k prompt); 5m cache write $0.125, cache hit $0.01; batch 50% off. Min cacheable prefix 512 tokens (skill docs). Tokenizer ~30% more tokens. Thinking on by default (effort medium) -> set low effort / disable thinking (allowed at effort<=high) to keep output tokens down. https://platform.claude.com/docs/en/about-claude/pricing
- DeepSeek (api-docs.deepseek.com/quick_start/pricing, ~2026-12-14): deepseek-flash (V4.1-Flash-1214): cache hit $0.006 peak/$0.003 off-peak, miss $0.30/$0.15, output $1.20/$0.60. deepseek-v4-pro: hit $0.044/0.022, miss $1.32/0.66, out $3.96/1.98. JSON output supported; thinking default ON (use non-thinking). Peak = 01-04 and 06-10 UTC Mon-Fri.
- OpenAI (developers.openai.com/api/docs/pricing): gpt-6-luna $0.10 / cached $0.01 / out $0.50; gpt-5.6-luna $0.20/0.02/1.20; gpt-5.4-nano $0.20/0.02/1.25; gpt-5.4-mini $0.75/0.075/4.50; gpt-4o-mini $0.15/0.075/0.60.
- Google (aistudio.google.com/docs/pricing): gemini-2.5-flash-lite $0.10/$0.40 (cache $0.01 + storage $1/M/h); gemini-3.1-flash-lite $0.25/$1.50; gemini-3.5-flash-lite $0.30/$2.50; gemini-3.6-flash $0.75/$3.75 (doubles 2027-01-01). Free tier exists (data used for training on free tier - check).
- Mistral Small 4 (mistral-small-2603): $0.15/$0.60, cached $0.015 (third-party trackers; not verified on mistral.ai). Small 3.2 $0.08/$0.20 (tracker).
- Qwen: qwen3.8-flash official $0.113/$0.382 (alibabacloud model-pricing page per search snippet; trackers say $0.15/$0.47); qwen-flash legacy $0.05/$0.40; Qwen3.7-Flash $0.028/$0.110 up to 32k (official per snippet).
- xAI: no current "mini". Grok 3 Mini (previous gen) $0.30/$0.50 per trackers; cheapest current grok-build-0.1 $1/$2. Not verified on docs.x.ai.
- Evidence on LLM pointwise scoring: 2609.40241 - Qwen2.5-7B pointwise ~= Jev at K=20 on Amazon recs; listwise GPT-6-Sol best but 1.3+ s and pricey; GPT-6-Luna listwise < Jev. 2611.11480: LLM-style generative relevance (FLAN-UL2) less well separated than Jev.

### Personalisation / recommendation evidence (closest to the RSS use case)
- 2612.36042 Yu, Wu, ..., McAuley, Han, Tong Yu, "Large Decision Model and JEV as Recommender System: A Diagnostic Perspective" (v1 2026-12-22). 3 LDMs (JevK5, Winnow-E4B, OpenJev per search snippet; abstract names only Jev) as zero-shot recommenders beat baselines on 3 dialogue datasets; STATED DISLIKES "recognized but only partly obeyed"; rely on titles they already know; listwise choice favours FIRST candidate. => score items pointwise (one noul/score question per item), don't rely on dislikes alone - also compute a liked-vs-disliked contrast. https://arxiv.org/abs/2612.36042
- HF blog autotrust JEV-27B (not TypeSafe's Jev; community model): MIND news, clicked headlines as history, zero-shot AUC 0.642 vs best zero-shot baseline 0.606 and trained LightGBM 0.590/0.616 (self-reported). https://huggingface.co/blog/autotrust/autotrustjev-27b-vl-a-decision-model-that-learned
- 2611.29340 DeciForm: MIND-small reference: history TF-IDF 58.74 AUC vs zero-shot Qwen likelihood 56.81 AUC (=> simple similarity baselines are not trivially beaten). https://arxiv.org/pdf/2611.29340
- 2611.21393 (above): with tens-hundreds of one user's labels, TF-IDF LR is within a few points of fine-tuned decision models.

### Rerankers / embeddings (alternative approach)
- Voyage (docs.voyageai.com/docs/pricing): rerank-3 $0.05/M, rerank-3-lite $0.02/M, 200M free tokens; billed = query_tokens x n_docs + doc tokens (so a 1,500-token "profile" query is billed 20x per request!). Embeddings voyage-4-lite $0.02/M, voyage-4 $0.06/M, voyage-4-large $0.12/M (200M free).
- Cohere: Rerank 4 Pro $2.50 / Fast $2.00 per 1k searches (no longer on Cohere's pricing page since 2026-10-21; secondary); Rerank 5 Pro per-token $0.05/M (secondary). Docs >500 tokens incl. query get split -> long profile query is a poor fit.
- Jina: reranker v3/v3.5 $0.05/M, embeddings v5 small $0.05/M, nano $0.02/M; 10M free tokens (aggregators; Jina dashboard didn't show prices).
- OpenAI text-embedding-3-small $0.02/M (batch $0.01) (secondary trackers).
- Quality: 2611.35121 - best decision models (pplx v1.2 0.540) tie Voyage Rerank 3 / Cohere Rerank 4 Pro on nDCG@10 at 20-45% cost. Rerankers are built for query->document relevance, not "does this match a taste profile"; embedding kNN against liked/disliked items is the natural cheap baseline (centroid difference or logistic regression on embeddings), runs locally for free.

### Local (6 GB VRAM)
Fits (Q4/Q8 GGUF, text only):
- Kev-4B (Apache-2.0; llama.cpp `llama-server -hf ggml-org/Kev-4B-GGUF:Q8_0` ~4.5 GB; Q4 ~2.7 GB est.). OpenRouter price $0.042/M via SiliconFlow, so local == hosted model.
- Tev1 4B (Together AI; Ollama `tev1:4b` 4.4-4.6 GB Q8_0, 256K ctx; weights license NOT stated on Ollama page - check before relying); Tev1 0.8B 812 MB. Ollama 13-dataset accuracy: Tev1 4B 73.3% vs Jev 1.13 76.0%.
- Mapika decider-2b (Apache-2.0, Q4_K_M 1.3 GB, 32k ctx) / decider-4b.
- Jev-Style-2B v4.2 (Apache-2.0, Q4_K_M 1.27 GB) - benchmark contamination caveat.
- APUS-OpenJev-v1-4B (Apache-2.0, GGUF) - choice-only.
- Instinct-Reranker 0.8B/2B/4B (pointwise P(yes), stable thresholds; paper CC BY 4.0, weights license/GGUF not confirmed).
- Julia-1 (144M, CPU), Laya (322-421M, but 512-token context - too short for 80 titles of context).
- Lev (4B) - in llama.cpp, little documentation found.
Does NOT fit 6 GB: pplx-decider v1.3 27B (~49 GiB), pplx Flash v1.3 4.5B (8.5 GiB bf16; no GGUF confirmed), OpenJev 2 (35B-A3B, CC BY-NC), Nimble 9B (9.5 GB), Clef-Flash 9B (10.9 GB), LingDT-Fast (7.9B MoE total, no GGUF confirmed).
Servers: llama.cpp `/v1/systemone` (PR #29818, merged ~2026-10-02; choice/noul/score; models laya, julia-1, lev, openjev, kev; arch via `{arch}.decision.type` GGUF metadata); Ollama >=0.35 `/v1/systemone` (<=64 questions, 64 KiB/request, no images, GGUF only); also SGLang `/v1/decisions`+`/v1/systemone`, vLLM; LM Studio: no evidence found of a /v1/systemone endpoint (unverified/likely absent).
Format compatibility: TypeSafe /v1/systemone body == OpenRouter /api/v1/decisions body (state + questions object keyed by id, type/instructions/criteria); OpenRouter requires `model` and also serves /api/v1/systemone with the same body. So one client works for both by switching base URL/key/model; local servers lack box/multi_choice/extract and the `usage.cost` field.

## Cost estimate (300 items/day, 20/request -> 15 req/day -> 450 req/month)
Assumptions: input/request = 1,500 shared + 20x80 = 3,100 tokens (=1.40M/month). Decision models: +~400 tokens of question text -> ~3,500/request (~1.58M/month), output free. LLMs: ~250 output tokens (20 JSON scores, no thinking). Anthropic's newer tokenizer ~+30% tokens. Caching: with 15 requests spread over a day, 5-min caches will mostly MISS; DeepSeek/OpenAI automatic caching may hit; numbers show no-cache unless noted.

| Option | $/M in (cache) / out | ~$/month |
|---|---|---|
| Jev 1.16 (OR) | 0.042 (0.021 until 2026-12-31) / 0 | $0.07 |
| Jev 1.14 / 1.13 | 0.042 / 0 | $0.07 |
| liquid/d1.2 | 0.02 / 0 | $0.03 |
| liquid d1.2-ultra / d1.3-ultra | 0.042 / 0 | $0.07 |
| pplx-decider-v1.3:free (OR) | 0 (rate-limited) | $0 |
| pplx-decider-v1.2 (OR) | 0.02 / 0 | $0.03 |
| Gemini Decision 2 (preview) | 0.10 / 0 | $0.16 |
| OpenAI Decisions | 0.10 (0.01 cached) / 0 | <= $0.16 |
| Kev-4B (OR) or local | 0.042 / 0, local $0 | $0.07 / $0 + power |
| Claude Haiku 5.5 | 0.10 (0.01 hit) / 0.50 | ~$0.25 (batch ~$0.13); more if thinking left on |
| gpt-6-luna | 0.10 (0.01) / 0.50 | ~$0.14-0.20 |
| gemini-2.5-flash-lite | 0.10 / 0.40 | ~$0.19 |
| qwen3.8-flash | 0.113 / 0.382 | ~$0.20 |
| Mistral Small 4 | 0.15 / 0.60 | ~$0.28 |
| deepseek-flash | 0.30 peak, 0.15 off-peak (hit 0.006/0.003) / 1.20, 0.60 | ~$0.28-0.56 (~$0.35 with cache hits) |
| Voyage rerank-3 (profile as query) | 0.05 | ~$0.71 (14M billed tokens; inside 200M free) |
| Embeddings (voyage-4-lite / OpenAI 3-small) | 0.02 | ~$0.015 (9k items x 80 tok) |
=> Every option is < $1/month; choose on quality/calibration/reliability, not price. Even at 500 items/day nothing exceeds ~$1.20.

## Ranked shortlist (for this use case)
1. Jev 1.16 (typesafe/jev-1.16, OpenRouter Decisions) - DEFAULT. Same price as the 1.14 the user runs (half until 12-31), AA Decision Index 73.3 vs 1.14's 66.2, 83 ms, LTS to >=2028-12-16; Jev family has the only direct recommendation-reranking evidence (2nd only to GPT-6-Sol in 2609.40241). Pin the version (~typesafe/jev-latest still -> 1.14). Re-fit thresholds/Platt calibration on own thumbs (2611.11480: Jev overconfident raw). Jev 1.14 has NOT fallen behind on price; it HAS fallen behind on quality vs 1.16, Gemini Decision 2, d1.2-ultra, Koa.
2. Liquid d1.2-ultra / d1.3-ultra ($0.042) - higher AA index (74.8 for 1.2-ultra; d1.3-ultra 76 per Google's table) at same price, 218 ms; good A/B challenger. No recommendation-specific evidence.
3. Gemini Decision 2 ($0.10, preview) - top-3 AA index (78.6) but preview, ~2.4x price (still ~$0.16/mo), and Gemini Decision 1 hit a 6.8% content-filter block rate in 2611.35121.
4. pplx-decider-v1.3:free - CHEAP/FREE FALLBACK on a different vendor; strong reranking (0.538 nDCG, best tier), AA 70.4, Apache open weights; free tier rate-limited (fine at 15 req/day), paid v1.2 $0.02 if needed.
5. Claude Haiku 5.5 / gpt-6-luna as JSON scorers - usable, ~$0.2/mo, but no calibrated probabilities, more latency, need output parsing; GPT-6-Luna listwise was below Jev in 2609.40241. Use only if you want rationales.
6. Local: Kev-4B Q4/Q8 via llama.cpp /v1/systemone (Apache-2.0, same model as on OR) or tev1:4b via Ollama; plus an embedding + logistic-regression baseline (free, <1 ms, competitive per 2611.21393 / DeciForm).
7. Rerankers (Voyage/Cohere/Jina) - poor fit: query-document relevance, per-doc billing of a long profile query; no advantage over decision models per 2611.35121.

## Conflicts / unverified
- OpenRouter decisions endpoint: docs say /api/v1/decisions with /api/alpha/decisions as legacy alias; older API reference uses alpha. Both appear to work.
- Jev 1.16 standard price: one source says "undisclosed"; typesafe.ai/pricing + help center say $0.042 standard, $0.021 promo through 2026-12-31.
- `~typesafe/jev-latest` -> 1.14 (reported for 1.16 launch); verify via response `model` field.
- OpenRouter weekly request numbers differ between the rankings page fetched (Decider V1.2 #4 247M, Jev 1.16 #3 303M) and a secondary snapshot (Decider #3 261M, Jev 1.16 #4 238M) - different weeks.
- AA Decision Index numbers come from benchlm.ai aggregation of artificialanalysis.ai (Dec 22 snapshot); AA page itself not fetched.
- Ant Digital LingDT: OR guide says multi_choice only; other sources say noul/choice/score. Free cap 2,000 req/day.
- OpenAI Decisions price ($0.10/$0.01 cached) only from a secondary article; OpenAI pricing page didn't list it.
- Mistral, xAI, Jina, Cohere Rerank 4 prices from trackers, not vendor pages. Qwen3.8-Flash official $0.113/$0.382 vs trackers $0.15/$0.47.
- GET /api/v1/models?output_modalities=decisions returned an odd list of chat models when fetched; not usable as a source.
- Tev1 weight license and Instinct-Reranker weight license/GGUF not confirmed; LM Studio /v1/systemone support not found.
- Lev, Laya, Julia-1: little independent benchmark data; Laya zero-shot barely above chance (0.362 vs 0.318).
