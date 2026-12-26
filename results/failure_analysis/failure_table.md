9 failures out of 50 questions (18%).

| Cause | Failures | Share of failures | Planned fix |
|---|---:|---:|---|
| ranking_low | 5 | 56% | Day 18: reranker (or a larger k) |
| retrieval_miss | 3 | 33% | Days 16-19: BM25, hybrid search, query rewriting |
| judge_error | 1 | 11% | Day 13 judge fix |

By question type:

| Cause | multi_chunk | paraphrase | single_fact | tricky |
|---|---:|---:|---:|---:|
| retrieval_miss | 2 | 1 | 0 | 0 |
| ranking_low | 2 | 1 | 2 | 0 |
| judge_error | 0 | 0 | 0 | 1 |
