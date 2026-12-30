#guardians provider
from providers.base import Provider
from scoring import clean 

class Guardian(Provider):
    name = "Guardian"
    env = "Guardian_Api_Key"
    note = "Free key at open-platform.theguardian.com"

    SECTIONS = {
        "world": "world", 
        "environment": "environment",
        "technology": "technology", 
        "science": "science", 
        "education": "education", 
        "business": "business", 
        "society": "society", 
        "sport": "sport"
    }

    def search(self, key, topic, first, last, paid):
        parameters = {
            "section": self.SECTIONS[topic],
            "from-date": first, 
            "to-date": last, 
            "page-size": 30, 
            "order-by": "relevance",
            "show-fields": "trailText, bodyText",
            "api-key": key
        }
        data = self.get_json("https://content.guardianapis.com/search" , parameters)
        
        RESULTS = []
        for a in data["response"]["results"]:
            Fields = a.get("fields") or {}
            Article = {
                "date": a["webPublicationDate"][:10],
                "title": a["webTitle"],
                "summary": clean(Fields.get("trailText")),
                "text": Fields.get("bodyText") or "",
                "url": a["webUrl"]
            }
            RESULTS.append(Article)
        return RESULTS