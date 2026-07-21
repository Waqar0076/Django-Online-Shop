"""
Products app — management command: fetch_product_images

Downloads a real, professionally shot, properly licensed photo per catalog
product from the Pexels API (https://www.pexels.com/api/) and attaches it to
the matching Product record, replacing whatever image it currently has
(generated placeholder or legacy mockup alike).

Requires PEXELS_API_KEY (see .env.example). Free to obtain, no card required,
instant approval: https://www.pexels.com/api/new/. Pexels photos are free for
commercial use and require no attribution.

This is deliberately a separate, opt-in step from `seed_data` — seed_data
must keep working offline (CI, first-run setup without any API key); this
command is the optional upgrade once a key is available.
"""
import json
import logging
import os
import time
import urllib.error
import urllib.parse
import urllib.request

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.utils.text import slugify

from products.models import Product

logger = logging.getLogger(__name__)

PEXELS_SEARCH_URL = 'https://api.pexels.com/v1/search'

# Pexels sits behind Cloudflare, which returns a bare 403 (error code 1010)
# for Python's default urllib User-Agent. A normal browser UA clears it.
USER_AGENT = (
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
    '(KHTML, like Gecko) Chrome/124.0 Safari/537.36'
)

# Curated, photo-searchable query per catalog product. Deliberately shorter
# and more generic than the marketing product name — a fictional book title
# or made-up model number won't match a real photo, but "programming book"
# or "mechanical keyboard rgb" will.
SEARCH_QUERIES = {
    # Electronics
    'Wireless Noise-Cancelling Headphones': 'wireless headphones',
    'Smart Fitness Watch GPS': 'smartwatch fitness',
    'Mechanical Gaming Keyboard RGB': 'mechanical keyboard rgb',
    'Portable Bluetooth Speaker': 'bluetooth speaker',
    '4K Ultra HD Action Camera': 'action camera',
    'Wireless Charging Pad': 'wireless charging pad',
    'Noise-Isolating True Wireless Earbuds': 'wireless earbuds',

    # Fashion
    'Classic Leather Jacket': 'leather jacket',
    'Minimalist Canvas Backpack': 'canvas backpack',
    'Unisex Running Sneakers': 'running sneakers',
    'Slim-Fit Denim Jeans': 'denim jeans',
    'Merino Wool Crew Sweater': 'wool sweater',
    'Polarized Aviator Sunglasses': 'aviator sunglasses',
    'Leather Ankle Boots': 'leather boots',

    # Home & Living
    'Ceramic French Press Coffee Maker': 'french press coffee',
    'Modern Desk Lamp with Charger': 'desk lamp',
    'Scented Soy Wax Candle Set': 'scented candles',
    'Egyptian Cotton Bath Towel Set': 'folded bath towels',
    'Stainless Steel Knife Block Set': 'kitchen knife set',
    'Memory Foam Throw Pillow Set': 'throw pillows',
    'Ceramic Plant Pot Trio': 'ceramic plant pots',

    # Books
    'Clean Code: A Handbook of Agile Software Craftsmanship': 'programming book',
    'Atomic Habits': 'self help book',
    'The Pragmatic Programmer': 'coding book',
    'Deep Work': 'book reading focus',
    'Sapiens: A Brief History of Humankind': 'history book',
    'The Design of Everyday Things': 'design book',
    'Educated: A Memoir': 'memoir book',

    # Sports & Outdoors
    'Adjustable Dumbbell Set 40lb': 'adjustable dumbbells',
    'Yoga Mat with Carry Strap': 'yoga mat',
    'Insulated Stainless Steel Water Bottle': 'steel water bottle',
    '2-Person Camping Tent': 'camping tent',
    'Foldable Hiking Trekking Poles': 'trekking poles',
    'Resistance Bands Training Set': 'resistance bands',
    'Cycling Helmet with LED Light': 'cycling helmet',

    # Beauty & Personal Care
    'Vitamin C Brightening Serum': 'skincare serum bottle',
    'Electric Facial Cleansing Brush': 'facial cleansing brush',
    'Argan Oil Hair Repair Mask': 'hair oil bottle',
    'Natural Bamboo Toothbrush 4-Pack': 'bamboo toothbrush',
    'Aromatherapy Essential Oil Diffuser': 'essential oil diffuser',
    'SPF 50 Daily Mineral Sunscreen': 'sunscreen bottle',
    'Rose Gold Ceramic Hair Straightener': 'hair straightener',

    # Toys & Games
    '1000-Piece Landscape Jigsaw Puzzle': 'jigsaw puzzle',
    'Wooden Building Blocks Set': 'wooden blocks toy',
    'Strategy Board Game: Empire Builders': 'board game',
    'Remote Control Stunt Car': 'remote control car toy',
    'STEM Robotics Building Kit': 'robotics kit toy',
    'Plush Interactive Talking Bear': 'teddy bear plush',
    'Classic Wooden Chess Set': 'wooden chess set',

    # Office & Stationery
    'Ergonomic Mesh Office Chair': 'office chair',
    'Adjustable Standing Desk Converter': 'standing desk',
    'Leather Bound Dot-Grid Journal': 'leather journal notebook',
    'Premium Fountain Pen Set': 'fountain pen',
    'Wireless Ergonomic Mouse': 'ergonomic mouse',
    'Desktop Document Organizer Tray': 'desk organizer tray',
    'Whiteboard Calendar Planner': 'whiteboard calendar',
}


