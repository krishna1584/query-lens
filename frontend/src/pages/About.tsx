/**
 * About: method, datasets, exact models and dates (from results/run_info.json),
 * limitations, team and the paper download.
 */
import { Download } from "lucide-react";
import { Button, Card, CardContent, CardHeader, CardTitle, SectionTitle } from "@/components/ui";
import { useResults } from "@/hooks/useResults";
import { PAPER_TITLE, TEAM } from "@/pages/Overview";

export default function About() {
  const { results } = useResults();
  const info = results?.run_info;
  const cache = info?.llm_cache ?? {};

  return (
    <div className="space-y-8">
      <SectionTitle eyebrow="About" title="Method, data and limitations" />

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader><CardTitle>Method</CardTitle></CardHeader>
          <CardContent className="space-y-2 text-sm text-muted-foreground">
            <p>Every test query is run through each retriever with each reformulation strategy; we compute nDCG@10, Recall@100 and MRR@10 against the official relevance judgments, and time the LLM call and the search separately.</p>
            <p>Each strategy is compared with the original query <b>on the same queries</b> with a paired t-test (p &lt; 0.05), and per-query wins / ties / losses.</p>
            <p>LLM outputs are generated once at temperature 0 (max 128 tokens) and cached on disk, so all experiments and the demo run offline and are reproducible. Query2doc and HyDE share one generated passage per query and differ only in how it is used.</p>
            <p>Drift is approximated as the share of generated content words that never occur in the collection.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Datasets</CardTitle></CardHeader>
          <CardContent className="space-y-3 text-sm">
            {Object.entries(info?.datasets ?? {}).map(([k, d]: [string, any]) => (
              <div key={k} className="flex justify-between rounded-xl border p-3">
                <div><div className="font-medium">{d.label}</div><div className="text-muted-foreground">{d.domain}</div></div>
                <div className="text-right tabular-nums text-muted-foreground">{d.docs.toLocaleString()} docs<br />{d.test_queries} test queries</div>
              </div>
            ))}
            <p className="text-xs text-muted-foreground">Official BEIR releases (test split and qrels).</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Models (exact)</CardTitle></CardHeader>
          <CardContent className="space-y-2 text-sm">
            <div className="flex justify-between"><span>BM25</span><span className="text-muted-foreground">bm25s {info?.environment?.bm25s} · k1 1.5, b 0.75 · Snowball stemmer</span></div>
            {Object.entries(info?.retrievers ?? {}).filter(([, r]: any) => r.model).map(([k, r]: [string, any]) => (
              <div key={k} className="flex justify-between gap-4"><span>{r.label}</span><code className="text-muted-foreground">{r.model}</code></div>
            ))}
            {Object.entries(cache).map(([p, byDs]: [string, any]) => Object.entries(byDs).map(([ds, byTask]: [string, any]) =>
              Object.entries(byTask).map(([t, c]: [string, any]) => (
                <div key={`${p}${ds}${t}`} className="flex justify-between gap-4">
                  <span>LLM · {p} · {ds} · {t}</span>
                  <span className="text-right text-muted-foreground"><code>{c.models.join(", ")}</code> · {c.n} outputs · {c.first_call.slice(0, 10)} → {c.last_call.slice(0, 10)}</span>
                </div>
              ))))}
            {Object.keys(cache).length === 0 && <div className="text-muted-foreground">No LLM outputs cached yet.</div>}
            <div className="pt-2 text-xs text-muted-foreground">
              Experiments run {info?.run_date?.slice(0, 10) ?? "—"} · Python {info?.environment?.python} · PyTorch {info?.environment?.torch} · {info?.environment?.gpu ?? "CPU"}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Limitations</CardTitle></CardHeader>
          <CardContent>
            <ul className="list-disc space-y-1.5 pl-4 text-sm text-muted-foreground">
              <li>Small test sets (300 and 323 queries); LLM strategies may cover only the queries we could afford to generate (shown as <i>n</i>).</li>
              <li>Free-tier LLMs with strict rate limits (our Gemini key: 20 requests/day). Results may differ with larger models.</li>
              <li>Laptop hardware; latency numbers depend on the machine and the provider's load at the time.</li>
              <li>The drift check is a rough proxy: a word absent from the corpus is not necessarily wrong.</li>
              <li>Literature values come from different setups and are not directly comparable.</li>
              <li>Framework steps 5 and 7 are not implemented; step 4 uses RM3 instead of an ontology.</li>
            </ul>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader><CardTitle>Team & paper</CardTitle></CardHeader>
        <CardContent className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="font-medium">{PAPER_TITLE}</div>
            <div className="mt-1 text-sm text-muted-foreground">{TEAM.join(" · ")} · Department of CSE, Chitkara University</div>
          </div>
          <Button asChild variant="outline"><a href="/paper.pdf" download><Download className="h-4 w-4" />Download paper (PDF)</a></Button>
        </CardContent>
      </Card>
    </div>
  );
}
