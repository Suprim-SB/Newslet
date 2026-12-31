#the shared things every provider has to follow
import json 
from urllib.parse import urlencode
from urllib.request import urlopen 
class Provider:
    name = ""
    env = ""
    free_days = None 
    paid_days = None 
    pause = 1.1 
    note = ""

    def get_json(self, base, parameters):
        url = base + "?" + urlencode(parameters)
        with urlopen(url, timeout=30) as response:
            return json.load(response)
    
    def search(self, key, topic, first, last, paid):
        raise NotImplementedError