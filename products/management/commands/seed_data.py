<<<<<<< HEAD
import logging
import os
import textwrap
from io import BytesIO

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils.text import slugify
from PIL import Image, ImageDraw, ImageFont

from products.models import Category, Product, Review

logger = logging.getLogger(__name__)

# Brand color per category, used both for the admin UI and generated placeholder images.
CATEGORY_COLORS = {
    'Electronics': '#2563eb',
    'Fashion': '#db2777',
    'Home & Living': '#059669',
    'Books': '#7c3aed',
    'Sports & Outdoors': '#ea580c',
    'Beauty & Personal Care': '#e11d48',
    'Toys & Games': '#ca8a04',
    'Office & Stationery': '#0891b2',
}

# Real product mockups shipped in media/products/ — reused for these specific items.
# Every other product gets a generated branded placeholder instead.
LEGACY_IMAGES = {
    'Wireless Noise-Cancelling Headphones': 'products/headphones.png',
    'Smart Fitness Watch GPS': 'products/watch.png',
    'Classic Leather Jacket': 'products/jacket.png',
    'Minimalist Canvas Backpack': 'products/backpack.png',
}

PRODUCTS_DATA = [
    # ── Electronics ──────────────────────────────────────────
    {
        'category': 'Electronics',
        'name': 'Wireless Noise-Cancelling Headphones',
        'description': 'Premium over-ear headphones with advanced active noise cancellation, 30-hour battery life, and crystal-clear sound quality.',
        'price': 199.99, 'stock': 15,
    },
    {
        'category': 'Electronics',
        'name': 'Smart Fitness Watch GPS',
        'description': 'Water-resistant fitness tracker with built-in GPS, heart rate monitor, sleep analysis, and smart notifications.',
        'price': 129.50, 'stock': 25,
    },
    {
        'category': 'Electronics',
        'name': 'Mechanical Gaming Keyboard RGB',
        'description': 'Tactile mechanical switch keyboard with customizable per-key RGB backlighting and durable aluminum top plate.',
        'price': 89.99, 'stock': 8,
    },
    {
        'category': 'Electronics',
        'name': 'Portable Bluetooth Speaker',
        'description': 'Compact waterproof speaker with 360-degree sound, 20-hour playtime, and a built-in speakerphone for calls.',
        'price': 59.99, 'stock': 32,
    },
    {
        'category': 'Electronics',
        'name': '4K Ultra HD Action Camera',
        'description': 'Rugged, waterproof action camera with 4K/60fps recording, image stabilization, and a full kit of mounting accessories.',
        'price': 149.00, 'stock': 0,
    },
    {
        'category': 'Electronics',
        'name': 'Wireless Charging Pad',
        'description': '15W fast-charging Qi pad with slip-free surface and LED charge indicator, compatible with all Qi-enabled devices.',
        'price': 24.99, 'stock': 60,
    },
    {
        'category': 'Electronics',
        'name': 'Noise-Isolating True Wireless Earbuds',
        'description': 'Ultra-compact true wireless earbuds with passive noise isolation, touch controls, and a compact 24-hour charging case.',
        'price': 79.99, 'stock': 3,
    },

    # ── Fashion ───────────────────────────────────────────────
    {
        'category': 'Fashion',
        'name': 'Classic Leather Jacket',
        'description': 'Timeless dark brown genuine leather jacket with premium metal zippers, soft inner lining, and side pockets.',
        'price': 149.00, 'stock': 10,
    },
    {
        'category': 'Fashion',
        'name': 'Minimalist Canvas Backpack',
        'description': 'Eco-friendly water-resistant canvas travel backpack with a padded 15.6-inch laptop sleeve and anti-theft pocket.',
        'price': 45.00, 'stock': 30,
    },
    {
        'category': 'Fashion',
        'name': 'Unisex Running Sneakers',
        'description': 'Lightweight and breathable mesh training shoes with high-rebound cushioning soles for maximum athletic comfort.',
        'price': 75.00, 'stock': 4,
    },
    {
        'category': 'Fashion',
        'name': 'Slim-Fit Denim Jeans',
        'description': 'Stretch-cotton denim with a modern slim fit, reinforced stitching, and a classic five-pocket design.',
        'price': 54.00, 'stock': 40,
    },
    {
        'category': 'Fashion',
        'name': 'Merino Wool Crew Sweater',
        'description': 'Soft, breathable merino wool sweater that regulates temperature naturally — ideal for layering in any season.',
        'price': 68.50, 'stock': 18,
    },
    {
        'category': 'Fashion',
        'name': 'Polarized Aviator Sunglasses',
        'description': 'UV400-protected polarized lenses in a classic aviator frame with a scratch-resistant coating and metal temples.',
        'price': 32.99, 'stock': 0,
    },
    {
        'category': 'Fashion',
        'name': 'Leather Ankle Boots',
        'description': 'Full-grain leather ankle boots with a cushioned insole and durable rubber sole, hand-finished for a premium look.',
        'price': 119.00, 'stock': 12,
    },

    # ── Home & Living ────────────────────────────────────────
    {
        'category': 'Home & Living',
        'name': 'Ceramic French Press Coffee Maker',
        'description': 'Elegant matte ceramic coffee press with double-wall insulation and triple-filter plunger for a smooth rich brew.',
        'price': 39.99, 'stock': 12,
    },
    {
        'category': 'Home & Living',
        'name': 'Modern Desk Lamp with Charger',
        'description': 'Adjustable LED desk lamp featuring 5 brightness modes, 3 color temperatures, and integrated USB charging port.',
        'price': 29.99, 'stock': 0,
    },
    {
        'category': 'Home & Living',
        'name': 'Scented Soy Wax Candle Set',
        'description': 'Set of 4 natural soy wax aromatherapy candles in decorative tin cups (Lavender, Eucalyptus, Vanilla, Rose).',
        'price': 18.50, 'stock': 40,
    },
    {
        'category': 'Home & Living',
        'name': 'Egyptian Cotton Bath Towel Set',
        'description': 'Set of 6 ultra-absorbent 600GSM Egyptian cotton towels, combining hotel-quality softness with everyday durability.',
        'price': 54.00, 'stock': 22,
    },
    {
        'category': 'Home & Living',
        'name': 'Stainless Steel Knife Block Set',
        'description': '15-piece precision-forged stainless steel knife set with an ergonomic block, covering every kitchen task.',
        'price': 89.00, 'stock': 9,
    },
    {
        'category': 'Home & Living',
        'name': 'Memory Foam Throw Pillow Set',
        'description': 'Set of 2 shredded memory foam throw pillows with removable, machine-washable woven covers for lasting comfort.',
        'price': 27.50, 'stock': 35,
    },
    {
        'category': 'Home & Living',
        'name': 'Ceramic Plant Pot Trio',
        'description': 'Set of 3 minimalist ceramic planters in graduated sizes with drainage holes and matching bamboo trays.',
        'price': 33.00, 'stock': 4,
    },

    # ── Books ─────────────────────────────────────────────────
    {
        'category': 'Books',
        'name': 'Clean Code: A Handbook of Agile Software Craftsmanship',
        'description': 'The legendary guide to writing cleaner, more readable, and highly maintainable software by Robert C. Martin.',
        'price': 42.00, 'stock': 14,
    },
    {
        'category': 'Books',
        'name': 'Atomic Habits',
        'description': 'An easy and proven way to build good habits and break bad ones, written by renowned expert James Clear.',
        'price': 16.20, 'stock': 50,
    },
    {
        'category': 'Books',
        'name': 'The Pragmatic Programmer',
        'description': 'A classic, timeless guide to practical software craftsmanship, from career habits to hands-on coding wisdom.',
        'price': 39.99, 'stock': 20,
    },
    {
        'category': 'Books',
        'name': 'Deep Work',
        'description': "Cal Newport's guide to cultivating focused, distraction-free work in an increasingly noisy professional world.",
        'price': 18.75, 'stock': 27,
    },
    {
        'category': 'Books',
        'name': 'Sapiens: A Brief History of Humankind',
        'description': "Yuval Noah Harari's sweeping exploration of how Homo sapiens came to dominate the world.",
        'price': 22.50, 'stock': 33,
    },
    {
        'category': 'Books',
        'name': 'The Design of Everyday Things',
        'description': "Don Norman's foundational text on human-centered design, packed with real-world examples of good and bad design.",
        'price': 24.00, 'stock': 6,
    },
    {
        'category': 'Books',
        'name': 'Educated: A Memoir',
        'description': "Tara Westover's powerful memoir about the transformative power of education and self-invention.",
        'price': 19.99, 'stock': 16,
    },

    # ── Sports & Outdoors ────────────────────────────────────
    {
        'category': 'Sports & Outdoors',
        'name': 'Adjustable Dumbbell Set 40lb',
        'description': 'Space-saving adjustable dumbbell pair with quick-turn dial system, ranging from 5 to 40 lbs per hand.',
        'price': 179.00, 'stock': 7,
    },
    {
        'category': 'Sports & Outdoors',
        'name': 'Yoga Mat with Carry Strap',
        'description': 'Extra-thick 6mm non-slip yoga mat made from eco-friendly TPE foam, includes a padded carry strap.',
        'price': 28.00, 'stock': 45,
    },
    {
        'category': 'Sports & Outdoors',
        'name': 'Insulated Stainless Steel Water Bottle',
        'description': 'Double-wall vacuum-insulated bottle that keeps drinks cold for 24 hours or hot for 12, leak-proof lid included.',
        'price': 22.99, 'stock': 55,
    },
    {
        'category': 'Sports & Outdoors',
        'name': '2-Person Camping Tent',
        'description': 'Lightweight, weatherproof dome tent with quick-pitch poles, taped seams, and a compact carry bag.',
        'price': 89.99, 'stock': 5,
    },
    {
        'category': 'Sports & Outdoors',
        'name': 'Foldable Hiking Trekking Poles',
        'description': 'Carbon-fiber trekking pole pair with anti-shock springs, adjustable length, and ergonomic cork grips.',
        'price': 44.50, 'stock': 0,
    },
    {
        'category': 'Sports & Outdoors',
        'name': 'Resistance Bands Training Set',
        'description': 'Set of 5 latex resistance bands in graduated strengths, complete with door anchor and workout guide.',
        'price': 19.99, 'stock': 60,
    },
    {
        'category': 'Sports & Outdoors',
        'name': 'Cycling Helmet with LED Light',
        'description': 'Aerodynamic, well-ventilated cycling helmet with an integrated rear LED light and adjustable fit dial.',
        'price': 49.99, 'stock': 17,
    },

    # ── Beauty & Personal Care ───────────────────────────────
    {
        'category': 'Beauty & Personal Care',
        'name': 'Vitamin C Brightening Serum',
        'description': '20% Vitamin C serum with hyaluronic acid to brighten, hydrate, and even skin tone over time.',
        'price': 26.99, 'stock': 38,
    },
    {
        'category': 'Beauty & Personal Care',
        'name': 'Electric Facial Cleansing Brush',
        'description': 'Sonic vibration cleansing brush with 3 speed settings and silicone bristles for a deep, gentle daily cleanse.',
        'price': 34.99, 'stock': 21,
    },
    {
        'category': 'Beauty & Personal Care',
        'name': 'Argan Oil Hair Repair Mask',
        'description': 'Deep-conditioning hair mask infused with cold-pressed argan oil to restore shine and repair split ends.',
        'price': 17.50, 'stock': 42,
    },
    {
        'category': 'Beauty & Personal Care',
        'name': 'Natural Bamboo Toothbrush 4-Pack',
        'description': 'Biodegradable bamboo-handled toothbrushes with soft charcoal-infused bristles, a plastic-free bathroom swap.',
        'price': 12.00, 'stock': 70,
    },
    {
        'category': 'Beauty & Personal Care',
        'name': 'Aromatherapy Essential Oil Diffuser',
        'description': 'Ultrasonic diffuser with 7-color LED mood lighting and auto shut-off, covers rooms up to 300 sq ft.',
        'price': 31.99, 'stock': 2,
    },
    {
        'category': 'Beauty & Personal Care',
        'name': 'SPF 50 Daily Mineral Sunscreen',
        'description': 'Broad-spectrum mineral sunscreen with zinc oxide, lightweight and reef-safe for everyday wear.',
        'price': 21.00, 'stock': 48,
    },
    {
        'category': 'Beauty & Personal Care',
        'name': 'Rose Gold Ceramic Hair Straightener',
        'description': 'Ceramic-plated flat iron with adjustable heat up to 450°F and floating plates for smooth, even styling.',
        'price': 39.99, 'stock': 13,
    },

    # ── Toys & Games ──────────────────────────────────────────
    {
        'category': 'Toys & Games',
        'name': '1000-Piece Landscape Jigsaw Puzzle',
        'description': 'Premium thick-cut jigsaw puzzle featuring a scenic mountain landscape, finished size 27x20 inches.',
        'price': 15.99, 'stock': 30,
    },
    {
        'category': 'Toys & Games',
        'name': 'Wooden Building Blocks Set',
        'description': '100-piece natural wood building block set in assorted shapes and colors, safe for ages 3 and up.',
        'price': 29.99, 'stock': 25,
    },
    {
        'category': 'Toys & Games',
        'name': 'Strategy Board Game: Empire Builders',
        'description': 'A deep strategy board game of trade and territory for 2-5 players, average playtime 90 minutes.',
        'price': 44.00, 'stock': 11,
    },
    {
        'category': 'Toys & Games',
        'name': 'Remote Control Stunt Car',
        'description': '360-degree flip stunt RC car with rechargeable battery, all-terrain tires, and dual-mode driving.',
        'price': 38.50, 'stock': 0,
    },
    {
        'category': 'Toys & Games',
        'name': 'STEM Robotics Building Kit',
        'description': 'Build-and-code robotics kit teaching engineering fundamentals through 12 guided robot projects.',
        'price': 59.99, 'stock': 9,
    },
    {
        'category': 'Toys & Games',
        'name': 'Plush Interactive Talking Bear',
        'description': 'Soft plush bear with interactive sound responses and huggable embroidered detailing, ages 1 and up.',
        'price': 24.99, 'stock': 34,
    },
    {
        'category': 'Toys & Games',
        'name': 'Classic Wooden Chess Set',
        'description': 'Handcrafted wooden chess set with felted piece bases and a folding board that doubles as storage.',
        'price': 32.00, 'stock': 19,
    },

    # ── Office & Stationery ──────────────────────────────────
    {
        'category': 'Office & Stationery',
        'name': 'Ergonomic Mesh Office Chair',
        'description': 'Breathable mesh-back office chair with adjustable lumbar support, armrests, and tilt tension control.',
        'price': 159.00, 'stock': 6,
    },
    {
        'category': 'Office & Stationery',
        'name': 'Adjustable Standing Desk Converter',
        'description': 'Gas-spring standing desk converter that shifts smoothly between sitting and standing, fits dual monitors.',
        'price': 139.99, 'stock': 4,
    },
    {
        'category': 'Office & Stationery',
        'name': 'Leather Bound Dot-Grid Journal',
        'description': 'A5 dot-grid journal with a soft leather cover, 160gsm acid-free paper, and an elastic closure band.',
        'price': 19.99, 'stock': 50,
    },
    {
        'category': 'Office & Stationery',
        'name': 'Premium Fountain Pen Set',
        'description': 'Gift-boxed fountain pen with a smooth iridium nib, converter filling system, and 6 ink cartridges.',
        'price': 27.99, 'stock': 23,
    },
    {
        'category': 'Office & Stationery',
        'name': 'Wireless Ergonomic Mouse',
        'description': 'Vertical ergonomic mouse designed to reduce wrist strain, with silent clicks and adjustable DPI.',
        'price': 24.99, 'stock': 41,
    },
    {
        'category': 'Office & Stationery',
        'name': 'Desktop Document Organizer Tray',
        'description': '5-tier stackable mesh document tray for sorting mail, files, and folders on any desktop.',
        'price': 21.50, 'stock': 0,
    },
    {
        'category': 'Office & Stationery',
        'name': 'Whiteboard Calendar Planner',
        'description': 'Monthly dry-erase whiteboard calendar with a fine-tip marker, wall-mountable for team planning.',
        'price': 26.00, 'stock': 15,
    },
]

