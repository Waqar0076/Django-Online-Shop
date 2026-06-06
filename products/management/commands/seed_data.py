from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from products.models import Category, Product, Review
from django.utils.text import slugify

class Command(BaseCommand):
    """
    Management command to populate database tables with initial test records.
    Sets up default admin, test customer, categories, products, and reviews.
    """
    help = 'Seeds database with categories, products, a customer user, and a superuser.'

    def handle(self, *args, **kwargs):
        self.stdout.write('Starting database seed...')
        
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
            )
            category_objects[cat_name] = cat
            if created:
                self.stdout.write(f'Category "{cat_name}" created.')
                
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

            prod, created = Product.objects.get_or_create(
                name=p_data['name'],
                defaults={
                    'category': cat,
                    'description': p_data['description'],
                    'price': p_data['price'],
                    'stock': p_data['stock'],
                    'slug': slugify(p_data['name']),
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
