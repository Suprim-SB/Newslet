#new york times provider
from providers.base import Provider 

class NYT(Provider):
    name = "New York Times"
    env = "Nyt_Api_Key"
    pause = 12.5
    note = "This is slow at only 5 calls per minutes"
    SECTION = {
        "world": "World",
        "environment": "Climate",
        "technology": "Technology",
        "science": "Science",
        "education": "Education", 
        "business": "Business Day",
        "society": "U.S.",
        "sport": "Sports"
    }

    def search(self, key, topic, first, last, paid):
        parameters = {
            "begin-date": first.strftime("%Y%m%d"),
            "end-date": last.strftime("%Y%m%d"),
            "fq": 'section_name:("' + self.SECTION[topic] + '")',
            "sort": "relevance",
            "api-key": key
        }
        data = self.get_json("https://nytimes.com/svc/search/v2/articlesearch.json",parameters)
        RESULTS = []
        for a in data["response"]["docs"]:
            Summary = a.get("abstract") or a.get("snippet") or ""
            Lead = a.get("lead_paragraph") or ""

            Article = {
                "date": a["pub_date"]["10"],
                "title": a["headline"]["main"],
                "summary": Summary,
                "text": Summary + " " + Lead,
                "url": a["web_url"]
            }

            RESULTS.append(Article)
        return RESULTS