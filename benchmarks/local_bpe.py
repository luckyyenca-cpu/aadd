"""Small deterministic byte-pair tokenizer for offline paired measurements."""
from collections import Counter
from functools import lru_cache
import hashlib
import re


def pieces(text):
    return re.findall(r'\s+|\w+|[^\w\s]',text)


def merge(word, pair, symbol):
    out=[]
    i=0
    while i<len(word):
        if word[i:i+2] == pair:
            out.append(symbol)
            i+=2
        else:
            out.append(word[i])
            i+=1
    return tuple(out)


def tokenizer(training):
    words=Counter(tuple(s.encode('utf-8')) for s in pieces(training))
    rules=[]
    for symbol in range(256,512):
        pairs=Counter()
        for word,freq in words.items():
            for pair in zip(word,word[1:]):
                pairs[pair]+=freq
        if not pairs:
            break
        pair=min(pairs,key=lambda p:(-pairs[p],p))
        rules.append((pair,symbol))
        updated=Counter()
        for word,freq in words.items():
            updated[merge(word,pair,symbol)]+=freq
        words=updated

    @lru_cache(maxsize=8192)
    def length(piece):
        word=tuple(piece.encode('utf-8'))
        for pair,symbol in rules:
            if len(word)<2:
                break
            if pair[0] in word:
                word=merge(word,pair,symbol)
        return len(word)

    def count(text):
        return sum(length(piece) for piece in pieces(text))
    return 'local-byte-bpe-v1;merges='+str(len(rules))+';training-sha256='+hashlib.sha256(training.encode()).hexdigest(),count

