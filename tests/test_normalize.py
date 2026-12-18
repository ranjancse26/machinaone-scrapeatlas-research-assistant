from app.services.normalize import normalize_reddit, normalize_producthunt

def test_normalize_reddit_posts():
    payload = {"status": "success", "posts": [
        {"title": "A post", "selftext": "Useful feedback", "permalink": "/r/test/abc", "score": 4}
    ]}
    items = normalize_reddit(payload, 1000)
    assert len(items) == 1
    assert items[0].source == "reddit"
    assert items[0].url == "https://www.reddit.com/r/test/abc"

def test_normalize_producthunt_results():
    payload = {"status": "success", "results": [
        {"type": "Product", "name": "Agent Tool", "tagline": "Build agents", "url": "https://www.producthunt.com/products/agent-tool"}
    ]}
    items = normalize_producthunt(payload, 1000)
    assert len(items) == 1
    assert items[0].source == "producthunt"
    assert "Build agents" in items[0].text
