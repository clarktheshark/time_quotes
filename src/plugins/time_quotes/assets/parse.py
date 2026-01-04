from bs4 import BeautifulSoup 
import enum
import csv
from utils.app_utils import resolve_path
from plugins.time_quotes.quote import (
    Quote,
    QuoteSerializer
)
from datetime import datetime
import os

ASSETS_DIR = os.path.join(
    resolve_path('plugins'),
    'time_quotes',
    'assets'
)

def parse_times():
    class Columns(enum.Enum):
       TIME = 0
       QUOTE = 1
       BOOK = 2
       AUTHOR = 3
       SUBMITTER = 4
       
    html_fn = os.path.join(ASSETS_DIR, 'guardian_quotes.html')
    quotes = []
    with open(html_fn) as f:
        soup = BeautifulSoup(f, features='html.parser')
        rows = soup.find_all('tr')
        for row in rows:
            columns = row.find_all('td')
            if len(columns) == 0:
                continue
            inputs = [None] * 5
            for column in columns:
                raw_id = column.get('id')
                id = int(raw_id.split('-')[4])
                value = column.get_text(strip=True)
                inputs[id] = value 
            if inputs[Columns.QUOTE.value]:
                time_str = inputs[Columns.TIME.value]
                if time_str[-1] != 'h' and len(time_str) != 9:
                    raise ValueError(f'Unexpected time string: "{time_str}"')
                time_str = time_str.replace('.', ':')
                if time_str[0:2] == '24':
                    time_str = '00' + time_str[2:]
                time_obj = datetime.strptime(time_str[:-1], '%H:%M:%S').time()
                quotes.append(Quote(
                    time=time_obj,
                    quote=inputs[Columns.QUOTE.value],
                    book=inputs[Columns.BOOK.value],
                    author=inputs[Columns.AUTHOR.value]
                ))

    return quotes

def parse_percy_jackson():
    quotes = []
    fn = os.path.join(ASSETS_DIR, '100_percy_jackson_quotes.txt')
    with open(fn) as f:
        lines = f.readlines()

    start_idx = -1
    end_idx = -1
    for line_idx, line in enumerate(lines):
        if start_idx == -1 and line != '\n':
            start_idx = line_idx
        if start_idx != -1 and end_idx == -1 and line == '\n':
            end_idx = line_idx
        if start_idx != -1 and end_idx != -1:
            raw = ''.join(lines[start_idx:end_idx])
            raw = raw.strip()
            last_quote_idx = raw.rfind(chr(0x201D))
            character = None
            book = 'The Percy Jackson Series'
            quote = raw[:last_quote_idx+1].strip()
            rest = raw[last_quote_idx+1:].strip()
            if len(rest) > 0:
                if rest[0] in ['-', chr(0x2014)]:
                    rest = rest.replace(chr(0x2014), '-')
                    rest = rest.split('-')[-1]
                else:
                    if not (rest[0] == '(' and rest [-1] == ')'):
                        raise ValueError(f'Expected parantheses, got "{rest}"')
                    rest = rest[1:-1]
                rest = rest.strip()
                if rest.lower().startswith('the'):
                    book = rest
                else:
                    character = rest
            quotes.append(Quote(
                quote=quote,
                book=book,
                character=character,
                author='Rick Riordan'
            ))

            start_idx = -1
            end_idx = -1
    
    end_idx = len(lines)
    if start_idx != -1 and end_idx != -1:
        raw = ''.join(lines[start_idx:end_idx])
        raw = raw.strip()
        last_quote_idx = raw.rfind(chr(0x201D))
        character = None
        book = 'The Percy Jackson Series'
        quote = raw[:last_quote_idx+1].strip()
        rest = raw[last_quote_idx+1:].strip()
        if len(rest) > 0:
            if rest[0] in ['-', chr(0x2014)]:
                rest = rest.replace(chr(0x2014), '-')
                rest = rest.split('-')[-1]
            else:
                if not (rest[0] == '(' and rest [-1] == ')'):
                    raise ValueError(f'Expected parantheses, got "{rest}"')
                rest = rest[1:-1]
            rest = rest.strip()
            if rest.lower().startswith('the'):
                book = rest
            else:
                character = rest
        quotes.append(Quote(
            quote=quote,
            book=book,
            character=character,
            author='Rick Riordan'
        ))
    return quotes

def parse_hunger_games():
    quotes = []
    fn = os.path.join(ASSETS_DIR, '100_hunger_games_quotes.txt')
    with open(fn) as f:
        lines = f.readlines()
    for line in lines:
        if line == '\n':
            continue
        line = line.strip()
        closed_quote_count = line[1:].count(chr(0x201D))
        if closed_quote_count != 1:
            #print(f'Skipping: "{line}"')
            continue
        if line[0] not in [chr(0x201C), chr(0x201D)]:
            #print(f'Unexpected lead letter: "{line}"')
            continue
        pieces = line[1:].split(chr(0x201D)) 
        if len(pieces) != 2:
            raise ValueError(f"Unexpected number of pieces line. Pieces: {pieces}")
        pieces = [piece.strip() for piece in pieces]
        [quote, rest] = pieces
        if rest[0] not in [chr(0x2014), '-']:
            raise ValueError(f'Unexpected second half of quote: "{rest}"')
        rest = rest[1:]
        # assumes only single set of parantheses
        open_paran_idx = rest.find('(')
        if open_paran_idx != -1:
            closed_paran_idx = rest.find(')', open_paran_idx)
            rest = rest[0:open_paran_idx] + rest[closed_paran_idx+1:]
        character, *ch_or_book = rest.split(',')
        character = character.strip()
        book = 'The Hunger Games Series'
        if len(ch_or_book) == 1 and 'ch.' not in ch_or_book[0].lower():
            book = ch_or_book[0].strip() 
        quotes.append(Quote(
            quote=quote,
            book=book,
            author='Suzanne Collins',
            character=character
        ))

    return quotes
    
def parse_harry_potter():
    quotes = []
    fn = os.path.join(ASSETS_DIR, '100_harry_potter_quotes.txt')
    with open(fn) as f:
        lines = f.readlines()
    for line_idx, line in enumerate(lines):
        line = line.strip()
        if len(line) == 0:
            continue
        last_quote_idx = line.rfind(chr(0x201D))
        if last_quote_idx == -1:
            raise ValueError(f'Expected closing quote in line. {line}')
        quote = line[:last_quote_idx+1].strip()
        if len(quote) == 0:
            raise ValueError('Zero Length Quote')

        rest = line[last_quote_idx+1:].strip()
        character = None
        if len(rest) != 0:
            character = rest[1:].strip()
        quotes.append(Quote(
            quote=quote,
            character=character,
            book='The Harry Potter Series',
            author='J. K. Rowling'
        ))
    
    return quotes

def main():
    quotes = []
    quotes.extend(parse_times())
    quotes.extend(parse_hunger_games())
    quotes.extend(parse_percy_jackson())
    quotes.extend(parse_harry_potter())
    QuoteSerializer.dump(quotes, os.path.join(ASSETS_DIR, 'quotes.pkl'))

if __name__ == '__main__':
    main()
