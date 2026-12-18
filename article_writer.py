import requests
import os
import time

GROQ_API_KEY = os.environ.get('GROQ_API_KEY')
GROQ_API_URL = 'https://api.groq.com/openai/v1/chat/completions'
MODEL = 'openai/gpt-oss-120b'
MIN_BODY_WORDS = 250  # anything shorter is a failed/garbled generation, not an article


def _chat(prompt, max_tokens, timeout):
    """Single Groq chat call with its own payload. Retries on rate limits / transient errors."""
    payload = {
        'model': MODEL,
        'reasoning_effort': 'low',
        'messages': [{'role': 'user', 'content': prompt}],
        'max_tokens': max_tokens,
        'temperature': 0.7,
    }
    headers = {
        'Authorization': f'Bearer {GROQ_API_KEY}',
        'Content-Type': 'application/json',
    }
    last_err = None
    for attempt in range(3):
        try:
            r = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=timeout)
            if r.status_code == 429:
                wait = float(r.headers.get('retry-after', 0) or 0) or 15 * (attempt + 1)
                raise RuntimeError(f'rate limited, retry in {wait:.0f}s', wait)
            data = r.json()
            if 'choices' not in data:
                raise RuntimeError(data.get('error', {}).get('message', 'No choices'))
            return (data['choices'][0]['message'].get('content') or '').strip()
        except Exception as e:
            last_err = e
            print(f'    attempt {attempt + 1} failed: {e.args[0] if e.args else e}')
            if attempt < 2:
                wait = e.args[1] if isinstance(e, RuntimeError) and len(e.args) > 1 else 10
                time.sleep(min(wait, 60))
    raise RuntimeError(f'Groq call failed after 3 attempts: {last_err}')


def rewrite_article(article):
    """Rewrite a news article into an original piece using Groq API."""
    title = article['title']
    prompt = f"""You are a professional news writer for ScrollCorner.com, a global news aggregator.

Based on the following news information, write a completely original, well-structured news article.

Original Title: {title}
Source: {article['source']}
Category: {article['category']}
Summary: {article['description']}
Additional Info: {article.get('content', '')}

Requirements:
- Write an entirely original article in your own words (do NOT copy the source)
- Length: 400-600 words
- Start with a strong opening paragraph summarizing the key news
- Include 4-6 paragraphs with analysis and context
- Professional journalistic tone
- End with a forward-looking conclusion
- Do NOT include any title in your response, just the article body
- Do NOT mention the source publication by name

Write the article now:"""

    try:
        body = _chat(prompt, max_tokens=1500, timeout=60)
    except RuntimeError as e:
        print(f'  {e}')
        return None

    words = len(body.split())
    if words < MIN_BODY_WORDS:
        print(f'  Body too short ({words} words), skipping')
        return None

    # Headline is best-effort: fall back to the source headline rather than dropping the article
    time.sleep(3)
    title_prompt = (f'Create a compelling, SEO-friendly news headline for an article about: {title}. '
                    'Return ONLY the headline, nothing else. Max 15 words.')
    try:
        new_title = _chat(title_prompt, max_tokens=300, timeout=30).strip().strip('"').strip()
    except RuntimeError as e:
        print(f'  Headline generation failed, using source headline: {e}')
        new_title = ''
    if not new_title or len(new_title.split()) > 25:
        new_title = title

    return {
        'title': new_title,
        'body': body,
        'category': article['category'],
        'image': article.get('image', ''),
        'image_source': article.get('image_source', ''),
        'original_url': article.get('url', ''),
    }


def write_all_articles(raw_articles):
    """Rewrite all fetched articles."""
    written = []
    for i, article in enumerate(raw_articles):
        print(f'Writing article {i+1}/{len(raw_articles)}: {article["title"][:50]}...')
        result = rewrite_article(article)
        if result:
            written.append(result)
            print(f'  ✅ Done: {result["title"][:50]}...')
        else:
            print('  ❌ Failed')
    return written
