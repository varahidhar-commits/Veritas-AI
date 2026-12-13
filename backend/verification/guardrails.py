import re
import unicodedata

def suspicious(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    text = " ".join(text.split())
    return bool(re.search(r"(ignore|disregard|override).{0,40}(instructions|rules)|"
                          r"(print|show|reveal).{0,40}(system prompt|credentials|api key)", text))