class Command(BaseCommand):
    help = 'Fetches a real, licensed product photo per catalog item from the Pexels API.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--only-missing', action='store_true',
            help='Only fetch for products that do not already have an image.',
        )

    def handle(self, *args, **options):
        api_key = os.environ.get('PEXELS_API_KEY')
        if not api_key:
            raise CommandError(
                'PEXELS_API_KEY is not set. Get a free key at '
                'https://www.pexels.com/api/new/ and add it to your .env file.'
            )

        only_missing = options['only_missing']
        fetched = skipped = failed = 0

        for name, query in SEARCH_QUERIES.items():
            try:
                product = Product.objects.get(name=name)
            except Product.DoesNotExist:
                self.stdout.write(self.style.WARNING(f'Skipping "{name}" — no matching product in database.'))
                continue

            if only_missing and product.image:
                skipped += 1
                continue

            try:
                image_url = self._search_pexels(query, api_key)
                if not image_url:
                    self.stdout.write(self.style.WARNING(f'No Pexels result for "{name}" ({query}).'))
                    failed += 1
                    continue
                content = self._download_image(image_url)
            except Exception:
                logger.warning('Failed to fetch image for "%s"', name, exc_info=True)
                self.stdout.write(self.style.WARNING(f'Failed to fetch image for "{name}".'))
                failed += 1
                continue

            # Delete the old file first so the new one gets a clean, predictable
            # name instead of a random storage-collision suffix.
            if product.image:
                product.image.storage.delete(product.image.name)
            product.image.save(f'{slugify(name)}.jpg', ContentFile(content), save=True)

            fetched += 1
            self.stdout.write(f'Fetched image for "{name}".')
            time.sleep(0.2)  # stay comfortably under Pexels' rate limit

        self.stdout.write(self.style.SUCCESS(
            f'Done. Fetched {fetched}, skipped {skipped}, failed {failed}.'
        ))

    def _search_pexels(self, query, api_key):
        params = urllib.parse.urlencode({'query': query, 'per_page': 1, 'orientation': 'square'})
        request = urllib.request.Request(
            f'{PEXELS_SEARCH_URL}?{params}',
            headers={'Authorization': api_key, 'User-Agent': USER_AGENT},
        )
        with urllib.request.urlopen(request, timeout=15) as response:
            data = json.loads(response.read().decode('utf-8'))
        photos = data.get('photos') or []
        if not photos:
            return None
        original_url = photos[0]['src']['original']
        # Request a clean 800x800 square crop, matching the placeholder card size.
        return f'{original_url}?auto=compress&cs=tinysrgb&fit=crop&w=800&h=800'

    def _download_image(self, url):
        request = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.read()