REVIEW_TEMPLATES = [
    (5, 'Exceeded my expectations — build quality and value are both excellent.'),
    (5, 'Exactly as described, arrived quickly, and works perfectly.'),
    (4, 'Really solid product for the price, would buy again.'),
    (5, "Highly recommend, it's now part of my daily routine."),
    (4, 'Great quality overall, a couple of minor nitpicks but nothing major.'),
]


class Command(BaseCommand):
    """
    Management command to populate database tables with initial demo records.
    Sets up an admin user, a customer user, categories, products, and reviews.
    Safe to run repeatedly — every step is idempotent (get_or_create-based).
=======
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from products.models import Category, Product, Review
from django.utils.text import slugify

class Command(BaseCommand):
    """
    Management command to populate database tables with initial test records.
    Sets up default admin, test customer, categories, products, and reviews.
>>>>>>> 021ec105b8c9f93eefcccfac1742372db2cb8173
    """
    help = 'Seeds database with categories, products, a customer user, and a superuser.'

    def handle(self, *args, **kwargs):
        self.stdout.write('Starting database seed...')
<<<<<<< HEAD
        self._seed_users()
        category_objects = self._seed_categories()
        self._seed_products(category_objects)
        self.stdout.write(self.style.SUCCESS('Successfully seeded database with mock data.'))

    # ── Users ──────────────────────────────────────────────────
    def _seed_users(self):
        self.stdout.write('Creating users...')
        admin_password = os.environ.get('SEED_ADMIN_PASSWORD', 'password123')
        customer_password = os.environ.get('SEED_CUSTOMER_PASSWORD', 'password123')

        if admin_password == 'password123' or customer_password == 'password123':
            self.stdout.write(self.style.WARNING(
                'Using the default seed password ("password123"). Set the SEED_ADMIN_PASSWORD / '
                'SEED_CUSTOMER_PASSWORD environment variables before seeding a shared or public instance.'
            ))

        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@ecommercestore.com', admin_password)
            self.stdout.write(self.style.SUCCESS('Superuser "admin" created.'))
        else:
            self.stdout.write('Superuser "admin" already exists.')

        if not User.objects.filter(username='customer').exists():
            User.objects.create_user('customer', 'customer@ecommercestore.com', customer_password)
            self.stdout.write(self.style.SUCCESS('Customer user "customer" created.'))
        else:
            self.stdout.write('Customer user "customer" already exists.')

    # ── Categories ─────────────────────────────────────────────
    def _seed_categories(self):
        self.stdout.write('Creating categories...')
        category_objects = {}
        for cat_name in CATEGORY_COLORS:
            cat, created = Category.objects.get_or_create(
                name=cat_name,
                defaults={'slug': slugify(cat_name)},
=======
        
        # 1. Create Users
        self.stdout.write('Creating users...')
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@ecommercestore.com', 'password123')
            self.stdout.write(self.style.SUCCESS('Superuser "admin" with password "password123" created.'))
        else:
            self.stdout.write('Superuser "admin" already exists.')
            
        if not User.objects.filter(username='customer').exists():
            User.objects.create_user('customer', 'customer@ecommercestore.com', 'password123')
            self.stdout.write(self.style.SUCCESS('Customer user "customer" with password "password123" created.'))
        else:
            self.stdout.write('Customer user "customer" already exists.')
            
        # 2. Create Categories
        self.stdout.write('Creating categories...')
        cats = ['Electronics', 'Fashion', 'Home & Living', 'Books']
        category_objects = {}
        for cat_name in cats:
            cat, created = Category.objects.get_or_create(
                name=cat_name,
                defaults={'slug': slugify(cat_name)}
>>>>>>> 021ec105b8c9f93eefcccfac1742372db2cb8173
            )
            category_objects[cat_name] = cat
            if created:
                self.stdout.write(f'Category "{cat_name}" created.')
<<<<<<< HEAD
        return category_objects

    # ── Products & Reviews ───────────────────────────────────────
    def _seed_products(self, category_objects):
        self.stdout.write('Creating products...')
        customer_user = User.objects.get(username='customer')

        for index, p_data in enumerate(PRODUCTS_DATA):
            cat = category_objects[p_data['category']]
            legacy_image = LEGACY_IMAGES.get(p_data['name'])
=======
                
        # 3. Create Products
        self.stdout.write('Creating products...')
        products_data = [
            # Electronics
            {
                'category': 'Electronics',
                'name': 'Wireless Noise-Cancelling Headphones',
                'description': 'Premium over-ear headphones with advanced active noise cancellation, 30-hour battery life, and crystal-clear sound quality.',
                'price': 199.99,
                'stock': 15,
            },
            {
                'category': 'Electronics',
                'name': 'Smart Fitness Watch GPS',
                'description': 'Water-resistant fitness tracker with built-in GPS, heart rate monitor, sleep analysis, and smart notifications.',
                'price': 129.50,
                'stock': 25,
            },
            {
                'category': 'Electronics',
                'name': 'Mechanical Gaming Keyboard RGB',
                'description': 'Tactile mechanical switch keyboard with customizable per-key RGB backlighting and durable aluminum top plate.',
                'price': 89.99,
                'stock': 8,
            },
            # Fashion
            {
                'category': 'Fashion',
                'name': 'Classic Leather Jacket',
                'description': 'Timeless dark brown genuine leather jacket with premium metal zippers, soft inner lining, and side pockets.',
                'price': 149.00,
                'stock': 10,
            },
            {
                'category': 'Fashion',
                'name': 'Minimalist Canvas Backpack',
                'description': 'Eco-friendly water-resistant canvas travel backpack with a padded 15.6-inch laptop sleeve and anti-theft pocket.',
                'price': 45.00,
                'stock': 30,
            },
            {
                'category': 'Fashion',
                'name': 'Unisex Running Sneakers',
                'description': 'Lightweight and breathable mesh training shoes with high-rebound cushioning soles for maximum athletic comfort.',
                'price': 75.00,
                'stock': 4, # Low stock
            },
            # Home & Living
            {
                'category': 'Home & Living',
                'name': 'Ceramic French Press Coffee Maker',
                'description': 'Elegant matte ceramic coffee press with double-wall insulation and triple-filter plunger for a smooth rich brew.',
                'price': 39.99,
                'stock': 12,
            },
            {
                'category': 'Home & Living',
                'name': 'Modern Desk Lamp with Charger',
                'description': 'Adjustable LED desk lamp featuring 5 brightness modes, 3 color temperatures, and integrated USB charging port.',
                'price': 29.99,
                'stock': 0, # Out of stock
            },
            {
                'category': 'Home & Living',
                'name': 'Scented Soy Wax Candle Set',
                'description': 'Set of 4 natural soy wax aromatherapy candles in decorative tin cups (Lavender, Eucalyptus, Vanilla, Rose).',
                'price': 18.50,
                'stock': 40,
            },
            # Books
            {
                'category': 'Books',
                'name': 'Clean Code: A Handbook of Agile Software Craftsmanship',
                'description': 'The legendary guide to writing cleaner, more readable, and highly maintainable software by Robert C. Martin.',
                'price': 42.00,
                'stock': 14,
            },
            {
                'category': 'Books',
                'name': 'Atomic Habits',
                'description': 'An easy and proven way to build good habits and break bad ones, written by renowned expert James Clear.',
                'price': 16.20,
                'stock': 50,
            },
        ]
        
        customer_user = User.objects.get(username='customer')
        
        # Map product names to their respective generated image files
        image_mapping = {
            'Wireless Noise-Cancelling Headphones': 'products/headphones.png',
            'Smart Fitness Watch GPS': 'products/watch.png',
            'Classic Leather Jacket': 'products/jacket.png',
            'Minimalist Canvas Backpack': 'products/backpack.png',
        }

        for p_data in products_data:
            cat = category_objects[p_data['category']]
            img_path = image_mapping.get(p_data['name'], None)
>>>>>>> 021ec105b8c9f93eefcccfac1742372db2cb8173

            prod, created = Product.objects.get_or_create(
                name=p_data['name'],
                defaults={
                    'category': cat,
                    'description': p_data['description'],
                    'price': p_data['price'],
                    'stock': p_data['stock'],
                    'slug': slugify(p_data['name']),
<<<<<<< HEAD
                    'image': legacy_image or '',
                },
            )

            if not created:
                # Repair any pre-existing record that's missing an image.
                if prod.image:
                    continue
                if legacy_image:
                    prod.image = legacy_image
                    prod.save(update_fields=['image'])
                else:
                    self._attach_placeholder_image(prod, p_data['category'])
                continue

            self.stdout.write(f'Product "{p_data["name"]}" created.')

            if not legacy_image:
                self._attach_placeholder_image(prod, p_data['category'])

            if p_data['stock'] > 0:
                rating, comment = REVIEW_TEMPLATES[index % len(REVIEW_TEMPLATES)]
                Review.objects.get_or_create(
                    user=customer_user,
                    product=prod,
                    defaults={'rating': rating, 'comment': comment},
                )

    def _attach_placeholder_image(self, product, category_name):
        color = CATEGORY_COLORS.get(category_name, '#475569')
        try:
            content_file = generate_placeholder_image(product.name, category_name, color)
        except Exception:
            logger.warning('Could not generate placeholder image for "%s"', product.name, exc_info=True)
            return
        product.image.save(content_file.name, content_file, save=True)


# ── Placeholder image generation ──────────────────────────────
# Products without a real photo get a lightweight, offline-generated branded
# card: gradient background in the category color, a simple line-art icon,
# and clean typography. This avoids both broken image links and the
# copyright/trademark risk of scraping random "free" stock-photo mirrors
# (verified during development — they return watermarked, non-commercially
# licensed, brand-logo'd photos unsuitable for a client project).

def _load_font(size, bold=False):
    candidates = [
        'C:/Windows/Fonts/segoeuib.ttf' if bold else 'C:/Windows/Fonts/segoeui.ttf',
        'C:/Windows/Fonts/arialbd.ttf' if bold else 'C:/Windows/Fonts/arial.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _hex_to_rgb(hex_color):
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i + 2], 16) for i in (0, 2, 4))


def _darken(hex_color, factor):
    r, g, b = _hex_to_rgb(hex_color)
    return f'#{int(r * factor):02x}{int(g * factor):02x}{int(b * factor):02x}'


def _lighten(hex_color, factor):
    r, g, b = _hex_to_rgb(hex_color)
    r = int(r + (255 - r) * factor)
    g = int(g + (255 - g) * factor)
    b = int(b + (255 - b) * factor)
    return f'#{r:02x}{g:02x}{b:02x}'


def _vertical_gradient(width, height, top_hex, bottom_hex):
    top_rgb, bottom_rgb = _hex_to_rgb(top_hex), _hex_to_rgb(bottom_hex)
    column = Image.new('RGB', (1, height))
    for y in range(height):
        t = y / max(height - 1, 1)
        column.putpixel((0, y), tuple(
            int(top_rgb[i] + (bottom_rgb[i] - top_rgb[i]) * t) for i in range(3)
        ))
    return column.resize((width, height))


# ── Category line-art icons ─────────────────────────────────────
# Each drawer renders a simple, recognizable icon centered at (cx, cy).

def _draw_headphones_icon(draw, cx, cy, color):
    draw.arc([cx - 95, cy - 95, cx + 95, cy + 35], start=180, end=360, width=14, fill=color)
    draw.rounded_rectangle([cx - 105, cy - 15, cx - 60, cy + 65], radius=20, fill=color)
    draw.rounded_rectangle([cx + 60, cy - 15, cx + 105, cy + 65], radius=20, fill=color)


def _draw_hanger_icon(draw, cx, cy, color):
    draw.arc([cx - 16, cy - 100, cx + 16, cy - 68], start=200, end=520, width=8, fill=color)
    draw.line([cx, cy - 68, cx - 95, cy + 15], fill=color, width=10, joint='curve')
    draw.line([cx, cy - 68, cx + 95, cy + 15], fill=color, width=10, joint='curve')
    draw.line([cx - 95, cy + 15, cx + 95, cy + 15], fill=color, width=10, joint='curve')


def _draw_house_icon(draw, cx, cy, color):
    draw.polygon([(cx - 100, cy), (cx, cy - 90), (cx + 100, cy)], fill=color)
    draw.rectangle([cx - 72, cy, cx + 72, cy + 92], fill=color)
    draw.rectangle([cx - 20, cy + 32, cx + 20, cy + 92], fill=_darken('#ffffff', 0.7))


def _draw_book_icon(draw, cx, cy, color):
    draw.rounded_rectangle([cx - 70, cy - 90, cx + 70, cy + 90], radius=10, fill=color)
    spine = _darken('#ffffff', 0.75)
    draw.rectangle([cx - 70, cy - 90, cx - 54, cy + 90], fill=spine)
    for i in range(3):
        y = cy - 40 + i * 35
        draw.line([cx - 32, y, cx + 45, y], fill=spine, width=6)


def _draw_dumbbell_icon(draw, cx, cy, color):
    draw.rounded_rectangle([cx - 105, cy - 30, cx - 60, cy + 30], radius=12, fill=color)
    draw.rounded_rectangle([cx + 60, cy - 30, cx + 105, cy + 30], radius=12, fill=color)
    draw.rectangle([cx - 65, cy - 10, cx + 65, cy + 10], fill=color)


def _draw_droplet_icon(draw, cx, cy, color):
    draw.ellipse([cx - 55, cy - 15, cx + 55, cy + 95], fill=color)
    draw.polygon([(cx, cy - 95), (cx - 55, cy + 5), (cx + 55, cy + 5)], fill=color)
    sx, sy = cx + 72, cy - 65
    draw.line([sx - 14, sy, sx + 14, sy], fill=color, width=6)
    draw.line([sx, sy - 14, sx, sy + 14], fill=color, width=6)


def _draw_blocks_icon(draw, cx, cy, color):
    size = 60
    for dx, dy in [(-65, -5), (5, -5), (-30, -65)]:
        draw.rounded_rectangle([cx + dx, cy + dy, cx + dx + size, cy + dy + size], radius=10, fill=color)


def _draw_pen_icon(draw, cx, cy, color):
    draw.rounded_rectangle([cx - 95, cy - 18, cx + 55, cy + 18], radius=16, fill=color)
    draw.polygon([(cx + 55, cy - 18), (cx + 55, cy + 18), (cx + 100, cy)], fill=color)
    draw.rounded_rectangle([cx - 105, cy - 18, cx - 78, cy + 18], radius=8, fill=_darken('#ffffff', 0.75))


def _draw_generic_icon(draw, cx, cy, color):
    draw.rounded_rectangle([cx - 80, cy - 80, cx + 80, cy + 80], radius=24, fill=color)


ICON_DRAWERS = {
    'Electronics': _draw_headphones_icon,
    'Fashion': _draw_hanger_icon,
    'Home & Living': _draw_house_icon,
    'Books': _draw_book_icon,
    'Sports & Outdoors': _draw_dumbbell_icon,
    'Beauty & Personal Care': _draw_droplet_icon,
    'Toys & Games': _draw_blocks_icon,
    'Office & Stationery': _draw_pen_icon,
}


def generate_placeholder_image(product_name, category_name, hex_color):
    """Render a branded gradient card with a category icon for a product with no real photo."""
    width, height = 600, 600
    icon_cx, icon_cy = width // 2, 235

    image = _vertical_gradient(width, height, _lighten(hex_color, 0.22), _darken(hex_color, 0.55))
    image = image.convert('RGBA')

    # Soft halo behind the icon for depth.
    overlay = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    ImageDraw.Draw(overlay).ellipse(
        [icon_cx - 150, icon_cy - 150, icon_cx + 150, icon_cy + 150], fill=(255, 255, 255, 30)
    )
    image = Image.alpha_composite(image, overlay).convert('RGB')

    draw = ImageDraw.Draw(image)
    icon_drawer = ICON_DRAWERS.get(category_name, _draw_generic_icon)
    icon_drawer(draw, icon_cx, icon_cy, 'white')

    title_font = _load_font(32, bold=True)
    wrapped_name = textwrap.fill(product_name, width=22)
    draw.multiline_text(
        (width / 2, 405), wrapped_name, font=title_font, fill='white',
        anchor='mm', align='center', spacing=8,
    )

    # Category pill badge near the bottom.
    category_font = _load_font(17, bold=True)
    label = category_name.upper()
    bbox = draw.textbbox((0, 0), label, font=category_font)
    text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = 22, 10
    pill_w, pill_h = text_w + pad_x * 2, text_h + pad_y * 2
    pill_x0, pill_y0 = (width - pill_w) / 2, height - 68
    draw.rounded_rectangle(
        [pill_x0, pill_y0, pill_x0 + pill_w, pill_y0 + pill_h],
        radius=pill_h / 2, fill='white',
    )
    draw.text(
        (width / 2, pill_y0 + pill_h / 2), label, font=category_font, fill=hex_color, anchor='mm',
    )

    buffer = BytesIO()
    image.save(buffer, format='PNG')
    return ContentFile(buffer.getvalue(), name=f'{slugify(product_name)}.png')
=======
                    'image': img_path,
                }
            )
            
            # If the product already existed, update its image field to the generated mockup
            if not created and img_path:
                prod.image = img_path
                prod.save()

            if created:
                self.stdout.write(f'Product "{p_data["name"]}" created.')
                # Create a sample review for stock items
                if p_data['stock'] > 0:
                    Review.objects.get_or_create(
                        user=customer_user,
                        product=prod,
                        defaults={
                            'rating': 5,
                            'comment': f'This {prod.name} is absolutely amazing! Highly recommended!'
                        }
                    )
                    
        self.stdout.write(self.style.SUCCESS('Successfully seeded database with mock data.'))
>>>>>>> 021ec105b8c9f93eefcccfac1742372db2cb8173
