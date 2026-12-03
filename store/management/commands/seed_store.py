from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from store.models import Category, DEFAULT_SETTINGS, Product, SitePage, SiteSettings


CATEGORIES = [
    (
        "furniture",
        "Furniture",
        "Comfortable, enduring pieces for living, gathering, and making room to unwind.",
        "1600210492486-724fe5c67fb0",
    ),
    (
        "lighting",
        "Lighting",
        "Warm, considered lighting for slow mornings and softer evenings.",
        "1507473885765-e6ed057f782c",
    ),
    (
        "home-decor",
        "Home Décor",
        "Tactile objects, gentle colour, and thoughtful details for every room.",
        "1490312278390-ab64016e0aa9",
    ),
    (
        "kitchen-dining",
        "Kitchen & Dining",
        "Useful, beautiful essentials for everyday cooking and shared meals.",
        "1603199506016-b9a594b593c0",
    ),
    (
        "bedroom",
        "Bedroom",
        "Soft, restful layers and simple comforts for a more peaceful night.",
        "1616594039964-ae9021a400a0",
    ),
    (
        "storage-organization",
        "Storage & Organization",
        "Quietly practical storage that keeps everyday living in good order.",
        "1594620302200-9a762244a156",
    ),
]

# name, category slug, description, Unsplash photo id, price, stock,
# featured, bestseller, new arrival, compare-at price
PRODUCTS = [
    ("Linden Modular Sofa", "furniture", "A generously proportioned sofa with a supportive seat, tailored upholstery, and a relaxed silhouette for everyday lounging.", "1555041469-a586c61ea9bc", 64900, 5, True, True, False, 72900),
    ("Haven Lounge Chair", "furniture", "A softly upholstered accent chair with a deep seat and a timeless profile for reading corners and quiet conversations.", "pexels:39712412", 21900, 8, True, False, False, 24900),
    ("Rowan Oak Coffee Table", "furniture", "A low, solid-wood coffee table with a clean grain and generous surface for books, cups, and daily essentials.", "pexels:41196013", 18900, 11, False, True, False, None),
    ("Alder Round Side Table", "furniture", "A compact, easy-to-place side table with a warm finish, made to sit beside a favourite chair or sofa.", "pexels:40287716", 8900, 14, False, False, True, None),
    ("Mira Upholstered Dining Chair", "furniture", "A supportive dining chair with a softly curved back and durable upholstery, suited to long meals around the table.", "pexels:36718705", 12900, 9, True, False, False, None),
    ("Hearth Two-Seater Sofa", "furniture", "A compact two-seater with a welcoming profile and durable fabric, thoughtfully sized for apartments and intimate spaces.", "pexels:4846087", 48900, 4, False, True, False, 54900),
    ("Solace Accent Chair", "furniture", "A sculptural occasional chair with a comfortable seat and understated lines that bring an easy focal point to a room.", "pexels:33646085", 22900, 6, True, False, False, None),
    ("Milo Entryway Bench", "furniture", "A sturdy, versatile bench for the entry or foot of the bed, with a simple form that makes small spaces work harder.", "pexels:15676408", 13900, 7, False, False, True, None),

    ("Ember Ceramic Table Lamp", "lighting", "A glazed ceramic base and softly diffused shade create a warm reading light for bedside tables and living room corners.", "pexels:6053887", 7490, 12, True, True, False, 8490),
    ("Halo Brass Pendant Light", "lighting", "A refined pendant with a warm metal finish, designed to bring focused, inviting light above a dining table or kitchen island.", "1513506003901-1e6a229e2d15", 9990, 8, False, True, False, None),
    ("Dune Tripod Floor Lamp", "lighting", "A slender floor lamp with a balanced tripod base and a fabric shade for gentle ambient light beside a sofa.", "pexels:11850174", 14800, 6, True, False, False, 16900),
    ("Reed Wall Sconce", "lighting", "A compact wall light with a considered silhouette, ideal for adding a softer layer beside a bed or in a hallway.", "pexels:30120703", 5900, 13, False, False, True, None),
    ("Arc Sculptural Ceiling Light", "lighting", "A graceful ceiling fixture that pairs a clean profile with warm illumination for dining rooms and relaxed living spaces.", "pexels:40159043", 12900, 5, True, False, False, None),
    ("Luma Bedside Lamp", "lighting", "An easy-to-use bedside lamp with a warm glow and compact footprint, made for a restful end-of-day ritual.", "pexels:8369211", 6490, 11, False, False, True, None),
    ("Stillwater Pendant Light", "lighting", "A softly rounded pendant that brings calm, even light to a breakfast nook, entry, or reading space.", "pexels:12202390", 10900, 7, False, True, False, 12400),
    ("Sora Table Lamp", "lighting", "A sculptural table lamp with a softly diffused shade, bringing practical task light and a gentle evening atmosphere.", "pexels:35392792", 8290, 9, False, False, False, None),

    ("Olive Stoneware Vase", "home-decor", "Hand-finished stoneware with a quietly sculptural silhouette; subtle glaze variation makes each vase feel individual.", "pexels:29286721", 1890, 12, True, False, True, None),
    ("Sculpted Sand Bud Vase", "home-decor", "A petite, tactile bud vase for a single stem or a shelf on its own, finished in a soft, earthy glaze.", "pexels:19341648", 1290, 18, False, True, False, None),
    ("Morrow Carved Serving Bowl", "home-decor", "A hand-finished decorative bowl with a natural texture, equally at home on a console, coffee table, or dining surface.", "1578749556568-bc2c40e68b61", 2490, 10, True, False, False, 2890),
    ("Terra Tapered Planter", "home-decor", "A warm terracotta planter with a clean, tapered shape for bringing greenery to a sunny sill or quiet corner.", "pexels:31925625", 1790, 16, False, False, True, None),
    ("Quiet Hours Scented Candle", "home-decor", "A gentle cedar and fig fragrance in a reusable vessel, poured for an even burn and a calm evening at home.", "1603006905003-be475563bc59", 1290, 31, False, True, False, None),
    ("Soft Glow Candle Pair", "home-decor", "Two subtly scented candles with a clean, understated finish, ready for a dinner table or a slow night in.", "1602874801007-bd458bb1b8b6", 1590, 22, False, False, True, None),
    ("Meadow Framed Botanical Print", "home-decor", "A botanical-inspired wall print in a simple frame, selected to bring a quiet note of colour to a gallery wall.", "pexels:32106611", 3290, 8, True, False, False, None),
    ("Form Ceramic Sculptural Object", "home-decor", "A small sculptural accent in a considered form, made to add texture to a shelf, sideboard, or bedside table.", "pexels:28486231", 2190, 9, False, False, False, None),

    ("Everyday Stoneware Dinner Set", "kitchen-dining", "A coordinated stoneware set with a natural finish and durable everyday feel, made for relaxed meals and easy hosting.", "1603199506016-b9a594b593c0", 6490, 13, True, True, False, 7290),
    ("Gather Acacia Serving Board", "kitchen-dining", "A solid acacia board with a generous serving surface for bread, fruit, and sharing dishes at the table.", "pexels:18545156", 1890, 17, False, True, False, None),
    ("Sunday Cotton Table Runner", "kitchen-dining", "A relaxed cotton runner with a soft drape and natural texture that makes an everyday table feel considered.", "pexels:34232560", 1490, 20, False, False, True, None),
    ("Olive Oil Pourer Set", "kitchen-dining", "A pair of easy-pour bottles for oils and dressings, designed to keep kitchen counter essentials close at hand.", "pexels:26791665", 2290, 10, True, False, False, None),
    ("Linen Kitchen Towel Set", "kitchen-dining", "A set of absorbent, quick-drying kitchen towels in a calm neutral shade for daily cooking and clean-up.", "pexels:20523089", 1190, 25, False, False, True, None),
    ("Market Ceramic Fruit Bowl", "kitchen-dining", "A roomy ceramic bowl for seasonal fruit, serving, or keeping the kitchen counter beautifully useful.", "pexels:13788174", 1990, 15, False, True, False, None),
    ("Supper Salad Servers", "kitchen-dining", "A tactile pair of serving utensils with a comfortable grip, made for family-style salads and shared meals.", "pexels:6692143", 990, 19, False, False, False, None),
    ("Daily Glass Carafe", "kitchen-dining", "A clear glass carafe with an easy-pour shape for water at the table, bedside, or on a sunny afternoon.", "pexels:7518974", 1690, 12, True, False, False, None),

    ("Cloud Linen Duvet Cover", "bedroom", "A breathable linen duvet cover with a relaxed hand feel that softens beautifully and makes the bed feel inviting.", "1616594039964-ae9021a400a0", 8990, 7, True, True, False, 9990),
    ("Restful Cotton Sheet Set", "bedroom", "A smooth, breathable cotton sheet set in a versatile neutral shade, made for comfortable nights and easy care.", "1616486338812-3dadae4b4ace", 5490, 10, False, True, False, None),
    ("Moss Quilted Bedspread", "bedroom", "A softly quilted bedspread with light, even padding for an extra layer of comfort through changing seasons.", "1618221195710-dd6b41faaea6", 6990, 6, True, False, False, 7890),
    ("Daybreak Linen Cushion Pair", "bedroom", "Two relaxed linen cushion covers in a grounding shade, an easy way to add softness to the bed or reading chair.", "1616486029423-aaa4789e8c9a", 2490, 14, False, False, True, None),
    ("Still Morning Knit Throw", "bedroom", "A lightweight textured throw for the end of the bed, late-night reading, or an extra layer on cool mornings.", "1615874959474-d609969a20ed", 3290, 11, False, True, False, None),
    ("Willow Bedside Table", "bedroom", "A compact bedside table with a clean profile and practical surface for a lamp, book, and the small things kept close.", "1617325247661-675ab4b64ae2", 11900, 5, True, False, False, None),
    ("Ease Upholstered Headboard", "bedroom", "A softly padded headboard in durable neutral upholstery, designed to bring comfort and a finished feel to the bed.", "1631049307264-da0ec9d70304", 17900, 4, False, False, True, None),
    ("Quiet Night Linen Pillowcases", "bedroom", "A pair of breathable linen pillowcases with a relaxed finish that grows softer with every wash.", "1631049552057-403cdb8f0658", 1790, 18, False, False, True, None),

    ("Library Oak Bookcase", "storage-organization", "An open oak bookcase with practical shelving for books, ceramics, and the objects that make a room your own.", "pexels:8045884", 22900, 5, True, True, False, 25900),
    ("Tidy Woven Storage Basket", "storage-organization", "A handwoven basket with a sturdy shape for spare blankets, toys, or everyday essentials that deserve a place.", "pexels:21550127", 2490, 16, False, True, False, None),
    ("Haven Entryway Organizer", "storage-organization", "A considered entryway piece that keeps daily essentials together and helps make the first few minutes at home feel calmer.", "pexels:6487941", 8490, 8, True, False, False, None),
    ("Cedar Closet Storage Box", "storage-organization", "A lidded storage box with a warm natural finish for keeping linens and seasonal accessories neatly tucked away.", "pexels:13427763", 3290, 12, False, False, True, None),
    ("Open Shelf Display Unit", "storage-organization", "A versatile open shelf for books, plants, and curated objects, with a simple profile that suits living spaces and bedrooms.", "pexels:30947329", 14900, 6, True, False, False, 16900),
    ("Calm Corner Floating Shelf", "storage-organization", "A streamlined floating shelf for making useful display space in a hallway, bedroom, or reading nook.", "pexels:6851831", 3490, 10, False, False, True, None),
    ("Stackable Oak Storage Crate", "storage-organization", "A sturdy wooden crate for flexible storage, from pantry supplies to craft materials and everyday household odds and ends.", "1618220179428-22790b461013", 2790, 15, False, True, False, None),
    ("Everyday Wardrobe Organizer", "storage-organization", "A practical wardrobe organizer with clear compartments for keeping folded garments and accessories easy to find.", "pexels:5008418", 2190, 9, False, False, True, None),
]

