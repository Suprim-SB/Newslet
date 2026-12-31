#the part of the program that handles fetching, by splitting dates into weeks, and then picks the top stories
import math, time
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
        self.cancelled = False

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
  
def with_retry(call, tries=3, wait=2, cancel=None, on_wait=None):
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
        nap(Pause, cancel)

def fetch_week(provider, key, topic, first, last, paid, cache, cancel = None, on_wait=None):
    CacheName = f"v{ScoringVersion}|{provider.name}|{topic}|{first}|{last}|paid={paid}"
    if CacheName in cache:
        return cache[CacheName]
    if cancel and cancel.is_set():
        raise Cancelled()
    RAW = with_retry(lambda: provider.search(key, topic, first, last, paid),cancel = cancel, on_wait=on_wait)
    STORIES = []
    for a in RAW or []:
        if cancel and cancel.is_set():
            raise Cancelled()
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

def is_good_rating(item):
    if not isinstance(item, (list, tuple)) or len(item) != 2:
        return False
    score_val = item[0]
    if type(score_val) not in (int, float):
        return False
    return 0<= score_val <= 10

def rate_week(pools, count, per_topic, rater, cache, state, first, res, cancel, on_wait):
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
        if is_good_rating(Hit):
            RATINGS[Url] = (Hit[0], str(Hit[1]))
        else:
            TODO.append(dict(a))
    for i in range(0, len(TODO), AiChunk):
        if state["dead"]:
            break 
        if cancel and cancel.is_set():
            raise Cancelled()
        CHUNK = TODO[i:i + AiChunk]
        try:
            RAW = with_retry(lambda: rater(CHUNK), cancel=cancel, on_wait=on_wait)
            if not isinstance(RAW, dict):
                raise ValueError("Invalid AI response")
            PARSED = []
            for k, Value in RAW.items():
                Index = int(k) if isinstance(k, str) and k.isdigit() else k
                if not isinstance(Index, int) or not 0 <= Index < len(CHUNK):
                    raise ValueError("Invalid AI article index")
                if not is_good_rating(Value):
                    raise ValueError("Invalid Ai rating")
                PARSED.append((Index, (Value[0], str(Value[1]))))
            for Index, Rating in PARSED:
                Url = CHUNK[Index]["url"]
                RATINGS[Url] = Rating
                CacheName = "ai" + str(PROMPT_VERSION) + "|" + Tag + "|" + Url
                cache[CacheName] = list(Rating)
        except Cancelled:
            raise 
        except HTTPError as e:
            res.warnings.append("AI error " + str(e.code) + " (week of " + str(first) + "); kept rule scores")
            if e.code in FatalAiCodes:
                state["dead"] = True 
                res.warnings.append("AI turned off for the rest of this batch")
            break
        except (OSError, ValueError, KeyError, TypeError, IndexError) as e:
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

def process_week(provider, key, topics, first, last, count, per_topic, paid, cache, res, state, rater=None, cancel= None, note=None, step=None):
    if note is None:
        note = lambda text: None 
    if step is None:
        step = lambda: None 
    pools = []
    for topic in topics:
        note("Week of " + str(first) + ": " + topic)
        pools.append(fetch_week(provider, key, topic, first, last, paid, cache, cancel, note))
        step()
    if rater:
        note("Week of " + str(first) + ": AI rating")
        pools = rate_week(pools, count, per_topic, rater, cache, state, first, res, cancel, note)
        step()
    if not per_topic:
        merged = []
        for pool in pools:
            merged.extend(pool)
        pools = [merged]
    chosen, owner = pick_top(pools, count, res.seen)
    res.chosen.extend(chosen)
    res.owner.update(owner)

def run_search(provider, key, topics, start, end, count, per_topic, paid, cache, progress=None, cancel = None, rater= None):
    res = Result()
    blocks = list(weeks(start, end))
    total = len(blocks) * (len(topics) + (1 if rater else 0))
    state = {"dead": False}
    done = [0]

    def note(text):
        if progress:
            progress(done[0], total , text)
    def step():
        done[0] += 1
    try:
        for first, last in blocks:
            if cancel and cancel.is_set():
                raise Cancelled()
            process_week(provider, key, topics, first, last, count, per_topic, paid, cache, res, state, rater, cancel, note, step)
        note("Done")
    except Cancelled:
        res.cancelled=True
        res.error = "Cancelled"
    except API_ERRORS as e:
        res.error = explain_error(provider, e)
    res.chosen.sort(key=lambda a: a.get("date") or "")
    return res