from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import engine, get_db
from app import models
from app.scraper import search_similar_articles, scrape_article
from app.gpt_service import generate_article, extract_search_query
from pydantic import BaseModel

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

class ArticleInput(BaseModel):
    headline: str
    content: str
    link: str = None

@app.get("/")
def root():
    return {"message": "Article Generator API is running"}

@app.get("/test-search")
def test_search():
    from app.config import SERPAPI_KEY
    import httpx
    response = httpx.get(
        "https://serpapi.com/search",
        params={"q": "interim govt advisers wealth Bangladesh FY25", "tbm": "nws", "num": 5, "api_key": SERPAPI_KEY},
        timeout=15
    )
    return response.json()

@app.get("/test-scrape")
def test_scrape():
    import httpx
    import trafilatura
    url = "https://www.weforum.org/stories/2019/11/bangladesh-gdp-economy-asia/"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    response = httpx.get(url, headers=headers, timeout=10, follow_redirects=True)
    html = response.text
    content = trafilatura.extract(html)
    return {"content": content}

@app.post("/scrape")
def scrape(article: ArticleInput, db: Session = Depends(get_db)):
    # Save input article to DB
    db_article = models.Article(
        headline=article.headline,
        content=article.content,
        link=article.link
    )
    db.add(db_article)
    db.commit()
    db.refresh(db_article)

    # Step 1: GPT extracts search keywords from headline + content
    query = extract_search_query(article.headline, article.content)
    print(f"GPT search query: {query}")

    # Step 2: search and scrape similar articles
    search_results = search_similar_articles(query, article.content, max_results=10)
    scraped = []

    for item in search_results:
        result = scrape_article(item["url"])

        # fallback to SerpAPI snippet if scraping fails
        if not result:
            if item["snippet"]:
                result = {
                    "headline": item["title"],
                    "content": item["snippet"],
                    "source_url": item["url"]
                }
            else:
                continue

        db_scraped = models.ScrapedArticle(
            article_id=db_article.id,
            headline=result["headline"],
            content=result["content"],
            source_url=result["source_url"]
        )
        db.add(db_scraped)
        db.commit()
        scraped.append(result)

    return {
        "article_id": db_article.id,
        "scraped_count": len(scraped),
        "scraped_articles": scraped
    }


@app.post("/generate/{article_id}")
def generate(article_id: int, db: Session = Depends(get_db)):
    # fetch original article
    article = db.query(models.Article).filter(models.Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")

    # fetch scraped articles
    scraped = db.query(models.ScrapedArticle).filter(models.ScrapedArticle.article_id == article_id).all()
    if not scraped:
        raise HTTPException(status_code=404, detail="No scraped articles found for this article_id")

    # call GPT
    result = generate_article(article.headline, article.content, scraped)

    # save generated article
    db_generated = models.GeneratedArticle(
        article_id=article_id,
        headline=result["headline"],
        content=result["content"]
    )
    db.add(db_generated)
    db.commit()

    return {
        "generated_headline": result["headline"],
        "generated_article": result["content"]
    }