LEGACY_IMAGE_IDS = {
    "haven-lounge-chair": "1567538096630-e0c55bd6374c",
    "rowan-oak-coffee-table": "1598300056393-4aac492f4344",
    "alder-round-side-table": "1493663284031-b7e3aefcae8e",
    "mira-upholstered-dining-chair": "1540574163026-643ea20ade25",
    "hearth-two-seater-sofa": "1538688423619-a81d3f23454b",
    "solace-accent-chair": "1600607687939-ce8a6c25118c",
    "milo-entryway-bench": "1494438639946-1ebd1d20bf85",
    "ember-ceramic-table-lamp": "1507473885765-e6ed057f782c",
    "dune-tripod-floor-lamp": "1499933374294-4584851497cc",
    "reed-wall-sconce": "1519710164239-da123dc03ef4",
    "arc-sculptural-ceiling-light": "1543198126-a8ad8e47fb22",
    "luma-bedside-lamp": "1524484485831-a92ffc0de03f",
    "stillwater-pendant-light": "1554995207-c18c203602cb",
    "sora-table-lamp": "1586023492125-27b2c045efd7",
    "olive-stoneware-vase": "1578500494198-246f612d3b3d",
    "sculpted-sand-bud-vase": "1490312278390-ab64016e0aa9",
    "terra-tapered-planter": "1610701596007-11502861dcfa",
    "meadow-framed-botanical-print": "1618221195710-dd6b41faaea6",
    "form-ceramic-sculptural-object": "1616486029423-aaa4789e8c9a",
    "gather-acacia-serving-board": "1556911220-bff31c812dba",
    "sunday-cotton-table-runner": "1556912172-45b7abe8b7e1",
    "olive-oil-pourer-set": "1495521821757-a1efb6729352",
    "linen-kitchen-towel-set": "1556911220-e15b29be8c8f",
    "market-ceramic-fruit-bowl": "1498837167922-ddd27525d352",
    "supper-salad-servers": "1547592180-85f173990554",
    "daily-glass-carafe": "1556911261-6bd341186b2f",
    "library-oak-bookcase": "1594620302200-9a762244a156",
    "tidy-woven-storage-basket": "1600566753190-17f0baa2a6c3",
    "haven-entryway-organizer": "1600210492486-724fe5c67fb0",
    "cedar-closet-storage-box": "1595428774223-ef52624120d2",
    "open-shelf-display-unit": "1600566753086-00f18fb6b3ea",
    "calm-corner-floating-shelf": "1600607687920-4e2a09cf159d",
    "everyday-wardrobe-organizer": "1586023492125-27b2c045efd7",
}

