#it cleans the text that is given, filters noise, snd scores the artices based on keywords
import re
from html import unescape
ScoringVersion = 2
CHECKS = {
    "debate": {"target": 4, "words": ["critics", "critic", "argue", "argues", "argued", "argument", "arguments", "debate", "debates", "debated", "ban", "bans", "banned", "controversial", "controversy", "oppose", "opposed", "opposition", "campaigners", "concern", "concerns", "concerned", "dispute", "disputes", "disputed", "backlash", "divisive", "supporters"]},
    "evidence": {"target": 5, "words": ["study", "studies", "report", "reports", "data", "evidence", "research", "percent", "per cent", "survey", "figures", "stats", "statistics", "analysis", "estimates", "found that", "according to", "facts"]},
    "wider": {"target": 6, "words": ["global", "country", "countries", "government", "governments", "society", "international", "national", "public", "human rights", "law", "laws", "policy", "policies", "economy", "economies", "worldwide", "nations", "governance", "protest", "protests", "war", "wars", "ceasefire"]},
    "theme": {"target": 6, "words": ["climate", "education", "technology", "artificial intelligence", "health", "inequality", "freedom", "poverty", "social media", "media", "culture", "privacy", "democracy", "ethics", "environment", "energy", "sustainability", "gender", "science", "journalism"]}
}
NOISEPHRASES = [
    "as it happened", "live updates", "liveblog", "quiz", "crossword", "podcast", "newsletter", "podcasts", "newsletters"
    "in pictures", "cartoon", "letters", "sponsored", "sunday briefing", "monday briefing", "tuesday briefing", "cartoons"
    "wednesday briefing", "thursday briefing", "friday briefing", "saturday briefing", "quizzes", "crosswords"]
CONTRASTWORDS = ["however", "although", "whereas", "on the other hand", "critics", "supporters"]
MaxChecks = 2
MaxChecks = 2
MinWords = 200
Penalty = 4
BADURLPARTS = ["/live/", "/video/", "/gallery/", "/audio/", "/live-updates/"]

def clean(html):
    if not html:
        return ""
    return unescape(re.sub(r"<[^>]+>", "", html))

def is_noisy(title, url=""):
    title = (title or "").lower()
    for phrase in NOISEPHRASES:
        if count_term(title, phrase) > 0:
            return True
    for part in BADURLPARTS:
        if part in (url or ""):
            return True
    return False 

def points_for_more_words(WordCount):
    if WordCount >= 1200:
        return 2
    elif WordCount >= 700:
        return 1.5
    elif WordCount >= 400:
        return 1
    elif WordCount >= 200:
        return 0.5
    else:
        return 0

def format_points(title, url = ""):
    Points = 0
    if "/commentisfree/" in (url or ""):
        Points += 1
    title = (title or "").lower()
    ANALYSISWORDS = [
        "explained", "what we know", "why", "analysis", "the case for", "the case against", "should"]
    for word in ANALYSISWORDS:
        if count_term(title, word) > 0:
            Points += 0.5
            break
    return Points

def score(text, title="", url=""):
    full = ((title or "") + " " + (text or "")).lower()
    WordCount = len(re.findall(r"\w+", full))
    Length = WordCount
    if Length < MinWords:
        Length = MinWords
    PARTS = {}
    for name, check in CHECKS.items():
        MATCHES = []
        for word in check["words"]:
            Count = count_term(full, word)
            for i in range(Count):
                MATCHES.append(word)
        if name == "evidence":
            Numbers = re.findall(r"\b\d[\d,.]*\s?(?:per cent|percent|million|billion|trillion|%)", full)
            MATCHES.extend(Numbers)
        Density = len(MATCHES) / Length * 1000
        Points = Density / check["target"]
        if Points > MaxChecks:
            Points = MaxChecks
        DifferentWords = len(set(MATCHES)) * 0.7
        if DifferentWords < Points:
            Points = DifferentWords
        if name == "debate":
            sides = 0
            for w in CONTRASTWORDS:
                if count_term(full, w) > 0:
                    sides += 1
            if sides >= 2:
                Points += 0.25
                if Points > MaxChecks:
                    Points = MaxChecks
        PARTS[name] = round(Points, 2)
    PARTS["depth"] = points_for_more_words(WordCount)
    PARTS["format"] = format_points(title, url)
    if is_noisy(title, url):
        PARTS["penalty"] = -Penalty
    else:
        PARTS["penalty"] = 0
    Total = sum(PARTS.values())
    if Total < 0:
        Total = 0
    if Total > 10:
        Total = 10
    return round(Total, 1), PARTS

def count_term(full, term):
    pattern = r"\b" + re.escape(term) + r"\b"
    return len(re.findall(pattern, full))



