from plugins.base_plugin.base_plugin import BasePlugin
from utils.app_utils import resolve_path
import datetime
import logging
from plugins.time_quotes.quote import (
    QuoteSerializer,
    QuoteMap,
)
import os
from PIL import Image, ImageDraw, ImageFont
import textwrap
import tempfile

logger = logging.getLogger(__name__)
ASSETS_DIR = os.path.join(
    resolve_path('plugins'),
    'time_quotes',
    'assets'
)

class TimeQuotes(BasePlugin):
    def __init__(self, config, **dependencies):
        super().__init__(config, **dependencies)
        logger.info('Instantiating TimeQuotes')
        quotes = QuoteSerializer.load(os.path.join(ASSETS_DIR, 'quotes.pkl'))
        self.quote_map = QuoteMap(quotes)

    def generate_image(self, settings, device_config):
        logger.info('Calling generate image')
        now = datetime.datetime.now().time()
        quote = self.quote_map.quote_for_time(now)
        time_txt = now.strftime('%I:%M %p')
        quote_txt = quote.quote

        book_txt = quote.book if quote.book else ''
        author_txt = f' by {quote.author}' if quote.author else ''
        character_txt = f'{quote.character} in ' if quote.character else ''
        formatted_meta_txt = f'- {character_txt}{book_txt}{author_txt}'
        
        dimensions = device_config.get_resolution()
        if device_config.get_config("orientation") == "vertical":
            dimensions = dimensions[::-1]

        image = self.render_image(
            dimensions[0],
            dimensions[1],
            10, # margin 
            10, # spacing
            quote_txt,
            formatted_meta_txt,
            time_txt
        )
        logger.info('Finished geneating image')
        return image

    def render_image(self, width, height, margin, spacing, quote_txt, metadata_txt, time_txt):
        font_path = os.path.join('/usr/share/fonts/source-serif-4/SourceSerif4-Regular.ttf')

        # TODO - Pull font vals from config 
        # Start in grayscale for nicer layout; convert to 1-bit at end
        logger.info('initializing image')
        greyscale_mode = "L"
        img = Image.new(greyscale_mode, (width, height), 255)
        draw = ImageDraw.Draw(img)

        quote_font    = ImageFont.truetype(font_path, 30)
        meta_font     = ImageFont.truetype(font_path, 20)
        time_font     = ImageFont.truetype(font_path, 18)

        # ---------- helpers ----------
        def text_size(text, font):
            box = draw.textbbox((0, 0), text, font=font)
            return box[2] - box[0], box[3] - box[1]

        def wrap_to_width(text, font, max_width):
            words = text.split()
            lines, line = [], []
            for w in words:
                test = " ".join(line + [w])
                if draw.textlength(test, font=font) <= max_width:
                    line.append(w)
                else:
                    if line:
                        lines.append(" ".join(line))
                    line = [w]
            if line:
                lines.append(" ".join(line))
            return lines

        max_width = width - 2 * margin

        # ---------- layout text ----------
        quote_lines = []
        for p in quote_txt.split("\n"):
            p = p.strip()
            if not p:
                quote_lines.append("")
            else:
                quote_lines.extend(wrap_to_width(p, quote_font, max_width))

        meta_lines = wrap_to_width(metadata_txt, meta_font, max_width)

        quote_h = text_size("Ag", quote_font)[1] + 6
        meta_h  = text_size("Ag", meta_font)[1] + 4
        time_h  = text_size("Ag", time_font)[1]

        block_height = (
            len(quote_lines) * quote_h +
            spacing +
            len(meta_lines) * meta_h +
            spacing +
            time_h
        )

        y = (height - block_height) // 2

        # ---------- draw quote ----------
        for line in quote_lines:
            if line:
                w, _ = text_size(line, quote_font)
                draw.text(((width - w) // 2, y), line, font=quote_font, fill=0)
            y += quote_h

        y += spacing

        # ---------- draw metadata ----------
        for line in meta_lines:
            w, _ = text_size(line, meta_font)
            draw.text(((width - w) // 2, y), line, font=meta_font, fill=0)
            y += meta_h

        y += spacing

        # ---------- draw time ----------
        w, _ = text_size(time_txt, time_font)
        draw.text(((width - w) // 2, y), time_txt, font=time_font, fill=0)

        # ---------- convert to 1-bit ----------
        bw = img.point(lambda p: 0 if p < 180 else 255, mode="1")
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as img_file:
            img_file_path = img_file.name
        bw.save(img_file_path)

        return bw
