"""
Fixed prompt templates (temperature 0, max 128 output tokens).

There are only TWO LLM tasks, to keep free-tier API usage small:

  passage  - a short passage that answers the query. Used by BOTH Query2doc and
             HyDE: the two methods differ in how the passage is combined with
             the query (see strategies.py), not in what the LLM is asked. Using
             the same text also makes the q2d-vs-HyDE comparison fairer.
  rewrite  - the query rewritten as a clear, specific domain search query.

Changing a template changes the experiment: delete the matching cache
files in data/llm_cache/ afterwards so outputs are regenerated.
"""

DOMAIN = {
    "scifact": "biomedical / scientific",
    "nfcorpus": "nutrition and medical",
    "live": "biomedical / scientific",
}

PASSAGE = (
    "Write a short, factual passage (at most 100 words) in the style of a "
    "{domain} research abstract that answers or addresses the following query. "
    "Use precise domain terminology. Output only the passage.\n\n"
    "Query: {query}\n\nPassage:"
)

REWRITE = (
    "Rewrite the following query as a clear, specific {domain} search query. "
    "Keep its original meaning, expand abbreviations, and use standard domain "
    "terms. Output only the rewritten query on one line.\n\n"
    "Query: {query}\n\nRewritten query:"
)

TEMPLATES = {"passage": PASSAGE, "rewrite": REWRITE}

# Which LLM task each strategy needs.
TASK_FOR_STRATEGY = {"q2d": "passage", "hyde": "passage", "rewrite": "rewrite"}


def build_prompt(task: str, query: str, dataset: str) -> str:
    return TEMPLATES[task].format(query=query, domain=DOMAIN.get(dataset, DOMAIN["live"]))
