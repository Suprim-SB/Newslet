#gnews provider
from providers.base import Provider 
QUERIES = {
    "world": "international OR diplomacy",
    "environment": "climate OR environment",
    "technology": "technology OR artificial intelligence",
    "science": "science OR research",
    "education": "education OR schools OR universities",
    "business": "economy OR business",
    "society": "society OR inequality OR health",
    "sport": "sport"
}
class Gnews(Provider):
    name = "GNews"
    env = "Gnews_Api_Key"
    free_days = 30
    note = "Free plan is only the last 30 days"

    def search(self, key, topic, first, last, paid):
        parameters = {
            "q": QUERIES[topic],
            "lang": "en",
            "max": 10, 
            "sortby": "relevance",
            "from": str(first) + "T00:00:00Z",
            "to": str(last) + "T23:59:59Z",
            "apikey": key
        }
        data = self.get_json("https://gnews.io/api/v4/search" , parameters)
        RESULTS = []
        for a in data.get("articles") or []:
            Description = a.get("description") or ""
            Content = a.get("content") or ""
            Article = {
                "date": a["publishedAt"][:10],
                "title": a["title"],
                "summary": Description,
                "text": Description + " " + Content,
                "url": a["url"]
            }
            RESULTS.append(Article)
        return RESULTS