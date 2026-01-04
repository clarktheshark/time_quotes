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
            quote_txt,
            formatted_meta_txt,
            time_txt,
            32, # quote font max
            14, # quote font min
            20, # metadata font size
            18, # time font size
            10, # margin 
            10, # spacing
            180 # treshold
        )
        logger.info('Finished geneating image')
        return image

    def render_image(
        self,
        width: int,
        height: int,
        quote_txt: str,
        metadata_txt: str,
        time_txt: str,
        quote_font_max: int = 32,
        quote_font_min: int = 14,
        metadata_font_size: int = 20,
        time_font_size: int = 18,
        margin: int = 10,
        spacing: int = 10,
        threshold: int = 180
    ):
        """
        - Wraps text to fit width.
        - Shrinks ONLY quote font if the overall block would clip.
        - Keeps the whole (quote + metadata + time) block vertically centered.
        - Centers each line horizontally.
        - Outputs 1-bit image suitable for B/W e-ink.
        """
        font_path = os.path.join('/usr/share/fonts/source-serif-4/SourceSerif4-Regular.ttf')
        img = Image.new("L", (width, height), 255)
        draw = ImageDraw.Draw(img)
    
        def text_bbox(text: str, font: ImageFont.FreeTypeFont):
            return draw.textbbox((0, 0), text, font=font)
    
        def text_w(text: str, font: ImageFont.FreeTypeFont) -> int:
            return int(draw.textlength(text, font=font))
    
        def line_height(font: ImageFont.FreeTypeFont, extra: int) -> int:
            b = text_bbox("Ag", font)
            return (b[3] - b[1]) + extra
    
        def wrap_to_width(text: str, font: ImageFont.FreeTypeFont, max_width: int):
            # Preserves blank lines between paragraphs
            lines = []
            for para in text.split("\n"):
                para = para.strip()
                if not para:
                    lines.append("")
                    continue
                words = para.split()
                cur = []
                for w in words:
                    trial = " ".join(cur + [w])
                    if text_w(trial, font) <= max_width:
                        cur.append(w)
                    else:
                        if cur:
                            lines.append(" ".join(cur))
                        cur = [w]
                if cur:
                    lines.append(" ".join(cur))
            return lines
    
        max_width = width - 2 * margin
    
        meta_font = ImageFont.truetype(font_path, metadata_font_size)
        time_font = ImageFont.truetype(font_path, time_font_size)
    
        meta_lines = wrap_to_width(metadata_txt, meta_font, max_width)
        time_lines = wrap_to_width(time_txt, time_font, max_width)
        # time_txt is "always present", but it might wrap; treat it as block anyway.
    
        meta_lh = line_height(meta_font, extra=4)
        time_lh = line_height(time_font, extra=2)
    
        # Try quote sizes from large -> small until it fits height
        chosen = None
        for qsize in range(quote_font_max, quote_font_min - 1, -1):
            quote_font = ImageFont.truetype(font_path, qsize)
            quote_lines = wrap_to_width(quote_txt, quote_font, max_width)
            quote_lh = line_height(quote_font, extra=6)
    
            block_h = (
                len(quote_lines) * quote_lh
                + spacing
                + len(meta_lines) * meta_lh
                + spacing
                + len(time_lines) * time_lh
            )
    
            if block_h <= (height - 2 * margin):
                chosen = (quote_font, quote_lines, quote_lh, block_h)
                break
    
        # If nothing fits, use min size (and it may still clip; but we did our best)
        if chosen is None:
            quote_font = ImageFont.truetype(font_path, quote_font_min)
            quote_lines = wrap_to_width(quote_txt, quote_font, max_width)
            quote_lh = line_height(quote_font, extra=6)
            block_h = (
                len(quote_lines) * quote_lh
                + spacing
                + len(meta_lines) * meta_lh
                + spacing
                + len(time_lines) * time_lh
            )
        else:
            quote_font, quote_lines, quote_lh, block_h = chosen
    
        # Vertically center the entire block inside the image (with margin guard)
        y = (height - block_h) // 2
        if y < margin:
            y = margin
    
        # Draw quote (center each line)
        for line in quote_lines:
            if line:
                w = text_w(line, quote_font)
                x = (width - w) // 2
                draw.text((x, y), line, font=quote_font, fill=0)
            y += quote_lh
    
        y += spacing
    
        # Draw metadata
        for line in meta_lines:
            if line:
                w = text_w(line, meta_font)
                x = (width - w) // 2
                draw.text((x, y), line, font=meta_font, fill=0)
            y += meta_lh
    
        y += spacing
    
        # Draw time (always present)
        for line in time_lines:
            if line:
                w = text_w(line, time_font)
                x = (width - w) // 2
                draw.text((x, y), line, font=time_font, fill=0)
            y += time_lh
    
        # Convert to 1-bit for e-ink
        bw = img.point(lambda p: 0 if p < threshold else 255, mode="1")
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as img_file:
            img_file_path = img_file.name
        bw.save(img_file_path)
        return bw
