import csv
import pickle
from datetime import datetime
import random

QUOTES_DATA_FN = '/Users/cdavenport/Documents/Projects/QuoteParser/quotes.pkl'

class Quote:
    def __init__(self, quote=None, book=None, author=None, time=None, character=None):
        self.time = time
        self.quote = quote
        self.book = book
        self.author = author
        self.character = character

    def __repr__(self):
        return f'{self.__class__.__name__}<{(self.__dict__)}>'

class QuoteSerializer:
    @staticmethod
    def dump(quotes, data_fn):
        with open(data_fn, 'wb') as f:
            pickle.dump(quotes, f)

    @staticmethod
    def load(data_fn):
        with open(data_fn, 'rb') as f:
            quotes = pickle.load(f)
        return quotes

class QuoteMap:
    def __init__(self, quotes):
        self.quote_map = self.generate_quote_map(quotes)

    @staticmethod
    def generate_quote_map(quotes):
        quote_map = {}
        for quote in quotes:
            if quote.time not in quote_map:
                quote_map[quote.time] = []
            quote_map[quote.time].append(quote)
        return quote_map

    def quote_for_time(self, time, seed=None):
        sanitized = time.replace(second=0, microsecond=0)
        if sanitized not in self.quote_map:
            sanitized = None
        quotes_for_time = self.quote_map[sanitized]
        if seed is not None:
            random.seed(seed)
        return random.choice(quotes_for_time)

