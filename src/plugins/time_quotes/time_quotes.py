from plugins.base_plugin.base_plugin import BasePlugin
from utils.app_utils import resolve_path
import datetime
import logging
from .quote import (
    QuoteSerializer,
    QuoteMap,
)
import os

logger = logging.getLogger(__name__)
PLUGINS_DIR = resolve_path('plugins')
TIME_QUOTES_DIR = os.path.join(PLUGINS_DIR, 'time_quotes')

class TimeQuotes(BasePlugin):
    def __init__(self, config, **dependencies):
        super().__init__(config, **dependencies)
        logger.info('Instantiating TimeQuotes')
        logger.info('asdf')
        quotes = QuoteSerializer.load(os.path.join(TIME_QUOTES_DIR, 'quotes.pkl'))
        logger.info('n quotes: ' + len(quotes))
        logger.info('Bye')
        self.quotes_map = QuoteMap(quotes)
        logger.info('Hello')

    def generate_image(self, settings, device_config):
        logger.info('Calling generate image')
        now = datetime.datetime.now().time()
        quote = self.quote_map.quote_for_time(time)
        time_txt = now.strftime('%I:%M %p')
        quote_txt = quote.quote

        book_txt = quote.book if quote.book else ''
        author_txt = f'({quote.author})' if quote.author else ''
        character_txt = f'{quote.character}, ' if quote.character else ''
        formatted_meta_txt = f'- {character}{book_txt}{author_txt}'
        
        image_template_params = {
            "time": time_txt,
            "quote": quote_txt,
            "formatted_meta_txt": formatted_meta_txt,
            "plugin_settings": settings
        }
        dimensions = device_config.get_resolution()
        if device_config.get_config("orientation") == "vertical":
            dimensions = dimensions[::-1]

        image = self.render_image(
            dimensions,
            "time_quotes.html",
            "time_quotes.css",
            image_template_params
        )
        return image
