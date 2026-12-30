#the registry of available providers and topics
from providers.guardian import Guardian
from providers.nyt import NYT
from providers.gnews import Gnews

PROVIDERS = {
    "Guardian": Guardian(),
    "New York Times": NYT(),
    "GNews": Gnews()
}

TOPICS = ["world", "environment", "technology", "science", "education", "business", "society", "sport"]
