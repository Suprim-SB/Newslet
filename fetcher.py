#the part of the program that handles fetching, by splitting dates into weeks, and then picks the top stories
import time
from datetime import date, timedelta
from urllib.error import HTTPError, URLError 
from aiscorer import PROMPT_VERSION, blend 
from scoring import score, ScoringVersion
RetryCodes = {429, 500, 502, 503, 504}
FatalAiCodes = {400, 401, 403, 404}
AiChunk = 8
AiMaxCandidates = 24
class Cancelled(Exception):
    pass 
class Result:
    def __init__(self):
        self.chosen = []
        self.owner = {}
        self.seen = set()
        self.error = ""
        self.warnings = []
        self.ai_off = False

def weeks(start, end):
    while start <= end:
        last = min(start + timedelta(days = 6), end)
        yield start, last
        start = last + timedelta(days = 1)
    
def earliest_allowed(provider, paid):
    Days = provider.paid_days if paid else provider.free_days
    if Days is None:
        return None 
    return date.today() - timedelta(days=Days)

def nap(seconds, cancel = None):
    Steps = math.ceil(seconds * 4)
    for _ in range(Steps):
        if cancel and cancel.is_set():
            raise Cancelled()
        time.sleep(0.25)
  
def with_retry(call, tries=3, wait=2, on_wait=None):
    for Attempt in range(tries):
        try:
            return call()
        except HTTPError as e:
            if e.code not in RetryCodes or Attempt == tries - 1:
                raise
            reason = str(e)
        except (URLError, TimeoutError, ConnectionError) as e:
            if Attempt == tries-1:
                raise
            reason = str(e)
        Pause = wait * (2**Attempt)
        if on_wait:
            on_wait("Temporary problem, retrying in " + str(Pause) + "s... | Reason : " + reason)
        time.sleep(Pause)

def fetch_week(provider, key, topic, first, last, paid, cache, on_wait=None):
    CacheName = f"v{ScoringVersion}|{provider.name}|{topic}|{first}|{last}|paid={paid}"
    if CacheName in cache:
        return cache[CacheName]
    RAW = with_retry(lambda: provider.search(key, topic, first, last, paid),on_wait=on_wait)
    STORIES = []
    for a in RAW or []:
        Title = a.get("title") or ""
        Summary = a.get("summary") or ""
        Text = a.get("text") or ""
        Url = a.get("url") or ""
        Total, Parts = score(Summary + " " + Text, Title, Url)
        WHYPARTS = []
        for k, v in Parts.items():
            if v:
                WHYPARTS.append(k + " " + str(v))
        STORIES.append({
            "date":a.get("date"),
            "topic": topic, 
            "title": Title,
            "summary": Summary,
            "url": Url, 
            "score": Total, 
            "rule_score": Total, 
            "ai_score": None, 
            "ai_reason": "", 
            "why": ", ".join(WHYPARTS),
            })
    nap(provider.pause, cancel)
    if STORIES and last < date.today():
        cache[CacheName] = STORIES
    return STORIES

def rate_week(pools, count, per_topic, rater, cache, state, first, res, on_wait):
    CANDS = []
    if per_topic:
        for pool in pools:
            RANKED = sorted(pool, key = lambda a: a["rule_score"], reverse = True)
            CANDS.extend(RANKED[:count + 3])
    else:
        for pool in pools:
            CANDS.extend(pool)
        CANDS.sort(key=lambda a: a["rule_score"], reverse=True)
        CANDS = CANDS[:AiMaxCandidates]
    UNIQUE = []
    ADDED = set()
    for a in CANDS:
        Url = a.get("url") or ""
        if Url and Url not in ADDED:
            ADDED.add(Url)
            UNIQUE.append(a)
    Tag = getattr(rater, "tag", "ai")
    RATINGS = {}
    TODO = []
    for a in UNIQUE:
        Url = a["url"]
        CacheName = "ai" + str(PROMPT_VERSION) + "|" + Tag + "|" + Url
        Hit = cache.get(CacheName)
        if CacheName in cache:
            RATINGS[Url] = tuple(cache[CacheName])
        else:
            TODO.append(dict(a))
    for i in range(0, len(TODO), AiChunk):
        if res.ai_off:
            break 
        CHUNK = TODO[i:i + AiChunk]
        try:
            ratings = with_retry(lambda: rater(CHUNK), on_wait=on_wait)
            for index, rating in ratings.items():
                url = CHUNK[index]["url"]
                RATINGS[url] = rating 
                cache["ai" + str(PROMPT_VERSION) + "|" + Tag + "|" + url] = list(rating)
        except HTTPError as e:
            res.warnings.append("AI error " + str(e.code) + " (week of " + str(first) + "); kept rule scores")
            if e.code in FatalAiCodes:
                res.ai_code = True 
                res.warnings.append("AI turned off for the rest of this batch")
            break 
        except( OSError, ValueError, KeyError, TypeError, IndexError) as e:
            res.warnings.append("AI skipped for week of " + str(first) + ": " + str(e))
            break
    complete = all(a["url"] in RATINGS for a in UNIQUE)
    if not complete:
        res.warnings.append("AI incomplete for week of " + str(first) + ", now it will be ranked by keywords only")
    NEWPOOLS = []
    for pool in pools:
        NEWPOOL = []
        for a in pool:
            Url = a.get("url") or ""
            if Url not in ADDED:
                continue 
            STORY = dict(a)
            if complete and Url in RATINGS:
                AiScore, Reason = RATINGS[Url]
                STORY["ai_score"] = AiScore
                STORY["ai_reason"] = Reason
                STORY["score"] = blend(STORY["rule_score"], AiScore)
            NEWPOOL.append(STORY)
        NEWPOOLS.append(NEWPOOL)
    return NEWPOOLS

def pick_top(pools, count, seen):
    CHOSEN = []
    OWNER = {}
    for pool in pools:
        RANKED = sorted(pool, key=lambda a: a["score"], reverse=True)
        Picked = 0
        for a in RANKED:
            if Picked >= count:
                break
            Url = a.get("url") or ""
            if not Url or Url in seen:
                continue
            seen.add(Url)
            CHOSEN.append(a)
            OWNER[Url] = RANKED
            Picked += 1
    return CHOSEN, OWNER

def next_best(ranked, seen):
    for a in ranked:
        Url = a.get("url") or ""
        if Url and Url not in seen:
            return a
    return None

API_ERRORS = (OSError, ValueError, KeyError, TypeError, IndexError)
def explain_error(provider, error):
    if isinstance(error, HTTPError):
        return (provider.name + " returned error " + str(error.code) + ". 401/403: check key or plan | 429: limit reached")
    return "Could not fetch or read the response: " + str(error)

def process_week(provider, key, topics, first, last, count, per_topic, paid, cache, res, state, rater=None, note=None, step=None):
    pools = []
    for topic in topics:
        if note:
            note("Week of " + str(first) + ": " + topic)
        pools.append(fetch_week(provider, key, topic, first, last, paid, cache, note))
        if step:
            step()
    if rater:
        if note:
            note("Week of " + str(first) + ": AI rating")
        pools = rate_week(pools, count, per_topic, rater, cache, first, res, note)
        if step:
            step()
    if not per_topic:
        pools = [[a for pool in pools for a in pool]]
    chosen, owner = pick_top(pools, count, res.seen)
    res.chosen.extend(chosen)
    res.owner.update(owner)