LEGACY_ABOUT_CONTENT = "AuraNest is a considered collection of objects for everyday living. We believe home is not a finished thing, but a feeling you make — slowly, thoughtfully, and entirely your own.\n\nWe seek out thoughtful materials, enduring forms, and the makers who give each piece its character. Nothing here is chosen in a hurry."
PAGES = {
    "about": ("A little about us", "AuraNest brings together considered pieces for everyday living. We believe home is a feeling shaped by the objects, textures, and small rituals that make a space your own.\n\nOur collection favours thoughtful materials and enduring forms, chosen to make daily life feel a little more at ease."),
    "privacy": ("Privacy policy", "We collect only the information needed to fulfil orders, support your account, and improve your experience. We do not sell your personal information.\n\nYou may request access, correction, or deletion of your personal data by contacting hello@auranest.in. We use secure payment providers and do not store card details."),
    "terms": ("Terms & conditions", "Orders are subject to product availability and confirmation. Prices are shown in Indian rupees and may be updated without notice. Delivery timelines are estimates and may vary by location.\n\nPlease contact our support team about returns, damaged items, or any concern with your order. These terms are governed by applicable Indian law."),
}


def image_url(photo_id, width):
    return f"https://images.unsplash.com/photo-{photo_id}?auto=format&fit=crop&w={width}&q=85"

