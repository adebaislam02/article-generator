from openai import OpenAI
from app.config import OPENAI_API_KEY

client = OpenAI(api_key=OPENAI_API_KEY)

def extract_search_query(headline: str, content: str) -> str:
    prompt = f"""Extract 5-6 keywords from this news article to use as a Google search query.
Return ONLY the keywords as a short phrase. No explanation, no punctuation, just the search phrase.

Headline: {headline}
Content: {content}
"""
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3
    )
    return response.choices[0].message.content.strip()

def generate_article(original_headline: str, original_content: str, scraped_articles: list):
    scraped_text = ""
    for i, article in enumerate(scraped_articles, 1):
        scraped_text += f"\n--- Article {i} ---\n"
        scraped_text += f"Headline: {article.headline}\n"
        scraped_text += f"Content: {article.content}\n"
        scraped_text += f"Source: {article.source_url}\n"

    prompt = f"""You are a professional news journalist.

Below is an original article and {len(scraped_articles)} related articles from other sources on the same topic.

Read all of them carefully and write a new, comprehensive news article that:
- Covers the topic thoroughly using insights from all sources
- Has a strong, engaging headline
- Is written in a professional journalistic style
- Is between 400-600 words

=== ORIGINAL ARTICLE ===
Headline: {original_headline}
Content: {original_content}

=== RELATED ARTICLES ===
{scraped_text}

Now write the new article. Format your response as:
HEADLINE: [your headline here]

ARTICLE:
[your article here]
"""

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7
    )

    output = response.choices[0].message.content

    # parse headline and article from response
    headline = ""
    article = ""
    if "HEADLINE:" in output and "ARTICLE:" in output:
        parts = output.split("ARTICLE:")
        headline = parts[0].replace("HEADLINE:", "").strip()
        article = parts[1].strip()
    else:
        headline = original_headline
        article = output

    return {"headline": headline, "content": article}
