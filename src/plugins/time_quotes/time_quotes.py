from plugins.base_plugin.base_plugin import BasePlugin
import datetime
import logging
from plugins.time_quotes.quote import (
    QuoteSerializer,
    QuoteMap
)

logger = logging.getLogger(__name__)

class TimeQuotes(BasePlugin):
    def __init__(self, config, **dependencies):
        super().__init__(config, **dependencies)
        logger.info('Instantiating TimeQuotes')
        self.quotes_map = QuoteMap(QuoteSerializer.load('/home/quotespi/InkyPi/src/plugins/time_quotes/quotes.pkl'))

    def generate_image(self, settings, device_config):
        logger.info('Calling generate image')
        now = datetime.datetime.now().time()
        quote = self.quote_map.quote_for_time(time)
        time_txt = now.strftime('%I:%M %p')
        quote_txt = self.quote.quote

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