def product_image(photo_ref, width):
    if photo_ref.startswith("pexels:"):
        photo_id = photo_ref.removeprefix("pexels:")
        return f"https://images.pexels.com/photos/{photo_id}/pexels-photo-{photo_id}.jpeg?auto=compress&cs=tinysrgb&w={width}"
    return image_url(photo_ref, width)


class Command(BaseCommand):
    help = "Create the six AuraNest categories and 48-product catalog without duplicating existing seed records."

    @transaction.atomic
    def handle(self, *args, **options):
        settings_record = SiteSettings.current()
        updated_settings = {**DEFAULT_SETTINGS, **settings_record.data}
        for field, previous_values in [
            ("primary_color", {"#59624b", "#a85d48"}),
            ("accent_color", {"#d8d5c9", "#ead8ca"}),
            ("background_color", {"#f8f6f1", "#fbf8f3"}),
        ]:
            if updated_settings.get(field) in previous_values:
                updated_settings[field] = DEFAULT_SETTINGS[field]
        navigation_links = updated_settings.get("navigation_links")
        if isinstance(navigation_links, list) and not any(
            isinstance(link, dict) and link.get("url") == "/contact"
            for link in navigation_links
        ):
            updated_settings["navigation_links"] = [
                *navigation_links,
                {"label": "Contact Us", "url": "/contact"},
            ]
        social_links = updated_settings.get("social_links")
        if isinstance(social_links, dict):
            social_links = {**social_links}
            if social_links.get("instagram") == "https://www.instagram.com/":
                social_links["instagram"] = ""
            for network in DEFAULT_SETTINGS["social_links"]:
                social_links.setdefault(network, "")
            if social_links != updated_settings["social_links"]:
                updated_settings["social_links"] = social_links
        if updated_settings != settings_record.data:
            settings_record.data = updated_settings
            settings_record.save(update_fields=["data", "updated_at"])

        category_map = {}
        for position, (slug, name, description, photo_id) in enumerate(CATEGORIES):
            category, _ = Category.objects.get_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "description": description,
                    "image": image_url(photo_id, 1100),
                    "position": position,
                    "is_visible": True,
                },
            )
            category_map[slug] = category

        for (
            name,
            category_slug,
            description,
            photo_id,
            price,
            stock,
            featured,
            bestseller,
            new_arrival,
            compare_at_price,
        ) in PRODUCTS:
            product_slug = slugify(name)
            image = product_image(photo_id, 1000)
            product, created = Product.objects.get_or_create(
                slug=product_slug,
                defaults={
                    "name": name,
                    "category": category_map[category_slug],
                    "description": description,
                    "image": image,
                    "price": price,
                    "compare_at_price": compare_at_price,
                    "stock": stock,
                    "is_visible": True,
                    "is_featured": featured,
                    "is_bestseller": bestseller,
                    "is_new_arrival": new_arrival,
                    "badge": "Bestseller" if bestseller else "New arrival" if new_arrival else "Featured" if featured else "",
                },
            )
            previous_image_id = LEGACY_IMAGE_IDS.get(product_slug)
            if not created and previous_image_id and product.image == image_url(previous_image_id, 1000):
                product.image = image
                product.save(update_fields=["image"])

        for slug, (title, content) in PAGES.items():
            page, created = SitePage.objects.get_or_create(slug=slug, defaults={"title": title, "content": content})
            if slug == "about" and not created and page.content == LEGACY_ABOUT_CONTENT:
                page.content = content
                page.save(update_fields=["content"])

        self.stdout.write(self.style.SUCCESS("AuraNest catalog is ready: 6 categories and 48 products."))
