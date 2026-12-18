# ScrollCorner News Pipeline

Automated pipeline behind [scrollcorner.com](https://scrollcorner.com). Every 3 hours a GitHub Actions run:

1. **Fetches** headlines per category from RSS (BBC, Al Jazeera, DW, Guardian) and NewsAPI — `news_fetcher.py`
2. **Filters & dedupes** — category keyword checks, URL/title fingerprints (`published_urls.json`), fuzzy title overlap within a run — `main.py`
3. **Rewrites** each story with an LLM on Groq (`openai/gpt-oss-120b`) — `article_writer.py`
4. **Publishes** all articles as JSON in a single commit to [`scrollcorner-site`](https://github.com/mystikemind/scrollcorner-site) via the Git Trees API — `file_publisher.py`
5. **Tweets** up to 3 articles if X credentials are configured — `twitter_poster.py`

The site (Next.js static export on Cloudflare Workers) rebuilds on each push. A weekly job (Sundays 02:00 UTC) deletes articles older than 7 days.

## Secrets

| Secret | Purpose |
|---|---|
| `GROQ_API_KEY` | Article rewriting |
| `NEWSAPI_KEY` | Extra news sources |
| `GH_PAT` | Commit articles to the site repo |
| `TWITTER_API_KEY`, `TWITTER_API_SECRET`, `TWITTER_ACCESS_TOKEN`, `TWITTER_ACCESS_SECRET` | Optional X posting |

## Run locally

```bash
pip install -r requirements.txt
export GROQ_API_KEY=... NEWSAPI_KEY=... GITHUB_TOKEN=...
python main.py
```

Manual run on GitHub: Actions → **ScrollCorner Auto Publisher** → Run workflow. Each run uploads `last_run.json` as an artifact.
