"""Bangla translations applied to locale/bn/LC_MESSAGES/django.po.

    uv run python scripts/bn_translations.py      (then: uv run manage.py i18n_sync)

The .po file is the source of truth once reviewed; this script only fills empty entries, so
edits made directly in the .po (for example by a translator) are never overwritten.
Keys ending in "…" match any msgid that starts with the text before it.
Brand names stay in Latin script.
"""

from pathlib import Path

from babel.messages.pofile import read_po, write_po

PO = Path(__file__).resolve().parents[1] / "locale" / "bn" / "LC_MESSAGES" / "django.po"

T = {
    # --- errors and general -----------------------------------------------------------
    "Not allowed": "অনুমতি নেই",
    "You don't have access to this page.": "এই পাতায় আপনার প্রবেশাধিকার নেই।",
    "Back to home": "হোমে ফিরে যান",
    "Page not found": "পাতাটি পাওয়া যায়নি",
    "We couldn't find that page.": "আমরা পাতাটি খুঁজে পাইনি।",
    "Mimy's Touchup": "Mimy's Touchup",
    "Ferry": "Ferry",
    "by Mimy's Touchup": "Mimy's Touchup-এর",
    "Mimy's Touchup. All rights reserved.": "Mimy's Touchup। সর্বস্বত্ব সংরক্ষিত।",
    "Skip to content": "মূল বিষয়ে যান",
    "Bridal makeup, henna and hairstyling in Mymensingh, Nakla and Sherpur.":
        "ময়মনসিংহ, নকলা ও শেরপুরে ব্রাইডাল মেকআপ, মেহেদি ও হেয়ারস্টাইল।",
    "Save": "সংরক্ষণ করুন",
    "Email": "ইমেইল",
    "Name": "নাম",
    "All": "সব",
    "Breadcrumb": "অবস্থান",
    "Main": "প্রধান",
    "Footer": "ফুটার",
    "Language": "ভাষা",
    "English": "ইংরেজি",
    "Bangla": "বাংলা",
    "Menu": "মেনু",
    "Home": "হোম",
    "Explore": "ঘুরে দেখুন",
    "optional": "ঐচ্ছিক",
    "From": "শুরু",
    "Cancel": "বাতিল",
    "Confirm": "নিশ্চিত করুন",

    # --- navigation -------------------------------------------------------------------
    "Services": "সেবাসমূহ",
    "Portfolio": "পোর্টফোলিও",
    "Availability": "খালি তারিখ",
    "Ferry boutique": "Ferry বুটিক",
    "About": "পরিচিতি",
    "Contact": "যোগাযোগ",
    "Contact page": "যোগাযোগ পাতা",
    "Get in touch": "যোগাযোগ করুন",
    "Contact us": "যোগাযোগ করুন",
    "Sign in": "সাইন ইন",
    "Sign out": "সাইন আউট",
    "My account": "আমার অ্যাকাউন্ট",
    "Dashboard": "ড্যাশবোর্ড",
    "Bridal beauty": "ব্রাইডাল সৌন্দর্য",
    "We travel to": "আমরা যেখানে যাই",

    # --- home -------------------------------------------------------------------------
    "Bridal makeup · Henna · Hairstyling": "ব্রাইডাল মেকআপ · মেহেদি · হেয়ারস্টাইল",
    "Timeless bridal beauty, made personal.": "চিরন্তন ব্রাইডাল সৌন্দর্য, একান্ত আপনার মতো করে।",
    "Mimy creates soft, lasting bridal looks for your wedding, holud, reception and every "
    "celebration around it, in her studio or at your venue.":
        "বিয়ে, গায়ে হলুদ, রিসেপশন আর এর চারপাশের প্রতিটি আয়োজনের জন্য মিমি তৈরি করেন কোমল, "
        "দীর্ঘস্থায়ী ব্রাইডাল লুক, তাঁর স্টুডিওতে অথবা আপনার অনুষ্ঠানস্থলে।",
    "Check availability": "খালি তারিখ দেখুন",
    "View portfolio": "পোর্টফোলিও দেখুন",
    "Studio appointments, or we travel to": "স্টুডিওতে অ্যাপয়েন্টমেন্ট, অথবা আমরা যাই",
    "For the bride and her people": "কনে ও তাঁর প্রিয়জনদের জন্য",
    "All services": "সব সেবা",
    "How booking works": "যেভাবে বুকিং হয়",
    "Simple, personal and confirmed by Mimy": "সহজ, ব্যক্তিগত এবং মিমির নিশ্চিতকরণসহ",
    "Send an enquiry": "অনুসন্ধান পাঠান",
    "Pick a date, the services you need and whether you'd like the studio or your venue.":
        "তারিখ, প্রয়োজনীয় সেবা এবং স্টুডিও নাকি আপনার অনুষ্ঠানস্থল, তা বেছে নিন।",
    "Get your quote": "কোটেশন নিন",
    "Mimy reviews timing and travel, then sends a clear quote. Ask questions in your private "
    "chat.": "মিমি সময় ও যাতায়াত দেখে একটি স্পষ্ট কোটেশন পাঠাবেন। আপনার ব্যক্তিগত চ্যাটে "
             "প্রশ্ন করুন।",
    "Accept and relax": "গ্রহণ করুন, নিশ্চিন্ত থাকুন",
    "Accept the quote and Mimy confirms your booking. No deposit is needed.":
        "কোটেশন গ্রহণ করলে মিমি আপনার বুকিং নিশ্চিত করবেন। কোনো অগ্রিম লাগবে না।",
    "Recent work": "সাম্প্রতিক কাজ",
    "See the full portfolio": "পুরো পোর্টফোলিও দেখুন",
    "Also from Mimy": "মিমির আরেকটি আয়োজন",
    "Sarees, kurtis and women's outfits: ready to wear, preorder or made to your "
    "measurements. Delivered across Bangladesh.":
        "শাড়ি, কুর্তি ও মেয়েদের পোশাক: রেডি, প্রি-অর্ডার বা আপনার মাপে তৈরি। সারা বাংলাদেশে "
        "ডেলিভারি।",
    "Visit Ferry": "Ferry-তে যান",
    "Bridal makeup, henna and hairstyling in the studio or at your venue. Ferry is our "
    "boutique for sarees, kurtis and women's outfits.":
        "স্টুডিওতে বা আপনার অনুষ্ঠানস্থলে ব্রাইডাল মেকআপ, মেহেদি ও হেয়ারস্টাইল। Ferry আমাদের "
        "শাড়ি, কুর্তি ও মেয়েদের পোশাকের বুটিক।",

    # --- about ------------------------------------------------------------------------
    "Hello, I'm Mimy.": "আমি মিমি।",
    "I'm a bridal makeup artist based in Mymensingh. I believe a bride should look like the "
    "most radiant version of herself: polished, comfortable and camera-ready from the first "
    "photo to the last dance.":
        "আমি ময়মনসিংহের একজন ব্রাইডাল মেকআপ আর্টিস্ট। আমি বিশ্বাস করি, কনেকে দেখাবে তাঁর "
        "সবচেয়ে উজ্জ্বল রূপে: পরিপাটি, স্বচ্ছন্দ এবং প্রথম ছবি থেকে শেষ মুহূর্ত পর্যন্ত "
        "ক্যামেরার জন্য প্রস্তুত।",
    "Every look starts with a conversation about your outfit, your skin and the feel of your "
    "day. I work in my studio or travel to your venue, and I keep each booking personal by "
    "working with one bride at a time.":
        "প্রতিটি লুক শুরু হয় আপনার পোশাক, ত্বক আর দিনটির আবহ নিয়ে আলাপ দিয়ে। আমি স্টুডিওতে "
        "কাজ করি অথবা আপনার অনুষ্ঠানস্থলে যাই, আর একবারে একজন কনের সাথেই কাজ করে প্রতিটি "
        "বুকিংকে ব্যক্তিগত রাখি।",
    "Ferry, my boutique, grew out of the same love for celebrations: sarees, kurtis and "
    "outfits chosen and made with care.":
        "উৎসবের প্রতি একই ভালোবাসা থেকে আমার বুটিক Ferry-র জন্ম: যত্ন করে বাছাই ও তৈরি করা "
        "শাড়ি, কুর্তি ও পোশাক।",
    "Explore services": "সেবাগুলো দেখুন",
    "Portrait of Mimy (photo coming soon)": "মিমির ছবি (শীঘ্রই আসছে)",
    "Where": "কোথায়",
    "Studio, or your venue in": "স্টুডিও, অথবা আপনার অনুষ্ঠানস্থল:",
    "Languages": "ভাষা",
    "Bangla and English": "বাংলা ও ইংরেজি",
    "Makeup, henna and hairstyling": "মেকআপ, মেহেদি ও হেয়ারস্টাইল",

    # --- contact ----------------------------------------------------------------------
    "Let's plan your look": "চলুন আপনার লুক পরিকল্পনা করি",
    "The quickest way to book is to check a date and send an enquiry from your account, so "
    "your details, quote and chat stay in one private place. You can also reach us directly.":
        "বুকিংয়ের সবচেয়ে সহজ উপায় হলো তারিখ দেখে আপনার অ্যাকাউন্ট থেকে অনুসন্ধান পাঠানো, "
        "যাতে আপনার তথ্য, কোটেশন ও চ্যাট এক জায়গায় গোপন থাকে। সরাসরিও যোগাযোগ করতে পারেন।",
    "Book an appointment": "অ্যাপয়েন্টমেন্ট নিন",
    "See which dates are open, then send your enquiry.":
        "কোন তারিখ খালি দেখে নিন, তারপর অনুসন্ধান পাঠান।",
    "Message us": "মেসেজ করুন",
    "Call": "কল করুন",
    "Phone and messaging links will be added soon.": "ফোন ও মেসেজিং লিংক শীঘ্রই যোগ করা হবে।",
    "Studio and travel": "স্টুডিও ও যাতায়াত",
    "Travel is quoted individually and added to your quote.":
        "যাতায়াত খরচ আলাদাভাবে হিসাব করে আপনার কোটেশনে যোগ করা হয়।",

    # --- services ---------------------------------------------------------------------
    "Prices below are starting points. Your quote depends on the number of people, timing and "
    "travel, and Mimy confirms it with you before anything is booked.":
        "নিচের দামগুলো শুরুর দাম। আপনার কোটেশন নির্ভর করে মানুষের সংখ্যা, সময় ও যাতায়াতের "
        "ওপর, এবং বুকিংয়ের আগে মিমি আপনার সাথে তা নিশ্চিত করবেন।",
    "Services will be listed here soon.": "সেবাগুলো শীঘ্রই এখানে দেওয়া হবে।",
    "Starting from": "শুরু",
    "What's included": "যা থাকছে",
    "Studio or your venue": "স্টুডিও বা আপনার অনুষ্ঠানস্থল",
    "At your venue": "আপনার অনুষ্ঠানস্থলে",
    "In the studio": "স্টুডিওতে",
    "Typical time": "সাধারণ সময়",
    "Travel to": "যাতায়াত:",
    "is quoted individually.": "আলাদাভাবে হিসাব করা হয়।",
    "Ask a question": "প্রশ্ন করুন",
    ("About %(minutes)s minute", "About %(minutes)s minutes"):
        ("প্রায় %(minutes)s মিনিট", "প্রায় %(minutes)s মিনিট"),

    # --- portfolio --------------------------------------------------------------------
    "Brides, guests and celebrations": "কনে, অতিথি ও উৎসব",
    "Filter by service": "সেবা অনুযায়ী দেখুন",
    "New photos are on the way.": "নতুন ছবি আসছে।",

    # --- availability -----------------------------------------------------------------
    "Previous month": "আগের মাস",
    "Next month": "পরের মাস",
    "Availability for": "খালি তারিখ:",
    "Available to enquire": "অনুসন্ধান করা যাবে",
    "Some times taken": "কিছু সময় বুকড",
    "Unavailable": "খালি নেই",
    "Not bookable": "বুক করা যাবে না",
    "Find your date": "আপনার তারিখ খুঁজুন",
    "Open dates can be requested. Your booking is only confirmed after Mimy reviews your "
    "enquiry and you accept the quote.":
        "খালি তারিখের জন্য অনুরোধ করা যাবে। মিমি আপনার অনুসন্ধান দেখার পর এবং আপনি কোটেশন "
        "গ্রহণ করলেই কেবল বুকিং নিশ্চিত হয়।",
    "Online enquiries open soon": "অনলাইন অনুসন্ধান শীঘ্রই চালু হবে",
    "Until then, message us with your date and the services you need.":
        "ততদিন পর্যন্ত আপনার তারিখ ও প্রয়োজনীয় সেবা জানিয়ে আমাদের মেসেজ করুন।",

    # --- Ferry ------------------------------------------------------------------------
    "Sarees, kurtis and women's outfits from Ferry, delivered across Bangladesh.":
        "Ferry থেকে শাড়ি, কুর্তি ও মেয়েদের পোশাক, সারা বাংলাদেশে ডেলিভারি।",
    "Shop": "শপ",
    "Cart": "কার্ট",
    "Your cart": "আপনার কার্ট",
    "Your cart is empty.": "আপনার কার্ট খালি।",
    "Online ordering opens in the next release. You'll be able to build a cart as a guest, "
    "then check out or share it with us on WhatsApp or Messenger.":
        "অনলাইন অর্ডার পরবর্তী সংস্করণে চালু হবে। তখন অতিথি হিসেবেই কার্ট সাজাতে পারবেন, "
        "তারপর চেকআউট করতে বা WhatsApp কিংবা Messenger-এ আমাদের পাঠাতে পারবেন।",
    "Continue shopping": "কেনাকাটা চালিয়ে যান",
    "Colour, craft and comfort for every occasion.": "প্রতিটি উপলক্ষের জন্য রং, কারুকাজ ও আরাম।",
    "Sarees, kurtis and women's outfits: ready to wear, preorder or custom made to your "
    "measurements. Delivered across Bangladesh.":
        "শাড়ি, কুর্তি ও মেয়েদের পোশাক: রেডি, প্রি-অর্ডার বা আপনার মাপে বিশেষভাবে তৈরি। সারা "
        "বাংলাদেশে ডেলিভারি।",
    "Ready stock": "রেডি স্টক",
    "Preorder": "প্রি-অর্ডার",
    "Custom made": "মাপমতো তৈরি",
    "Nationwide delivery": "সারা দেশে ডেলিভারি",
    "Shop the collection": "কালেকশন দেখুন",
    "Filter by category": "ধরন অনুযায়ী দেখুন",
    "How ordering works": "যেভাবে অর্ডার হয়",
    "Online checkout opens in the next release. Until then, message us about any piece.":
        "অনলাইন চেকআউট পরবর্তী সংস্করণে চালু হবে। ততদিন যেকোনো পোশাকের জন্য আমাদের মেসেজ করুন।",
    "Ready and preorder": "রেডি ও প্রি-অর্ডার",
    "Choose size and colour, then check out or share your cart with us on WhatsApp or "
    "Messenger.": "সাইজ ও রং বেছে নিন, তারপর চেকআউট করুন বা WhatsApp কিংবা Messenger-এ "
                  "আপনার কার্ট আমাদের পাঠান।",
    "Send your measurements and reference photos. We confirm specs, lead time and price in a "
    "quote before we start.": "আপনার মাপ ও রেফারেন্স ছবি পাঠান। কাজ শুরুর আগে আমরা কোটেশনে "
                              "বিবরণ, সময় ও দাম নিশ্চিত করি।",
    "New pieces are on the way.": "নতুন পোশাক আসছে।",
    "Lead time": "তৈরির সময়",
    ("product stock", "Availability"): "প্রাপ্যতা",
    "Delivery": "ডেলিভারি",
    "Nationwide; fee by area, shown at checkout": "সারা দেশে; এলাকাভেদে চার্জ, চেকআউটে দেখানো হবে",
    "Made to your measurements": "আপনার মাপে তৈরি",
    "We'll ask for these when you order:": "অর্ডারের সময় আমরা যেগুলো জানতে চাইব:",
    "Add to cart": "কার্টে যোগ করুন",
    "Online ordering opens in the next release. Message us to order this piece now.":
        "অনলাইন অর্ডার পরবর্তী সংস্করণে চালু হবে। এখনই অর্ডার করতে আমাদের মেসেজ করুন।",
    "Ask on WhatsApp": "WhatsApp-এ জিজ্ঞেস করুন",
    "You may also like": "আপনার পছন্দ হতে পারে",
    "Sarees": "শাড়ি",
    "Kurtis": "কুর্তি",
    "Women's outfits": "মেয়েদের পোশাক",
    "Size": "সাইজ",
    "Colour": "রং",
    "Fabric": "কাপড়",
    "Stitching": "সেলাই",
    "inches": "ইঞ্চি",
    "centimetres": "সেন্টিমিটার",

    # --- beauty choices ---------------------------------------------------------------
    "Makeup": "মেকআপ",
    "Henna": "মেহেদি",
    "Hairstyling": "হেয়ারস্টাইল",
    "Calendar block": "ক্যালেন্ডার ব্লক",
    "Appointment": "অ্যাপয়েন্টমেন্ট",

    # --- account ----------------------------------------------------------------------
    "Account": "অ্যাকাউন্ট",
    "Profile": "প্রোফাইল",
    "Enquiries": "অনুসন্ধান",
    "Orders": "অর্ডার",
    "Messages": "মেসেজ",
    "Invoices": "ইনভয়েস",
    "Change password": "পাসওয়ার্ড পরিবর্তন",
    "No enquiries yet": "এখনো কোনো অনুসন্ধান নেই",
    "Beauty enquiries, quotes and booking confirmations will appear here once online enquiries "
    "open.": "অনলাইন অনুসন্ধান চালু হলে আপনার অনুসন্ধান, কোটেশন ও বুকিং নিশ্চিতকরণ এখানে দেখা "
             "যাবে।",
    "No invoices yet": "এখনো কোনো ইনভয়েস নেই",
    "Invoices are issued when a booking is confirmed or an order is placed. You'll be able to "
    "view and print them here.": "বুকিং নিশ্চিত হলে বা অর্ডার দিলে ইনভয়েস দেওয়া হয়। আপনি এখানে "
                                 "সেগুলো দেখতে ও প্রিন্ট করতে পারবেন।",
    "No conversations yet": "এখনো কোনো কথোপকথন নেই",
    "Each enquiry or order gets its own private chat with Mimy. Your past chats will be listed "
    "here.": "প্রতিটি অনুসন্ধান বা অর্ডারের জন্য মিমির সাথে আলাদা ব্যক্তিগত চ্যাট থাকে। আপনার "
             "আগের চ্যাটগুলো এখানে দেখা যাবে।",
    "No orders yet": "এখনো কোনো অর্ডার নেই",
    "Ferry orders and custom requests will appear here once online ordering opens.":
        "অনলাইন অর্ডার চালু হলে Ferry-র অর্ডার ও কাস্টম অনুরোধ এখানে দেখা যাবে।",
    "Welcome, %(name)s": "স্বাগতম, %(name)s",
    "Your enquiries, orders, chats and invoices will all live here.":
        "আপনার অনুসন্ধান, অর্ডার, চ্যাট ও ইনভয়েস সব এখানেই থাকবে।",
    "Your details": "আপনার তথ্য",
    "Your details were saved.": "আপনার তথ্য সংরক্ষণ করা হয়েছে।",
    "Full name": "পূর্ণ নাম",
    "Contact phone": "যোগাযোগের ফোন",
    "Bangladeshi mobile number, e.g. 01712 345678": "বাংলাদেশি মোবাইল নম্বর, যেমন 01712 345678",
    "Preferred language": "পছন্দের ভাষা",
    "Customer": "গ্রাহক",
    "Business manager": "ব্যবসা ব্যবস্থাপক",
    "Owner": "মালিক",

    # --- model field names (system admin) ---------------------------------------------
    "email address": "ইমেইল ঠিকানা",
    "full name": "পূর্ণ নাম",
    "contact phone": "যোগাযোগের ফোন",
    "role": "ভূমিকা",
    "user": "ব্যবহারকারী",
    "users": "ব্যবহারকারীরা",
    "preferred language": "পছন্দের ভাষা",
    "WhatsApp number": "WhatsApp নম্বর",
    "city": "শহর",
    "customer profile": "গ্রাহক প্রোফাইল",
    "customer profiles": "গ্রাহক প্রোফাইল",
    "name (English)": "নাম (ইংরেজি)",
    "name (Bangla)": "নাম (বাংলা)",
    "tagline (English)": "ট্যাগলাইন (ইংরেজি)",
    "tagline (Bangla)": "ট্যাগলাইন (বাংলা)",
    "contact email": "যোগাযোগের ইমেইল",
    "International format without +, e.g. 8801XXXXXXXXX":
        "+ ছাড়া আন্তর্জাতিক ফরম্যাটে, যেমন 8801XXXXXXXXX",
    "Messenger link": "Messenger লিংক",
    "Facebook page": "Facebook পেজ",
    "Instagram profile": "Instagram প্রোফাইল",
    "studio address (English)": "স্টুডিওর ঠিকানা (ইংরেজি)",
    "studio address (Bangla)": "স্টুডিওর ঠিকানা (বাংলা)",
    "active": "সক্রিয়",
    "business": "ব্যবসা",
    "businesses": "ব্যবসা",

    # --- dashboard --------------------------------------------------------------------
    "Role": "ভূমিকা",
    "you": "আপনি",
    "Role for": "ভূমিকা:",
    "Nobody yet.": "এখনো কেউ নেই।",
    "Staff": "স্টাফ",
    "Overview": "সারসংক্ষেপ",
    "Roles": "ভূমিকা",
    "System admin": "সিস্টেম অ্যাডমিন",
    "Both businesses at a glance.": "দুই ব্যবসার এক নজরে চিত্র।",
    "Coming in later releases": "পরবর্তী সংস্করণে আসছে",
    "Only the owner can change roles. Every change is recorded in the audit log.":
        "শুধু মালিক ভূমিকা পরিবর্তন করতে পারেন। প্রতিটি পরিবর্তন অডিট লগে লেখা থাকে।",
    "Recent customers": "সাম্প্রতিক গ্রাহক",
    "Recent role changes": "সাম্প্রতিক ভূমিকা পরিবর্তন",
    "No role changes yet.": "এখনো কোনো ভূমিকা পরিবর্তন হয়নি।",
    "This screen is part of a later milestone. Content such as services, portfolio photos and "
    "Ferry products can be edited in the system admin for now.":
        "এই পাতাটি পরবর্তী ধাপে আসবে। আপাতত সেবা, পোর্টফোলিওর ছবি ও Ferry-র পণ্য সিস্টেম "
        "অ্যাডমিনে সম্পাদনা করা যাবে।",
    "Open system admin": "সিস্টেম অ্যাডমিন খুলুন",
    "Inbox": "ইনবক্স",
    "Beauty release": "বিউটি সংস্করণ",
    "Calendar": "ক্যালেন্ডার",
    "Edit in system admin for now": "আপাতত সিস্টেম অ্যাডমিনে সম্পাদনা করুন",
    "Catalogue": "ক্যাটালগ",
    "Ferry commerce release": "Ferry কমার্স সংস্করণ",
    "Payments": "পেমেন্ট",
    "Reviews": "রিভিউ",
    "Business tools release": "বিজনেস টুলস সংস্করণ",
    "Promotions": "প্রমোশন",
    "Expenses": "খরচ",
    "Reports": "রিপোর্ট",
    "Published services": "প্রকাশিত সেবা",
    "Portfolio photos": "পোর্টফোলিওর ছবি",
    "Listed Ferry products": "তালিকাভুক্ত Ferry পণ্য",
    "Customers": "গ্রাহক",
    "Active calendar blocks": "সক্রিয় ক্যালেন্ডার ব্লক",
    "Choose a valid role.": "একটি সঠিক ভূমিকা বেছে নিন।",
    "You can't change your own role.": "আপনি নিজের ভূমিকা পরিবর্তন করতে পারবেন না।",
    "Role updated for %(email)s.": "%(email)s-এর ভূমিকা হালনাগাদ হয়েছে।",

    # --- allauth: pages and forms ------------------------------------------------------
    "Sign In": "সাইন ইন",
    "Sign Out": "সাইন আউট",
    "Sign Up": "সাইন আপ",
    "Signup": "সাইন আপ",
    "If you have not created an account yet, then please %(link)ssign up%(end_link)s first.":
        "এখনো অ্যাকাউন্ট না থাকলে আগে %(link)sসাইন আপ%(end_link)s করুন।",
    "Already have an account? Then please %(link)ssign in%(end_link)s.":
        "আগে থেকেই অ্যাকাউন্ট আছে? তাহলে %(link)sসাইন ইন%(end_link)s করুন।",
    "Sign in with a passkey": "পাসকি দিয়ে সাইন ইন",
    "Send me a sign-in code": "আমাকে সাইন-ইন কোড পাঠান",
    "Sign up using a passkey": "পাসকি দিয়ে সাইন আপ",
    "Are you sure you want to sign out?": "আপনি কি সাইন আউট করতে চান?",
    "Verify Your Email Address": "আপনার ইমেইল ঠিকানা যাচাই করুন",
    "We have sent an email to you for verification. Follow the link provided to finalize the…":
        "যাচাইয়ের জন্য আমরা আপনাকে একটি ইমেইল পাঠিয়েছি। সাইন আপ সম্পন্ন করতে ইমেইলের লিংকটি "
        "অনুসরণ করুন। মূল ইনবক্সে না পেলে স্প্যাম ফোল্ডার দেখুন। কয়েক মিনিটের মধ্যে না পেলে "
        "আমাদের সাথে যোগাযোগ করুন।",
    "Confirm Email Address": "ইমেইল ঠিকানা নিশ্চিত করুন",
    'Please confirm that <a href="mailto:%(email)s">%(email)s</a> is an email address for user '
    "%(user_display)s.": 'অনুগ্রহ করে নিশ্চিত করুন যে <a href="mailto:%(email)s">%(email)s</a> '
                         "ব্যবহারকারী %(user_display)s-এর ইমেইল ঠিকানা।",
    "Unable to confirm %(email)s because it is already confirmed by a different account.":
        "%(email)s নিশ্চিত করা যায়নি, কারণ এটি অন্য একটি অ্যাকাউন্টে ইতিমধ্যে নিশ্চিত করা আছে।",
    "This email confirmation link expired or is invalid. Please <a href=\"%(email_url)s\">issue "
    "a new email confirmation request</a>.":
        'এই নিশ্চিতকরণ লিংকের মেয়াদ শেষ বা এটি অবৈধ। অনুগ্রহ করে <a href="%(email_url)s">নতুন '
        "নিশ্চিতকরণ অনুরোধ</a> পাঠান।",
    "Password Reset": "পাসওয়ার্ড রিসেট",
    "Forgotten your password? Enter your email address below, and we'll send you an email "
    "allowing you to reset it.": "পাসওয়ার্ড ভুলে গেছেন? নিচে আপনার ইমেইল ঠিকানা দিন, আমরা "
                                 "পাসওয়ার্ড রিসেটের জন্য একটি ইমেইল পাঠাব।",
    "Reset My Password": "আমার পাসওয়ার্ড রিসেট করুন",
    "Please contact us if you have any trouble resetting your password.":
        "পাসওয়ার্ড রিসেট করতে সমস্যা হলে আমাদের সাথে যোগাযোগ করুন।",
    "We have sent you an email. If you have not received it please check your spam folder. "
    "Otherwise contact us if you do not receive it in a few minutes.":
        "আমরা আপনাকে একটি ইমেইল পাঠিয়েছি। না পেলে স্প্যাম ফোল্ডার দেখুন। কয়েক মিনিটের মধ্যে না "
        "পেলে আমাদের সাথে যোগাযোগ করুন।",
    "Change Password": "পাসওয়ার্ড পরিবর্তন",
    "Bad Token": "অবৈধ লিংক",
    "The password reset link was invalid…":
        'পাসওয়ার্ড রিসেট লিংকটি অবৈধ, সম্ভবত এটি আগেই ব্যবহার করা হয়েছে। অনুগ্রহ করে <a '
        'href="%(passwd_reset_url)s">নতুন পাসওয়ার্ড রিসেটের</a> অনুরোধ করুন।',
    "Your password is now changed.": "আপনার পাসওয়ার্ড এখন পরিবর্তিত হয়েছে।",
    "Account Inactive": "অ্যাকাউন্ট নিষ্ক্রিয়",
    "This account is inactive.": "এই অ্যাকাউন্টটি নিষ্ক্রিয়।",
    "This part of the site requires us to verify…":
        "সাইটের এই অংশের জন্য আপনার পরিচয় যাচাই করা প্রয়োজন। এজন্য আপনার ইমেইল ঠিকানার "
        "মালিকানা যাচাই করতে হবে। ",
    "We have sent an email to you for\nverification…":
        "যাচাইয়ের জন্য আমরা আপনাকে একটি ইমেইল পাঠিয়েছি। ইমেইলের ভেতরের লিংকে ক্লিক করুন। মূল "
        "ইনবক্সে না পেলে স্প্যাম ফোল্ডার দেখুন। কয়েক মিনিটের মধ্যে না পেলে আমাদের সাথে যোগাযোগ "
        "করুন।",
    '<strong>Note:</strong> you can still <a href="%(email_url)s">change your email '
    "address</a>.": '<strong>দ্রষ্টব্য:</strong> আপনি এখনও <a href="%(email_url)s">ইমেইল '
                    "ঠিকানা পরিবর্তন</a> করতে পারেন।",
    "You must type the same password each time.": "দুইবার একই পাসওয়ার্ড লিখতে হবে।",
    "Password": "পাসওয়ার্ড",
    "Remember Me": "আমাকে মনে রাখুন",
    "Username": "ইউজারনেম",
    "Login": "লগইন",
    "Username, email or phone": "ইউজারনেম, ইমেইল বা ফোন",
    "Username or email": "ইউজারনেম বা ইমেইল",
    "Username or phone": "ইউজারনেম বা ফোন",
    "Email or phone": "ইমেইল বা ফোন",
    "Email (again)": "ইমেইল (আবার)",
    "Email address confirmation": "ইমেইল ঠিকানা নিশ্চিতকরণ",
    "Email (optional)": "ইমেইল (ঐচ্ছিক)",
    "Username (optional)": "ইউজারনেম (ঐচ্ছিক)",
    "Phone": "ফোন",
    "You must type the same email each time.": "দুইবার একই ইমেইল লিখতে হবে।",
    "Password (again)": "পাসওয়ার্ড (আবার)",
    "Current Password": "বর্তমান পাসওয়ার্ড",
    "New Password": "নতুন পাসওয়ার্ড",
    "New Password (again)": "নতুন পাসওয়ার্ড (আবার)",
    "Code": "কোড",

    # --- Phase 2: requests, statuses, emails -------------------------------------------
    "Hello %(name)s,": "প্রিয় %(name)s,",
    "You're receiving this because you have an account with Mimy's Touchup. Your messages and "
    "documents are always available in your account.":
        "Mimy's Touchup-এ আপনার অ্যাকাউন্ট থাকায় আপনি এই ইমেইল পাচ্ছেন। আপনার মেসেজ ও কাগজপত্র "
        "সবসময় আপনার অ্যাকাউন্টে পাওয়া যাবে।",
    "Beauty enquiry": "বিউটি অনুসন্ধান",
    "Ferry request": "Ferry অনুরোধ",
    "Received": "গ্রহণ করা হয়েছে",
    "Discussing": "আলোচনা চলছে",
    "Quoted": "কোটেশন পাঠানো হয়েছে",
    "Quote accepted": "কোটেশন গৃহীত",
    "Confirmed": "নিশ্চিত",
    "Completed": "সম্পন্ন",
    "Declined": "ফিরিয়ে দেওয়া হয়েছে",
    "Cancelled": "বাতিল",
    "Expired": "মেয়াদোত্তীর্ণ",
    "Awaiting artist confirmation": "আর্টিস্টের নিশ্চিতকরণের অপেক্ষায়",
    "Automatic reply": "স্বয়ংক্রিয় উত্তর",
    "Update": "হালনাগাদ",
    "Checking": "যাচাই করা হচ্ছে",
    "Approved": "অনুমোদিত",
    "Waiting for review": "পর্যালোচনার অপেক্ষায়",
    "Not accepted": "গ্রহণযোগ্য নয়",

    # --- Phase 3: enquiry form and pages --------------------------------------------------
    "New enquiry": "নতুন অনুসন্ধান",
    "Pick a date and the services you need, and Mimy will send you a quote.":
        "তারিখ ও প্রয়োজনীয় সেবা বেছে নিন, মিমি আপনাকে কোটেশন পাঠাবেন।",
    "Last message": "শেষ মেসেজ",
    ("%(n)s new", "%(n)s new"): ("%(n)sটি নতুন", "%(n)sটি নতুন"),
    "Chat about your enquiry": "আপনার অনুসন্ধান নিয়ে চ্যাট করুন",
    "Chat about your order": "আপনার অর্ডার নিয়ে চ্যাট করুন",
    "Your photos": "আপনার ছবি",
    "Inspiration photo you shared": "আপনার দেওয়া অনুপ্রেরণার ছবি",
    "This photo wasn't accepted. You can send a different one in the chat.":
        "এই ছবিটি গ্রহণ করা হয়নি। চ্যাটে অন্য একটি ছবি পাঠাতে পারেন।",
    "Photo received. It will appear once it has been checked.":
        "ছবি পাওয়া গেছে। যাচাইয়ের পর এটি দেখা যাবে।",
    "History": "ইতিহাস",
    "Request received": "অনুরোধ গ্রহণ করা হয়েছে",
    "Cancel this request": "এই অনুরোধ বাতিল করুন",
    "If your plans have changed you can cancel. Mimy will be notified. This can't be undone.":
        "পরিকল্পনা বদলে গেলে বাতিল করতে পারেন। মিমিকে জানানো হবে। এটি আর ফেরানো যাবে না।",
    "Yes, cancel my request": "হ্যাঁ, আমার অনুরোধ বাতিল করুন",
    "Send an enquiry for this date": "এই তারিখের জন্য অনুসন্ধান পাঠান",
    "Your enquiry": "আপনার অনুসন্ধান",
    "Event date": "অনুষ্ঠানের তারিখ",
    "Preferred start time": "পছন্দের শুরুর সময়",
    "Ready by": "প্রস্তুত হওয়ার সময়",
    "Alternate": "বিকল্প",
    "Contact phone for the day": "অনুষ্ঠানের দিনের যোগাযোগের ফোন",
    "Service": "সেবা",
    "People": "জন",
    "Starting from (each)": "শুরু (প্রতিজন)",
    "Starting prices are a guide. Your quote from Mimy confirms the final price, timing and "
    "travel.": "শুরুর দামগুলো ধারণা দেওয়ার জন্য। মিমির কোটেশনে চূড়ান্ত দাম, সময় ও যাতায়াত "
               "নিশ্চিত করা হবে।",
    "Notes": "নোট",
    "Choose an open date to start your enquiry": "অনুসন্ধান শুরু করতে একটি খালি তারিখ বেছে নিন",
    "Or send an enquiry and pick the date there.": "অথবা অনুসন্ধান পাঠিয়ে সেখানে তারিখ বেছে নিন।",
    "Enquiry": "অনুসন্ধান",
    "Tell Mimy about your day": "আপনার বিশেষ দিনটির কথা মিমিকে জানান",
    "Nothing is booked yet. Mimy reviews your date, timing and travel, then sends a quote for "
    "you to accept.": "এখনো কিছু বুক হয়নি। মিমি আপনার তারিখ, সময় ও যাতায়াত দেখে একটি কোটেশন "
                      "পাঠাবেন, যা আপনি গ্রহণ করবেন।",
    "We kept the details you entered. Please check them, add any photos again and send.":
        "আপনার দেওয়া তথ্য আমরা রেখে দিয়েছি। একবার দেখে নিন, প্রয়োজনে ছবিগুলো আবার যোগ করুন এবং "
        "পাঠান।",
    "Please check the following": "অনুগ্রহ করে নিচের বিষয়গুলো দেখুন",
    "Enter how many people need each service. No names needed.":
        "প্রতিটি সেবা কতজনের লাগবে লিখুন। কারও নাম দিতে হবে না।",
    "Studio only": "শুধু স্টুডিওতে",
    "Date and time": "তারিখ ও সময়",
    "Flexible? Add an alternate time (optional)": "সময় নিয়ে নমনীয়? বিকল্প সময় দিন (ঐচ্ছিক)",
    "Check which dates are open": "কোন তারিখ খালি দেখুন",
    "Studio or venue": "স্টুডিও নাকি অনুষ্ঠানস্থল",
    "Only needed if Mimy is coming to you. Travel is quoted individually.":
        "শুধু মিমি আপনার কাছে গেলে প্রয়োজন। যাতায়াত খরচ আলাদাভাবে হিসাব করা হয়।",
    "Contact and details": "যোগাযোগ ও বিস্তারিত",
    "Photos can be added after you sign in.": "সাইন ইন করার পর ছবি যোগ করা যাবে।",
    "Continue to sign in": "সাইন ইন করে এগিয়ে যান",
    "Send enquiry": "অনুসন্ধান পাঠান",
    "You'll need an account to send it. We'll keep what you entered.":
        "পাঠাতে একটি অ্যাকাউন্ট লাগবে। আপনার লেখা তথ্য আমরা রেখে দেব।",
    "You can chat with Mimy about it straight away.": "এ নিয়ে সঙ্গে সঙ্গে মিমির সাথে চ্যাট করতে পারবেন।",
    "Request this service": "এই সেবার জন্য অনুরোধ করুন",
    "When you'd like Mimy to begin.": "মিমি কখন কাজ শুরু করবেন।",
    "Optional: when you need to be completely ready.": "ঐচ্ছিক: কখন পুরোপুরি প্রস্তুত থাকতে হবে।",
    "Alternate date": "বিকল্প তারিখ",
    "Alternate start time": "বিকল্প শুরুর সময়",
    "Where should Mimy work?": "মিমি কোথায় কাজ করবেন?",
    "Area": "এলাকা",
    "Choose an area": "এলাকা বেছে নিন",
    "Venue name": "অনুষ্ঠানস্থলের নাম",
    "Venue address": "অনুষ্ঠানস্থলের ঠিকানা",
    "Directions or venue notes": "পথনির্দেশ বা অনুষ্ঠানস্থল সম্পর্কে নোট",
    "Anything else Mimy should know?": "মিমির আর কিছু জানা দরকার?",
    "Outfit colours, skin concerns, the look you have in mind…":
        "পোশাকের রং, ত্বকের বিষয়, আপনার পছন্দের লুক…",
    "Please choose a date from tomorrow onwards.": "আগামীকাল বা তার পরের একটি তারিখ বেছে নিন।",
    "Bookings open up to a year ahead. Please choose an earlier date.":
        "এক বছর পর্যন্ত আগাম বুকিং নেওয়া হয়। অনুগ্রহ করে আরও আগের একটি তারিখ বেছে নিন।",
    "Mimy isn't available on this date. Please choose another day.":
        "এই তারিখে মিমি খালি নেই। অনুগ্রহ করে অন্য একটি দিন বেছে নিন।",
    "Choose at least one service and how many people need it.":
        "অন্তত একটি সেবা এবং কতজনের লাগবে তা বেছে নিন।",
    "The ready-by time should be after the start time.":
        "প্রস্তুত হওয়ার সময় শুরুর সময়ের পরে হতে হবে।",
    "Add the alternate date for this time.": "এই সময়ের জন্য বিকল্প তারিখ দিন।",
    "Choose the area where your venue is.": "আপনার অনুষ্ঠানস্থল কোন এলাকায় তা বেছে নিন।",
    "Add the venue address so Mimy can plan travel.":
        "মিমি যাতে যাতায়াতের পরিকল্পনা করতে পারেন, অনুষ্ঠানস্থলের ঠিকানা দিন।",
    "These services are only available in the studio: %(names)s":
        "এই সেবাগুলো শুধু স্টুডিওতে পাওয়া যায়: %(names)s",
    "At my venue": "আমার অনুষ্ঠানস্থলে",
    "event date": "অনুষ্ঠানের তারিখ",
    "preferred start time": "পছন্দের শুরুর সময়",
    "ready by": "প্রস্তুত হওয়ার সময়",
    "alternate date": "বিকল্প তারিখ",
    "alternate start time": "বিকল্প শুরুর সময়",
    "location": "স্থান",
    "area": "এলাকা",
    "venue name": "অনুষ্ঠানস্থলের নাম",
    "venue address": "অনুষ্ঠানস্থলের ঠিকানা",
    "directions or venue notes": "পথনির্দেশ বা অনুষ্ঠানস্থল সম্পর্কে নোট",
    "contact phone for the day": "অনুষ্ঠানের দিনের যোগাযোগের ফোন",
    "anything else": "অন্যান্য",
    "Sign in or create an account to send your enquiry. We've kept everything you entered.":
        "অনুসন্ধান পাঠাতে সাইন ইন করুন বা অ্যাকাউন্ট খুলুন। আপনার লেখা সবকিছু আমরা রেখে দিয়েছি।",
    "Your enquiry has been sent. Mimy will reply in your private chat.":
        "আপনার অনুসন্ধান পাঠানো হয়েছে। মিমি আপনার ব্যক্তিগত চ্যাটে উত্তর দেবেন।",
    "Thank you! Your enquiry %(ref)s has been received. Mimy will review the timing and travel "
    "and reply here.": "ধন্যবাদ! আপনার অনুসন্ধান %(ref)s গ্রহণ করা হয়েছে। মিমি সময় ও যাতায়াত দেখে "
                       "এখানে উত্তর দেবেন।",
    "Your request has been cancelled.": "আপনার অনুরোধ বাতিল করা হয়েছে।",
    "This request can no longer be cancelled here. Please message Mimy in the chat.":
        "এই অনুরোধ এখান থেকে আর বাতিল করা যাবে না। অনুগ্রহ করে চ্যাটে মিমিকে মেসেজ করুন।",
    "The customer cancelled this request.": "গ্রাহক এই অনুরোধটি বাতিল করেছেন।",
    "Mimy has declined this request.": "মিমি এই অনুরোধটি গ্রহণ করতে পারছেন না।",

    # --- Phase 3-4: emails ----------------------------------------------------------------
    "Open in your account": "আপনার অ্যাকাউন্টে খুলুন",
    "You have a new message from %(sender_name)s about %(reference)s.":
        "%(reference)s নিয়ে %(sender_name)s-এর কাছ থেকে আপনার একটি নতুন মেসেজ এসেছে।",
    "For your privacy the message isn't included in this email. Open your chat to read and "
    "reply.": "আপনার গোপনীয়তার জন্য মেসেজটি এই ইমেইলে দেওয়া হয়নি। পড়তে ও উত্তর দিতে আপনার চ্যাট "
              "খুলুন।",
    "Open chat": "চ্যাট খুলুন",
    "New message about %(reference)s": "%(reference)s নিয়ে নতুন মেসেজ",
    "Thank you for your enquiry %(reference)s. Mimy will review the date, timing and travel and "
    "reply in your private chat, usually within a day.":
        "আপনার অনুসন্ধান %(reference)s-এর জন্য ধন্যবাদ। মিমি তারিখ, সময় ও যাতায়াত দেখে আপনার "
        "ব্যক্তিগত চ্যাটে উত্তর দেবেন, সাধারণত এক দিনের মধ্যে।",
    "Nothing is booked yet: you'll receive a quote to accept first, and Mimy then confirms the "
    "booking.": "এখনো কিছু বুক হয়নি: প্রথমে আপনি একটি কোটেশন পাবেন, সেটি গ্রহণ করলে মিমি বুকিং "
                "নিশ্চিত করবেন।",
    "View your enquiry": "আপনার অনুসন্ধান দেখুন",
    "We received your enquiry %(reference)s": "আমরা আপনার অনুসন্ধান %(reference)s পেয়েছি",
    "Unfortunately Mimy can't take on your request %(reference)s.":
        "দুঃখিত, মিমি আপনার অনুরোধ %(reference)s গ্রহণ করতে পারছেন না।",
    "Your request %(reference)s has been cancelled.": "আপনার অনুরোধ %(reference)s বাতিল করা হয়েছে।",
    "There's an update on your request %(reference)s.": "আপনার অনুরোধ %(reference)s-এ নতুন হালনাগাদ আছে।",
    "Update on your request %(reference)s": "আপনার অনুরোধ %(reference)s-এর হালনাগাদ",
    "Request %(reference)s cancelled": "অনুরোধ %(reference)s বাতিল হয়েছে",
    "%(customer_name)s sent a new request (%(reference)s) to %(business)s.":
        "%(customer_name)s %(business)s-এ একটি নতুন অনুরোধ (%(reference)s) পাঠিয়েছেন।",
    "Open in the dashboard": "ড্যাশবোর্ডে খুলুন",
    "New request %(reference)s from %(customer_name)s":
        "%(customer_name)s-এর নতুন অনুরোধ %(reference)s",
    "Customers uploaded photos that need your review before anyone else can see them.":
        "গ্রাহকেরা কিছু ছবি দিয়েছেন। অন্য কেউ দেখার আগে আপনার পর্যালোচনা প্রয়োজন।",
    "Review photos": "ছবি পর্যালোচনা করুন",
    "Photos are waiting for your review": "ছবিগুলো আপনার পর্যালোচনার অপেক্ষায়",

    # --- Phase 4: chat --------------------------------------------------------------------
    ("%(shown)s unread message", "%(shown)s unread messages"):
        ("%(shown)sটি না-পড়া মেসেজ", "%(shown)sটি না-পড়া মেসেজ"),
    "Conversation": "কথোপকথন",
    "Private chat with Mimy": "মিমির সাথে ব্যক্তিগত চ্যাট",
    "Only you and Mimy can see this.": "শুধু আপনি ও মিমি এটি দেখতে পারবেন।",
    "Send": "পাঠান",
    "This conversation is closed.": "এই কথোপকথন বন্ধ হয়ে গেছে।",
    "You": "আপনি",
    "Mimy": "মিমি",
    "Photo shared in the chat": "চ্যাটে পাঠানো ছবি",
    "This photo wasn't accepted. You can send a different one.":
        "এই ছবিটি গ্রহণ করা হয়নি। অন্য একটি ছবি পাঠাতে পারেন।",
    "View request details": "অনুরোধের বিস্তারিত দেখুন",
    "Prefer another app? You can also reach us on:": "অন্য অ্যাপ পছন্দ? এখানেও যোগাযোগ করতে পারেন:",
    "Mention your reference %(ref)s so Mimy can find your request.":
        "আপনার রেফারেন্স %(ref)s উল্লেখ করুন, যাতে মিমি আপনার অনুরোধটি খুঁজে পান।",
    "Mimy has joined the conversation.": "মিমি কথোপকথনে যোগ দিয়েছেন।",
    "Up to %(n)s photos, JPEG, PNG or WebP, 8 MB each.":
        "সর্বোচ্চ %(n)sটি ছবি, JPEG, PNG বা WebP, প্রতিটি ৮ MB পর্যন্ত।",
    "Each photo must be 8 MB or smaller.": "প্রতিটি ছবি ৮ MB বা তার কম হতে হবে।",
    "This file isn't a photo we can open. Please upload a JPEG, PNG or WebP image.":
        "এই ফাইলটি আমরা ছবি হিসেবে খুলতে পারছি না। অনুগ্রহ করে JPEG, PNG বা WebP ছবি দিন।",
    "Please upload a JPEG, PNG or WebP image.": "অনুগ্রহ করে JPEG, PNG বা WebP ছবি দিন।",
    "This photo is too small. Please upload a larger image.":
        "ছবিটি খুব ছোট। অনুগ্রহ করে আরও বড় ছবি দিন।",
    "You can add up to %(n)d photos at a time.": "একবারে সর্বোচ্চ %(n)dটি ছবি দিতে পারেন।",
    "Message": "মেসেজ",
    "Add photos": "ছবি যোগ করুন",
    "Write a message or add a photo.": "একটি মেসেজ লিখুন বা ছবি যোগ করুন।",
    "You're sending messages very quickly. Please wait a minute and try again.":
        "আপনি খুব দ্রুত মেসেজ পাঠাচ্ছেন। এক মিনিট অপেক্ষা করে আবার চেষ্টা করুন।",
    "You've uploaded a lot of photos in the last hour. Please try again later.":
        "গত এক ঘণ্টায় আপনি অনেক ছবি দিয়েছেন। অনুগ্রহ করে কিছুক্ষণ পরে আবার চেষ্টা করুন।",

    # --- Phase 3-4: staff dashboard -------------------------------------------------------
    "Photo review": "ছবি পর্যালোচনা",
    "Every enquiry and order with its private chat, for both businesses.":
        "দুই ব্যবসার প্রতিটি অনুসন্ধান ও অর্ডার, ব্যক্তিগত চ্যাটসহ।",
    "Filter the inbox": "ইনবক্স ফিল্টার করুন",
    "Both businesses": "দুই ব্যবসা",
    "Needs a person": "মানুষের সাহায্য দরকার",
    "Event": "অনুষ্ঠান",
    "Handled by": "দেখছেন",
    "Nothing here right now.": "এই মুহূর্তে এখানে কিছু নেই।",
    "Customer photos stay private until you approve them. Garment and bridal photos are fine; "
    "reject anything unsafe or unrelated.":
        "আপনি অনুমোদন না করা পর্যন্ত গ্রাহকের ছবি গোপন থাকে। পোশাক ও ব্রাইডাল ছবি ঠিক আছে; "
        "অনিরাপদ বা অপ্রাসঙ্গিক কিছু হলে বাতিল করুন।",
    "Photo waiting for review": "পর্যালোচনার অপেক্ষায় থাকা ছবি",
    "Approve": "অনুমোদন",
    "Reason": "কারণ",
    "Reason (optional)": "কারণ (ঐচ্ছিক)",
    "Reject": "বাতিল",
    "No photos are waiting for review.": "পর্যালোচনার অপেক্ষায় কোনো ছবি নেই।",
    "Recently reviewed": "সম্প্রতি পর্যালোচিত",
    "Mark as discussing": "আলোচনা চলছে হিসেবে চিহ্নিত করুন",
    "Release conversation": "কথোপকথন ছেড়ে দিন",
    "Take over conversation": "কথোপকথনের দায়িত্ব নিন",
    "%(clients)s people in total. Starting prices add up to %(total)s before travel.":
        "মোট %(clients)s জন। যাতায়াত ছাড়া শুরুর দাম মিলিয়ে %(total)s।",
    "Inspiration photos": "অনুপ্রেরণার ছবি",
    "Customer inspiration photo": "গ্রাহকের অনুপ্রেরণার ছবি",
    "Review": "পর্যালোচনা",
    "Decline this request": "এই অনুরোধ ফিরিয়ে দিন",
    "Decline and notify the customer": "ফিরিয়ে দিন এবং গ্রাহককে জানান",
    "Quotes and booking confirmation arrive in the next phase.":
        "কোটেশন ও বুকিং নিশ্চিতকরণ পরবর্তী ধাপে আসছে।",
    "Open": "চলমান",
    "Unread": "না-পড়া",
    "Message to the customer (optional)": "গ্রাহকের জন্য মেসেজ (ঐচ্ছিক)",
    "Done.": "সম্পন্ন হয়েছে।",
    "That action isn't possible for this request any more.":
        "এই অনুরোধের জন্য এই কাজটি আর করা সম্ভব নয়।",
    "Choose approve or reject.": "অনুমোদন বা বাতিল বেছে নিন।",
    "Photo not found.": "ছবিটি পাওয়া যায়নি।",
    "Photo approved.": "ছবি অনুমোদিত হয়েছে।",
    "Photo rejected. The customer can send a different one.":
        "ছবি বাতিল হয়েছে। গ্রাহক অন্য একটি ছবি পাঠাতে পারবেন।",
    "Quotes and booking phase": "কোটেশন ও বুকিং ধাপ",
    "Enquiry details": "অনুসন্ধানের বিস্তারিত",
    "Automatic checking is off, so every photo is reviewed by you.":
        "স্বয়ংক্রিয় যাচাই বন্ধ আছে, তাই প্রতিটি ছবি আপনিই পর্যালোচনা করবেন।",
    "The automatic check was unavailable. Please review this photo.":
        "স্বয়ংক্রিয় যাচাই এই মুহূর্তে পাওয়া যায়নি। অনুগ্রহ করে ছবিটি পর্যালোচনা করুন।",
    "Approved by staff": "স্টাফ অনুমোদন করেছেন",
    "Rejected by staff": "স্টাফ বাতিল করেছেন",

    # --- Django password rules (sign-up and password change) ----------------------------
    ("This password is too short. It must contain at least %d character.",
     "This password is too short. It must contain at least %d characters."):
        ("পাসওয়ার্ডটি খুব ছোট। কমপক্ষে %d অক্ষর থাকতে হবে।",
         "পাসওয়ার্ডটি খুব ছোট। কমপক্ষে %d অক্ষর থাকতে হবে।"),
    ("Your password must contain at least %(min_length)d character.",
     "Your password must contain at least %(min_length)d characters."):
        ("আপনার পাসওয়ার্ডে কমপক্ষে %(min_length)d অক্ষর থাকতে হবে।",
         "আপনার পাসওয়ার্ডে কমপক্ষে %(min_length)d অক্ষর থাকতে হবে।"),
    "The password is too similar to the %(verbose_name)s.":
        "পাসওয়ার্ডটি %(verbose_name)s-এর সাথে খুব মিলে যায়।",
    "Your password can’t be too similar to your other personal information.":
        "পাসওয়ার্ড আপনার অন্যান্য ব্যক্তিগত তথ্যের সাথে খুব মিল হতে পারবে না।",
    "This password is too common.": "এই পাসওয়ার্ডটি খুব প্রচলিত।",
    "Your password can’t be a commonly used password.":
        "পাসওয়ার্ড কোনো প্রচলিত পাসওয়ার্ড হতে পারবে না।",
    "This password is entirely numeric.": "এই পাসওয়ার্ডে শুধু সংখ্যা রয়েছে।",
    "Your password can’t be entirely numeric.": "পাসওয়ার্ডে শুধু সংখ্যা থাকতে পারবে না।",

    # --- allauth: flash messages ------------------------------------------------------
    "You cannot remove your primary email address (%(email)s).":
        "আপনি আপনার প্রধান ইমেইল ঠিকানা (%(email)s) মুছতে পারবেন না।",
    "Confirmation email sent to %(email)s.": "%(email)s-এ নিশ্চিতকরণ ইমেইল পাঠানো হয়েছে।",
    "You have confirmed %(email)s.": "আপনি %(email)s নিশ্চিত করেছেন।",
    "Removed email address %(email)s.": "ইমেইল ঠিকানা %(email)s মুছে ফেলা হয়েছে।",
    "Successfully signed in as %(name)s.": "%(name)s হিসেবে সাইন ইন সফল হয়েছে।",
    "You have signed out.": "আপনি সাইন আউট করেছেন।",
    "A sign-in code has been sent to %(recipient)s.": "%(recipient)s-এ একটি সাইন-ইন কোড পাঠানো হয়েছে।",
    "Password successfully changed.": "পাসওয়ার্ড সফলভাবে পরিবর্তিত হয়েছে।",
    "Password successfully set.": "পাসওয়ার্ড সফলভাবে সেট হয়েছে।",
    "A verification code has been sent to %(phone)s.": "%(phone)s-এ একটি যাচাই কোড পাঠানো হয়েছে।",
    "You have verified phone number %(phone)s.": "আপনি ফোন নম্বর %(phone)s যাচাই করেছেন।",
    "Primary email address set.": "প্রধান ইমেইল ঠিকানা সেট করা হয়েছে।",
    "Your primary email address must be verified.": "আপনার প্রধান ইমেইল ঠিকানা যাচাই করা আবশ্যক।",

    # --- allauth: emails --------------------------------------------------------------
    "You are receiving this email because you or someone else tried to signup for an…":
        "আপনি বা অন্য কেউ এই ইমেইল ঠিকানা দিয়ে অ্যাকাউন্ট খোলার চেষ্টা করেছেন বলে আপনি এই "
        "ইমেইল পাচ্ছেন:\n\n%(email)s\n\nকিন্তু এই ইমেইল ঠিকানায় ইতিমধ্যে একটি অ্যাকাউন্ট আছে। "
        "পাসওয়ার্ড ভুলে গিয়ে থাকলে এই লিংক থেকে অ্যাকাউন্ট পুনরুদ্ধার করুন:\n\n"
        "%(password_reset_url)s",
    "Account Already Exists": "অ্যাকাউন্ট আগে থেকেই আছে",
    "Hello from %(site_name)s!": "%(site_name)s থেকে শুভেচ্ছা!",
    "Thank you for using %(site_name)s!\n%(site_domain)s":
        "%(site_name)s ব্যবহারের জন্য ধন্যবাদ!\n%(site_domain)s",
    "You are receiving this mail because the following change was made to your account:":
        "আপনার অ্যাকাউন্টে নিচের পরিবর্তনটি করা হয়েছে বলে আপনি এই ইমেইল পাচ্ছেন:",
    "If you do not recognize this change then please take proper security precautions…":
        "এই পরিবর্তনটি আপনার জানা না থাকলে অবিলম্বে প্রয়োজনীয় নিরাপত্তা ব্যবস্থা নিন। "
        "পরিবর্তনটি এসেছে:\n\n- IP ঠিকানা: %(ip)s\n- ব্রাউজার: %(user_agent)s\n- তারিখ: "
        "%(timestamp)s",
    "Your email has been changed from %(from_email)s to %(to_email)s.":
        "আপনার ইমেইল %(from_email)s থেকে %(to_email)s-এ পরিবর্তন করা হয়েছে।",
    "Email Changed": "ইমেইল পরিবর্তিত হয়েছে",
    "Your email has been confirmed.": "আপনার ইমেইল নিশ্চিত করা হয়েছে।",
    "Email Confirmation": "ইমেইল নিশ্চিতকরণ",
    "You're receiving this email because user %(user_display)s has given your email address "
    "to register an account on %(site_domain)s.":
        "ব্যবহারকারী %(user_display)s %(site_domain)s-এ অ্যাকাউন্ট খুলতে আপনার ইমেইল ঠিকানা "
        "দিয়েছেন বলে আপনি এই ইমেইল পাচ্ছেন।",
    "Your email verification code is listed below. Please enter it in your open browser "
    "window.": "আপনার ইমেইল যাচাই কোড নিচে দেওয়া হলো। খোলা ব্রাউজার উইন্ডোতে কোডটি লিখুন।",
    "To confirm this is correct, go to %(activate_url)s":
        "এটি সঠিক কিনা নিশ্চিত করতে এখানে যান: %(activate_url)s",
    "Please Confirm Your Email Address": "অনুগ্রহ করে আপনার ইমেইল ঠিকানা নিশ্চিত করুন",
    "Email address %(deleted_email)s has been removed from your account.":
        "আপনার অ্যাকাউন্ট থেকে ইমেইল ঠিকানা %(deleted_email)s মুছে ফেলা হয়েছে।",
    "Email Removed": "ইমেইল মুছে ফেলা হয়েছে",
    "Your sign-in code is listed below. Please enter it in your open browser window.":
        "আপনার সাইন-ইন কোড নিচে দেওয়া হলো। খোলা ব্রাউজার উইন্ডোতে কোডটি লিখুন।",
    "This mail can be safely ignored if you did not initiate this action.":
        "আপনি এই কাজটি না করে থাকলে এই ইমেইল উপেক্ষা করতে পারেন।",
    "Sign-In Code": "সাইন-ইন কোড",
    "Your password has been changed.": "আপনার পাসওয়ার্ড পরিবর্তন করা হয়েছে।",
    "Password Changed": "পাসওয়ার্ড পরিবর্তিত হয়েছে",
    "Your password reset code is listed below. Please enter it in your open browser window.":
        "আপনার পাসওয়ার্ড রিসেট কোড নিচে দেওয়া হলো। খোলা ব্রাউজার উইন্ডোতে কোডটি লিখুন।",
    "Password Reset Code": "পাসওয়ার্ড রিসেট কোড",
    "You're receiving this email because you or someone else has requested a password reset…":
        "আপনি বা অন্য কেউ আপনার অ্যাকাউন্টের পাসওয়ার্ড রিসেটের অনুরোধ করেছেন বলে আপনি এই "
        "ইমেইল পাচ্ছেন।\nআপনি অনুরোধ না করে থাকলে এটি উপেক্ষা করতে পারেন। পাসওয়ার্ড রিসেট করতে "
        "নিচের লিংকে ক্লিক করুন।",
    "In case you forgot, your username is %(username)s.":
        "মনে করিয়ে দিই, আপনার ইউজারনেম %(username)s।",
    "Password Reset Email": "পাসওয়ার্ড রিসেট ইমেইল",
    "Your password has been reset.": "আপনার পাসওয়ার্ড রিসেট করা হয়েছে।",
    "Your password has been set.": "আপনার পাসওয়ার্ড সেট করা হয়েছে।",
    "Password Set": "পাসওয়ার্ড সেট করা হয়েছে",
    "You are receiving this email because you, or someone else, tried to access an account "
    "with email %(email)s. However, we do not have any record of such an account in our "
    "database.": "আপনি বা অন্য কেউ %(email)s ইমেইল দিয়ে একটি অ্যাকাউন্টে প্রবেশের চেষ্টা করেছেন "
                 "বলে আপনি এই ইমেইল পাচ্ছেন। কিন্তু আমাদের কাছে এমন কোনো অ্যাকাউন্টের রেকর্ড নেই।",
    "If it was you, you can sign up for an account using the link below.":
        "এটি আপনি হয়ে থাকলে নিচের লিংক থেকে অ্যাকাউন্ট খুলতে পারেন।",
    "Unknown Account": "অজানা অ্যাকাউন্ট",
    # --- Phase 5: quotes, bookings, invoices, calendar ------------------------------------
    "Message to the customer": "গ্রাহকের জন্য মেসেজ",
    "Print or save as PDF": "প্রিন্ট বা PDF হিসেবে সংরক্ষণ",
    "View the booking": "বুকিংটি দেখুন",
    "Your booking": "আপনার বুকিং",
    "Invoice": "ইনভয়েস",
    "cancelled": "বাতিল",
    "Need to change something? Message Mimy in the chat.":
        "কিছু বদলাতে চান? চ্যাটে মিমিকে মেসেজ দিন।",
    "Your quote (version %(n)s)": "আপনার কোটেশন (সংস্করণ %(n)s)",
    "Accepting sends your answer to Mimy. She then checks her calendar and confirms the "
    "booking. No deposit is needed.":
        "গ্রহণ করলে আপনার উত্তর মিমির কাছে যাবে। এরপর তিনি ক্যালেন্ডার দেখে বুকিং নিশ্চিত "
        "করবেন। কোনো অগ্রিম লাগবে না।",
    "Accept quote · %(total)s": "কোটেশন গ্রহণ করুন · %(total)s",
    "Ask for changes": "পরিবর্তন চান",
    "What would you like to change?": "কী পরিবর্তন করতে চান?",
    "Send to Mimy": "মিমিকে পাঠান",
    "You accepted this quote. Mimy will confirm your booking soon; you'll get an email when "
    "she does.":
        "আপনি এই কোটেশনটি গ্রহণ করেছেন। মিমি শিগগিরই আপনার বুকিং নিশ্চিত করবেন; তখন আপনি একটি "
        "ইমেইল পাবেন।",
    "Your quote has expired. Message Mimy if you'd still like to book and she can send a new "
    "one.":
        "আপনার কোটেশনের মেয়াদ শেষ হয়ে গেছে। এখনও বুক করতে চাইলে মিমিকে মেসেজ দিন, তিনি নতুন "
        "কোটেশন পাঠাতে পারবেন।",
    "Earlier quote versions": "আগের কোটেশন সংস্করণ",
    "Version %(n)s": "সংস্করণ %(n)s",
    "Billed to": "যার নামে",
    "Issue date": "ইস্যুর তারিখ",
    "Booking reference": "বুকিং রেফারেন্স",
    "Quote": "কোটেশন",
    "Paid (verified)": "পরিশোধিত (যাচাইকৃত)",
    "Balance due": "বাকি",
    "This invoice was cancelled on %(day)s because the booking was cancelled.":
        "বুকিং বাতিল হওয়ায় এই ইনভয়েসটি %(day)s তারিখে বাতিল করা হয়েছে।",
    "No deposit was required for this booking.": "এই বুকিংয়ের জন্য কোনো অগ্রিম লাগেনি।",
    "This document is a record of the confirmed booking and isn't changed after it is issued.":
        "এটি নিশ্চিত বুকিংয়ের রেকর্ড। ইস্যু করার পর এটি আর বদলানো হয় না।",
    "Charges": "খরচের বিবরণ",
    "Item": "বিবরণ",
    "Qty": "পরিমাণ",
    "Price each": "একক মূল্য",
    "Amount": "মোট",
    "Travel": "যাতায়াত",
    "Subtotal": "উপমোট",
    "Discount": "ছাড়",
    "Total": "সর্বমোট",
    "Waiting for the customer": "গ্রাহকের উত্তরের অপেক্ষায়",
    "Waiting for your answer": "আপনার উত্তরের অপেক্ষায়",
    "Accepted": "গৃহীত",
    "Changes requested": "পরিবর্তন চাওয়া হয়েছে",
    "Replaced by a newer version": "নতুন সংস্করণ দিয়ে প্রতিস্থাপিত",
    "Withdrawn": "প্রত্যাহার করা হয়েছে",
    "Valid until": "মেয়াদ",
    "Message from Mimy": "মিমির বার্তা",
    "Booking": "বুকিং",
    "Calendar reserved %(a)s–%(b)s including travel.":
        "যাতায়াতসহ ক্যালেন্ডারে %(a)s–%(b)s সংরক্ষিত।",
    "Mark as completed": "সম্পন্ন হিসেবে চিহ্নিত করুন",
    "Cancel this booking": "এই বুকিং বাতিল করুন",
    "The calendar time is freed, the invoice is marked cancelled and the customer is emailed "
    "once.":
        "ক্যালেন্ডারের সময়টি খালি হবে, ইনভয়েস বাতিল হিসেবে চিহ্নিত হবে এবং গ্রাহককে একবার ইমেইল "
        "পাঠানো হবে।",
    "Cancel booking and notify the customer": "বুকিং বাতিল করে গ্রাহককে জানান",
    "Travel buffer: %(a)s min before, %(b)s min after (staff only).":
        "যাতায়াতের সময়: আগে %(a)s মিনিট, পরে %(b)s মিনিট (শুধু স্টাফ দেখেন)।",
    "This time now overlaps your calendar:": "এই সময়টি এখন আপনার ক্যালেন্ডারের সাথে মিলে যাচ্ছে:",
    "Remove the block or send a revised quote with a new time.":
        "ব্লকটি সরিয়ে দিন অথবা নতুন সময় দিয়ে সংশোধিত কোটেশন পাঠান।",
    "The customer accepted this quote. Confirming reserves the time on your calendar, issues "
    "the invoice and emails the customer.":
        "গ্রাহক এই কোটেশনটি গ্রহণ করেছেন। নিশ্চিত করলে ক্যালেন্ডারে সময়টি সংরক্ষিত হবে, ইনভয়েস "
        "ইস্যু হবে এবং গ্রাহককে ইমেইল পাঠানো হবে।",
    "Confirm booking": "বুকিং নিশ্চিত করুন",
    "No quote sent yet. Review the timing, location and travel, then send a quote with the "
    "final price.":
        "এখনও কোনো কোটেশন পাঠানো হয়নি। সময়, স্থান ও যাতায়াত দেখে চূড়ান্ত দামসহ কোটেশন পাঠান।",
    "Send a revised quote": "সংশোধিত কোটেশন পাঠান",
    "Send a quote": "কোটেশন পাঠান",
    "All quote versions": "সব কোটেশন সংস্করণ",
    "Block": "ব্লক",
    "All day": "সারাদিন",
    "Month": "মাস",
    "Today": "আজ",
    "Quoted or awaiting your confirmation": "কোটেশন পাঠানো বা আপনার নিশ্চিতকরণের অপেক্ষায়",
    "Block time on %(d)s": "%(d)s তারিখে সময় ব্লক করুন",
    "This month": "এই মাস",
    "Nothing on the calendar this month.": "এই মাসে ক্যালেন্ডারে কিছু নেই।",
    "Block time": "সময় ব্লক করুন",
    "Blocked days show as unavailable on the public calendar; part-day blocks show as some "
    "times taken. Nobody sees your note.":
        "ব্লক করা দিন পাবলিক ক্যালেন্ডারে অনুপলব্ধ দেখাবে; দিনের অংশ ব্লক করলে কিছু সময় বুকড "
        "দেখাবে। আপনার নোট কেউ দেখতে পাবে না।",
    "Add block": "ব্লক যোগ করুন",
    "Upcoming bookings": "আসন্ন বুকিং",
    "No upcoming bookings.": "কোনো আসন্ন বুকিং নেই।",
    "Blocks this month": "এই মাসের ব্লক",
    "Remove": "সরান",
    "No blocks this month.": "এই মাসে কোনো ব্লক নেই।",
    "Status": "অবস্থা",
    "Issued": "ইস্যু করা হয়েছে",
    "Invoices appear here when you confirm a booking.":
        "বুকিং নিশ্চিত করলে ইনভয়েস এখানে দেখা যাবে।",
    "Revised quote (version %(n)s)": "সংশোধিত কোটেশন (সংস্করণ %(n)s)",
    "Sending this replaces the current version. The customer can only accept the newest one.":
        "এটি পাঠালে বর্তমান সংস্করণটি প্রতিস্থাপিত হবে। গ্রাহক শুধু সর্বশেষটি গ্রহণ করতে পারবেন।",
    "Please correct the highlighted fields.": "অনুগ্রহ করে চিহ্নিত ঘরগুলো ঠিক করুন।",
    "Set people to 0 to leave a service out.": "কোনো সেবা বাদ দিতে জনসংখ্যা ০ দিন।",
    "Asked for %(n)s · from %(p)s each": "%(n)s জনের জন্য চাওয়া · প্রতিজন %(p)s থেকে",
    "Other charges and discount": "অন্যান্য খরচ ও ছাড়",
    "Time": "সময়",
    "The customer wants to be ready by %(t)s.": "গ্রাহক %(t)s-এর মধ্যে তৈরি হতে চান।",
    "Validity and message": "মেয়াদ ও বার্তা",
    "Send quote to the customer": "গ্রাহককে কোটেশন পাঠান",
    "Back": "ফিরে যান",
    "The customer sees the services, travel, discount, total, date and time. Travel buffers "
    "only block your calendar.":
        "গ্রাহক সেবা, যাতায়াত, ছাড়, সর্বমোট, তারিখ ও সময় দেখবেন। যাতায়াতের সময় শুধু আপনার "
        "ক্যালেন্ডার ব্লক করে।",
    "Your booking %(reference)s on %(day)s has been cancelled.":
        "%(day)s তারিখের আপনার বুকিং %(reference)s বাতিল করা হয়েছে।",
    "If you have questions, reply in your private chat.":
        "কোনো প্রশ্ন থাকলে আপনার ব্যক্তিগত চ্যাটে উত্তর দিন।",
    "Booking %(reference)s cancelled": "বুকিং %(reference)s বাতিল",
    "Mimy has confirmed your booking %(reference)s.": "মিমি আপনার বুকিং %(reference)s নিশ্চিত করেছেন।",
    "Your invoice is sent separately and is always available in your account. If anything "
    "changes, message Mimy in your private chat.":
        "আপনার ইনভয়েস আলাদাভাবে পাঠানো হয়েছে এবং সবসময় আপনার অ্যাকাউন্টে পাওয়া যাবে। কিছু বদলালে "
        "ব্যক্তিগত চ্যাটে মিমিকে মেসেজ দিন।",
    "View your booking": "আপনার বুকিং দেখুন",
    "Booking confirmed: %(reference)s": "বুকিং নিশ্চিত: %(reference)s",
    "Your invoice %(invoice)s for booking %(reference)s is ready.":
        "বুকিং %(reference)s-এর জন্য আপনার ইনভয়েস %(invoice)s প্রস্তুত।",
    "Open it in your account to view or print it. For your security the invoice is only shown "
    "after you sign in.":
        "দেখতে বা প্রিন্ট করতে আপনার অ্যাকাউন্টে খুলুন। আপনার নিরাপত্তার জন্য সাইন ইন করার পরেই "
        "ইনভয়েসটি দেখানো হয়।",
    "View your invoice": "আপনার ইনভয়েস দেখুন",
    "Invoice %(invoice)s for %(reference)s": "%(reference)s-এর ইনভয়েস %(invoice)s",
    "Mimy has sent a revised quote for %(reference)s. It replaces the earlier version.":
        "মিমি %(reference)s-এর জন্য একটি সংশোধিত কোটেশন পাঠিয়েছেন। এটি আগের সংস্করণের জায়গা নেবে।",
    "Mimy has sent you a quote for %(reference)s.":
        "মিমি %(reference)s-এর জন্য আপনাকে একটি কোটেশন পাঠিয়েছেন।",
    "Please review the details in your account, then accept the quote or ask for changes. "
    "Nothing is booked until you accept and Mimy confirms.":
        "অনুগ্রহ করে আপনার অ্যাকাউন্টে বিস্তারিত দেখে কোটেশনটি গ্রহণ করুন অথবা পরিবর্তন চান। আপনি "
        "গ্রহণ না করা এবং মিমি নিশ্চিত না করা পর্যন্ত কিছুই বুক হয় না।",
    "Review your quote": "আপনার কোটেশন দেখুন",
    "Revised quote for %(reference)s": "%(reference)s-এর সংশোধিত কোটেশন",
    "Your quote for %(reference)s": "%(reference)s-এর জন্য আপনার কোটেশন",
    "The quote for your request %(reference)s has expired. If you would still like to book, "
    "message Mimy and she can send a new one.":
        "আপনার অনুরোধ %(reference)s-এর কোটেশনের মেয়াদ শেষ হয়ে গেছে। এখনও বুক করতে চাইলে মিমিকে "
        "মেসেজ দিন, তিনি নতুন কোটেশন পাঠাতে পারবেন।",
    "Your quote for %(reference)s has expired": "%(reference)s-এর কোটেশনের মেয়াদ শেষ",
    "%(customer_name)s accepted quote version %(revision)s for %(reference)s. Check the "
    "calendar and confirm the booking.":
        "%(customer_name)s %(reference)s-এর কোটেশন সংস্করণ %(revision)s গ্রহণ করেছেন। ক্যালেন্ডার "
        "দেখে বুকিং নিশ্চিত করুন।",
    "%(customer_name)s asked for changes to quote version %(revision)s for %(reference)s.":
        "%(customer_name)s %(reference)s-এর কোটেশন সংস্করণ %(revision)s-এ পরিবর্তন চেয়েছেন।",
    "%(reference)s: quote accepted, please confirm":
        "%(reference)s: কোটেশন গৃহীত, অনুগ্রহ করে নিশ্চিত করুন",
    "%(reference)s: changes requested": "%(reference)s: পরিবর্তন চাওয়া হয়েছে",
    "Thank you! You've accepted the quote. Mimy will confirm your booking soon.":
        "ধন্যবাদ! আপনি কোটেশনটি গ্রহণ করেছেন। মিমি শিগগিরই আপনার বুকিং নিশ্চিত করবেন।",
    "You've already accepted this quote.": "আপনি এই কোটেশনটি আগেই গ্রহণ করেছেন।",
    "This quote has been replaced or withdrawn, so it can't be accepted. Please check the "
    "latest version.":
        "এই কোটেশনটি প্রতিস্থাপিত বা প্রত্যাহার করা হয়েছে, তাই এটি গ্রহণ করা যাবে না। অনুগ্রহ করে "
        "সর্বশেষ সংস্করণটি দেখুন।",
    "This quote has expired. Message Mimy and she can send a new one.":
        "এই কোটেশনের মেয়াদ শেষ হয়ে গেছে। মিমিকে মেসেজ দিন, তিনি নতুন কোটেশন পাঠাতে পারবেন।",
    "Quote not found.": "কোটেশনটি পাওয়া যায়নি।",
    "Mimy has been told you'd like changes. You can add details in the chat.":
        "মিমিকে জানানো হয়েছে যে আপনি পরিবর্তন চান। চ্যাটে বিস্তারিত লিখতে পারেন।",
    "This quote can't be changed any more. Please check the latest version.":
        "এই কোটেশনটি আর বদলানো যাবে না। অনুগ্রহ করে সর্বশেষ সংস্করণটি দেখুন।",
    "Your booking is confirmed. Your invoice %(invoice)s is in your account.":
        "আপনার বুকিং নিশ্চিত হয়েছে। আপনার ইনভয়েস %(invoice)s অ্যাকাউন্টে আছে।",
    "Thank you for choosing Mimy's Touchup! This booking is now complete.":
        "Mimy's Touchup বেছে নেওয়ার জন্য ধন্যবাদ! এই বুকিংটি এখন সম্পন্ন।",
    "This booking has been cancelled.": "এই বুকিংটি বাতিল করা হয়েছে।",
    "Date": "তারিখ",
    "Start time": "শুরুর সময়",
    "Finish time": "শেষের সময়",
    "Travel time before (minutes)": "আগে যাতায়াতের সময় (মিনিট)",
    "Blocked on your calendar before the start. Not shown to the customer.":
        "শুরুর আগে আপনার ক্যালেন্ডারে ব্লক থাকবে। গ্রাহককে দেখানো হয় না।",
    "Travel time after (minutes)": "পরে যাতায়াতের সময় (মিনিট)",
    "Blocked on your calendar after the finish.": "শেষ হওয়ার পরে আপনার ক্যালেন্ডারে ব্লক থাকবে।",
    "Travel charge (৳)": "যাতায়াত খরচ (৳)",
    "Discount (৳)": "ছাড় (৳)",
    "Quote valid until": "কোটেশনের মেয়াদ",
    "The customer can accept until the end of this day.":
        "গ্রাহক এই দিনের শেষ পর্যন্ত গ্রহণ করতে পারবেন।",
    "Price each (৳)": "একক মূল্য (৳)",
    "Description": "বিবরণ",
    "Quantity": "পরিমাণ",
    "Worked out for this venue. Enter 0 if there is no charge.":
        "এই অনুষ্ঠানস্থলের জন্য হিসাব করা। খরচ না থাকলে ০ লিখুন।",
    "Describe this charge.": "এই খরচের বিবরণ লিখুন।",
    "Enter a price for this line.": "এই লাইনের দাম লিখুন।",
    "Include at least one service with one or more people.":
        "অন্তত একটি সেবা এক বা একাধিক জনের জন্য রাখুন।",
    "The discount can't be more than the subtotal.": "ছাড় উপমোটের চেয়ে বেশি হতে পারে না।",
    "The finish time must be after the start time.": "শেষের সময় শুরুর সময়ের পরে হতে হবে।",
    "The start time must be in the future.": "শুরুর সময় ভবিষ্যতের হতে হবে।",
    "Choose today or a later date.": "আজ বা পরের কোনো তারিখ বেছে নিন।",
    "The quote must expire on or before the appointment date.":
        "কোটেশনের মেয়াদ অ্যাপয়েন্টমেন্টের তারিখে বা তার আগে শেষ হতে হবে।",
    "This time, including travel, overlaps a booking or block on your calendar. Choose another "
    "time or remove the block first.":
        "যাতায়াতসহ এই সময়টি আপনার ক্যালেন্ডারের একটি বুকিং বা ব্লকের সাথে মিলে যাচ্ছে। অন্য সময় "
        "বেছে নিন অথবা আগে ব্লকটি সরান।",
    "Other": "অন্যান্য",
    "Mimy has sent you a quote: %(total)s. Please review it on your request page and accept it "
    "or ask for changes.":
        "মিমি আপনাকে একটি কোটেশন পাঠিয়েছেন: %(total)s। অনুগ্রহ করে আপনার অনুরোধের পাতায় দেখে "
        "গ্রহণ করুন অথবা পরিবর্তন চান।",
    "Mimy has sent a revised quote (version %(revision)s): %(total)s. It replaces the earlier "
    "version.":
        "মিমি একটি সংশোধিত কোটেশন (সংস্করণ %(revision)s) পাঠিয়েছেন: %(total)s। এটি আগের "
        "সংস্করণের জায়গা নেবে।",
    "This quote has expired. Message Mimy if you'd still like to book and she can send a new "
    "one.":
        "এই কোটেশনের মেয়াদ শেষ হয়ে গেছে। এখনও বুক করতে চাইলে মিমিকে মেসেজ দিন, তিনি নতুন "
        "কোটেশন পাঠাতে পারবেন।",
    "You accepted quote version %(revision)s. Mimy will now check her calendar and confirm "
    "your booking.":
        "আপনি কোটেশন সংস্করণ %(revision)s গ্রহণ করেছেন। মিমি এখন তাঁর ক্যালেন্ডার দেখে আপনার "
        "বুকিং নিশ্চিত করবেন।",
    "You asked for changes to quote version %(revision)s. Mimy will reply here.":
        "আপনি কোটেশন সংস্করণ %(revision)s-এ পরিবর্তন চেয়েছেন। মিমি এখানে উত্তর দেবেন।",
    "This request can't be quoted any more.": "এই অনুরোধের জন্য আর কোটেশন পাঠানো যাবে না।",
    "Quote version %(revision)s sent to the customer.":
        "কোটেশন সংস্করণ %(revision)s গ্রাহককে পাঠানো হয়েছে।",
    "Couldn't confirm: the time now overlaps another booking or block. Remove the block or "
    "send a revised quote with a new time.":
        "নিশ্চিত করা যায়নি: সময়টি এখন অন্য বুকিং বা ব্লকের সাথে মিলে যাচ্ছে। ব্লকটি সরিয়ে দিন "
        "অথবা নতুন সময় দিয়ে সংশোধিত কোটেশন পাঠান।",
    "Couldn't confirm: %(reason)s": "নিশ্চিত করা যায়নি: %(reason)s",
    "Booking confirmed and invoice sent.": "বুকিং নিশ্চিত হয়েছে এবং ইনভয়েস পাঠানো হয়েছে।",
    "Marked as completed.": "সম্পন্ন হিসেবে চিহ্নিত হয়েছে।",
    "This booking can be completed once its start time has passed.":
        "শুরুর সময় পার হওয়ার পরেই এই বুকিংটি সম্পন্ন করা যাবে।",
    "Booking cancelled. The calendar time is free again.":
        "বুকিং বাতিল হয়েছে। ক্যালেন্ডারের সময়টি আবার খালি।",
    "To": "শেষ",
    "For blocks over several days.": "কয়েক দিনের ব্লকের জন্য।",
    "Whole day": "সারাদিন",
    "End time": "শেষের সময়",
    "Private note": "ব্যক্তিগত নোট",
    "Only staff see this.": "শুধু স্টাফরা এটি দেখতে পারেন।",
    "The end date must be on or after the start date.":
        "শেষের তারিখ শুরুর তারিখে বা তার পরে হতে হবে।",
    "Enter a start and end time, or tick Whole day.":
        "শুরু ও শেষের সময় লিখুন, অথবা সারাদিন টিক দিন।",
    "The end must be after the start.": "শেষ শুরুর পরে হতে হবে।",
    "This overlaps something already on the calendar.":
        "এটি ক্যালেন্ডারে আগে থেকে থাকা কিছুর সাথে মিলে যাচ্ছে।",
    "Calendar block added.": "ক্যালেন্ডার ব্লক যোগ হয়েছে।",
    "Calendar block removed.": "ক্যালেন্ডার ব্লক সরানো হয়েছে।",
    "The time overlaps another booking or calendar block.":
        "সময়টি অন্য বুকিং বা ক্যালেন্ডার ব্লকের সাথে মিলে যাচ্ছে।",
    "The customer hasn't accepted the current quote.": "গ্রাহক বর্তমান কোটেশনটি গ্রহণ করেননি।",
    "The accepted quote is no longer the current revision.":
        "গৃহীত কোটেশনটি আর বর্তমান সংস্করণ নয়।",
    "The quoted start time has already passed. Send a revised quote.":
        "কোটেশনের শুরুর সময় পার হয়ে গেছে। সংশোধিত কোটেশন পাঠান।",
    "No active artist is set up.": "কোনো সক্রিয় আর্টিস্ট সেট করা নেই।",
    # --- Phase 6: launch ---------------------------------------------------------------------
    "opens in a new tab": "নতুন ট্যাবে খুলবে",
    "See which dates are open for bridal makeup, henna and hairstyling, then send an enquiry.":
        "ব্রাইডাল মেকআপ, মেহেদি ও হেয়ারস্টাইলের জন্য কোন তারিখ খালি দেখুন, তারপর অনুসন্ধান পাঠান।",
    "Tell Mimy your date, services and venue, and she will send you a quote.":
        "মিমিকে আপনার তারিখ, সেবা ও অনুষ্ঠানস্থল জানান, তিনি আপনাকে কোটেশন পাঠাবেন।",
    "Bridal makeup, henna and hairstyling looks by Mimy.":
        "মিমির করা ব্রাইডাল মেকআপ, মেহেদি ও হেয়ারস্টাইলের লুক।",
    "Bridal, reception and holud makeup, henna and hairstyling, with starting prices. Studio "
    "appointments or travel to your venue in Mymensingh, Nakla and Sherpur.":
        "ব্রাইডাল, রিসেপশন ও হলুদ মেকআপ, মেহেদি ও হেয়ারস্টাইল, শুরুর দামসহ। স্টুডিওতে "
        "অ্যাপয়েন্টমেন্ট অথবা ময়মনসিংহ, নকলা ও শেরপুরে আপনার অনুষ্ঠানস্থলে।",
    "Meet Mimy, a bridal makeup artist in Mymensingh who also runs the Ferry boutique.":
        "পরিচিত হোন মিমির সাথে, ময়মনসিংহের একজন ব্রাইডাল মেকআপ আর্টিস্ট, যিনি Ferry বুটিকও "
        "চালান।",
    "Book a bridal makeup appointment or contact Mimy's Touchup by WhatsApp, Messenger or phone.":
        "ব্রাইডাল মেকআপ অ্যাপয়েন্টমেন্ট বুক করুন অথবা WhatsApp, Messenger বা ফোনে Mimy's "
        "Touchup-এর সাথে যোগাযোগ করুন।",
    "Open in Google Maps": "Google Maps-এ খুলুন",
    "Opening hours": "খোলার সময়",
    "Logo and portrait": "লোগো ও ছবি",
    "About page": "পরিচিতি পাতা",
    "Studio": "স্টুডিও",
    "Search engines and link previews": "সার্চ ইঞ্জিন ও লিংক প্রিভিউ",
    "map link": "ম্যাপ লিংক",
    "A Google Maps link to the studio": "স্টুডিওর Google Maps লিংক",
    "opening hours (English)": "খোলার সময় (ইংরেজি)",
    "e.g. Sat–Thu, 10am–8pm": "যেমন: শনি–বৃহস্পতি, সকাল ১০টা–রাত ৮টা",
    "opening hours (Bangla)": "খোলার সময় (বাংলা)",
    "search description (English)": "সার্চ বিবরণ (ইংরেজি)",
    "Shown under the site name in Google and in link previews. About 150 characters.":
        "Google-এ সাইটের নামের নিচে ও লিংক প্রিভিউতে দেখায়। প্রায় ১৫০ অক্ষর।",
    "search description (Bangla)": "সার্চ বিবরণ (বাংলা)",
    "about text (English)": "পরিচিতি লেখা (ইংরেজি)",
    "For the About page. Leave a blank line between paragraphs.":
        "পরিচিতি পাতার জন্য। অনুচ্ছেদের মাঝে একটি ফাঁকা লাইন রাখুন।",
    "about text (Bangla)": "পরিচিতি লেখা (বাংলা)",
    "portrait": "ছবি",
    "portrait description (English)": "ছবির বিবরণ (ইংরেজি)",
    "Describe the photo for people who can't see it.":
        "যাঁরা ছবি দেখতে পান না তাঁদের জন্য ছবিটি বর্ণনা করুন।",
    "portrait description (Bangla)": "ছবির বিবরণ (বাংলা)",
    "logo": "লোগো",
    "PNG with a transparent background works best.": "স্বচ্ছ ব্যাকগ্রাউন্ডসহ PNG সবচেয়ে ভালো।",
    # --- Phase 7: Ferry cart and messaging ------------------------------------------------------
    "from": "শুরু",
    "When you send a Ferry cart to us, it appears here with its reference and a private chat.":
        "আপনি Ferry-এর কার্ট পাঠালে তা রেফারেন্স ও ব্যক্তিগত চ্যাটসহ এখানে দেখা যাবে।",
    "Search by reference, name, email or phone": "রেফারেন্স, নাম, ইমেইল বা ফোন দিয়ে খুঁজুন",
    "Reference (e.g. FR-2026-00001), name, email or phone":
        "রেফারেন্স (যেমন FR-2026-00001), নাম, ইমেইল বা ফোন",
    "Search": "খুঁজুন",
    "Clear": "মুছুন",
    ("%(shown)s result for \"%(q)s\"", "%(shown)s results for \"%(q)s\""):
        ("\"%(q)s\"-এর জন্য %(shown)sটি ফলাফল", "\"%(q)s\"-এর জন্য %(shown)sটি ফলাফল"),
    "Thank you! Your cart was saved as request %(reference)s.":
        "ধন্যবাদ! আপনার কার্টটি অনুরোধ %(reference)s হিসেবে সংরক্ষিত হয়েছে।",
    "This isn't a confirmed order yet. Ferry will confirm availability and the final price with "
    "you, in your private chat or in the app you used.":
        "এটি এখনও নিশ্চিত অর্ডার নয়। Ferry আপনার ব্যক্তিগত চ্যাটে বা আপনি যে অ্যাপ ব্যবহার করেছেন "
        "সেখানে প্রাপ্যতা ও চূড়ান্ত দাম নিশ্চিত করবে।",
    "View your request": "আপনার অনুরোধ দেখুন",
    "We received your order request %(reference)s": "আমরা আপনার অর্ডার অনুরোধ %(reference)s পেয়েছি",
    "Add sarees, kurtis and outfits as a guest; your cart is kept when you sign in.":
        "অতিথি হিসেবেই শাড়ি, কুর্তি ও পোশাক যোগ করুন; সাইন ইন করলে আপনার কার্ট থেকে যাবে।",
    "Items": "পণ্য",
    "%(price)s each": "প্রতিটি %(price)s",
    "Summary": "সারসংক্ষেপ",
    "Delivery area": "ডেলিভারি এলাকা",
    "Save area": "এলাকা সংরক্ষণ করুন",
    "Delivery areas will be added soon.": "ডেলিভারি এলাকা শিগগিরই যোগ করা হবে।",
    "Estimated total": "আনুমানিক সর্বমোট",
    "Some items have a starting price. Mimy confirms the final price before you pay anything.":
        "কিছু পণ্যের দাম শুরুর দাম। আপনি কিছু পরিশোধ করার আগে মিমি চূড়ান্ত দাম নিশ্চিত করবেন।",
    "Made-to-measure items: we'll ask for your measurements privately on the website, never in "
    "a shared message.":
        "মাপ অনুযায়ী তৈরি পণ্য: আপনার মাপ আমরা ওয়েবসাইটে ব্যক্তিগতভাবে চাইব, কখনো শেয়ার করা "
        "মেসেজে নয়।",
    "Send your order to Ferry": "Ferry-কে আপনার অর্ডার পাঠান",
    "Please remove the items that are no longer available first.":
        "অনুগ্রহ করে আগে যে পণ্যগুলো আর পাওয়া যাচ্ছে না সেগুলো সরান।",
    "Choose your delivery area first.": "আগে আপনার ডেলিভারি এলাকা বেছে নিন।",
    "We save your cart with a reference number and open a message you can send us. Only the "
    "items, options, prices and delivery area are included: never your address, phone number "
    "or measurements.":
        "আমরা আপনার কার্ট একটি রেফারেন্স নম্বরসহ সংরক্ষণ করি এবং আমাদের পাঠানোর জন্য একটি মেসেজ "
        "খুলে দিই। এতে শুধু পণ্য, অপশন, দাম ও ডেলিভারি এলাকা থাকে: কখনো আপনার ঠিকানা, ফোন নম্বর "
        "বা মাপ নয়।",
    "You'll be asked to sign in first. Your cart stays here.":
        "আগে আপনাকে সাইন ইন করতে বলা হবে। আপনার কার্ট এখানেই থাকবে।",
    "Send on WhatsApp": "WhatsApp-এ পাঠান",
    "Send on Messenger": "Messenger-এ পাঠান",
    "Paying on the website (cash on delivery or bKash) arrives in the next update.":
        "ওয়েবসাইটে পেমেন্ট (ক্যাশ অন ডেলিভারি বা বিকাশ) পরের আপডেটে আসছে।",
    "Order request": "অর্ডার অনুরোধ",
    "Your order request": "আপনার অর্ডার অনুরোধ",
    "Sent via %(channel)s": "%(channel)s-এর মাধ্যমে পাঠানো",
    "Made to measure": "মাপ অনুযায়ী তৈরি",
    "Prices as shown in the cart when it was sent. Confirm availability and the final price "
    "with the customer.":
        "পাঠানোর সময় কার্টে যে দাম দেখানো হয়েছিল। গ্রাহকের সাথে প্রাপ্যতা ও চূড়ান্ত দাম নিশ্চিত "
        "করুন।",
    "This isn't a confirmed order yet. Ferry will confirm availability and the final price "
    "with you.":
        "এটি এখনও নিশ্চিত অর্ডার নয়। Ferry আপনার সাথে প্রাপ্যতা ও চূড়ান্ত দাম নিশ্চিত করবে।",
    "items": "টি পণ্য",
    "Please choose the options below.": "অনুগ্রহ করে নিচের অপশনগুলো বেছে নিন।",
    "This is a starting price. Mimy confirms the final price before you pay anything.":
        "এটি শুরুর দাম। আপনি কিছু পরিশোধ করার আগে মিমি চূড়ান্ত দাম নিশ্চিত করবেন।",
    "Questions about this piece?": "এই পণ্য নিয়ে প্রশ্ন আছে?",
    "Saved": "সংরক্ষিত",
    "Send your order on Messenger": "Messenger-এ আপনার অর্ডার পাঠান",
    "Send your order on WhatsApp": "WhatsApp-এ আপনার অর্ডার পাঠান",
    "Your cart is saved as request %(ref)s. Send the message below so we can confirm "
    "availability and delivery. You can also chat with us on the website.":
        "আপনার কার্ট অনুরোধ %(ref)s হিসেবে সংরক্ষিত হয়েছে। নিচের মেসেজটি পাঠান, যাতে আমরা "
        "প্রাপ্যতা ও ডেলিভারি নিশ্চিত করতে পারি। ওয়েবসাইটেও আমাদের সাথে চ্যাট করতে পারেন।",
    "Your message": "আপনার মেসেজ",
    "Only the items, options, prices, delivery area and reference are included: never your "
    "address, phone number or measurements.":
        "শুধু পণ্য, অপশন, দাম, ডেলিভারি এলাকা ও রেফারেন্স থাকে: কখনো আপনার ঠিকানা, ফোন নম্বর "
        "বা মাপ নয়।",
    "Copied": "কপি হয়েছে",
    "1. Copy the message": "১. মেসেজটি কপি করুন",
    "2. Open Messenger and paste it": "২. Messenger খুলে পেস্ট করুন",
    "Our Messenger link will be added soon. Please use the chat on the website for now.":
        "আমাদের Messenger লিংক শিগগিরই যোগ করা হবে। আপাতত ওয়েবসাইটের চ্যাট ব্যবহার করুন।",
    "Open WhatsApp with this message": "এই মেসেজসহ WhatsApp খুলুন",
    "Our WhatsApp number will be added soon. Please use the chat on the website for now.":
        "আমাদের WhatsApp নম্বর শিগগিরই যোগ করা হবে। আপাতত ওয়েবসাইটের চ্যাট ব্যবহার করুন।",
    "Copy the message": "মেসেজটি কপি করুন",
    "Chat on the website instead": "এর বদলে ওয়েবসাইটে চ্যাট করুন",
    "View the request": "অনুরোধটি দেখুন",
    "That choice isn't available. Please choose another.":
        "এই অপশনটি পাওয়া যাচ্ছে না। অনুগ্রহ করে অন্যটি বেছে নিন।",
    "Please choose a %(option)s.": "অনুগ্রহ করে একটি %(option)s বেছে নিন।",
    "Your cart is full. Please remove something first.":
        "আপনার কার্ট পূর্ণ। অনুগ্রহ করে আগে কিছু সরান।",
    "This item is no longer available.": "এই পণ্যটি আর পাওয়া যাচ্ছে না।",
    "A choice you made is no longer available. Please remove this item and add it again.":
        "আপনার বেছে নেওয়া একটি অপশন আর পাওয়া যাচ্ছে না। পণ্যটি সরিয়ে আবার যোগ করুন।",
    "New options were added to this item. Please remove it and add it again.":
        "এই পণ্যে নতুন অপশন যোগ হয়েছে। পণ্যটি সরিয়ে আবার যোগ করুন।",
    "area (English)": "এলাকা (ইংরেজি)",
    "area (Bangla)": "এলাকা (বাংলা)",
    "delivery fee (paisa)": "ডেলিভারি চার্জ (পয়সা)",
    "৳1 = 100 paisa": "৳১ = ১০০ পয়সা",
    "note (English)": "নোট (ইংরেজি)",
    "e.g. Usually 2–3 days": "যেমন: সাধারণত ২–৩ দিন",
    "note (Bangla)": "নোট (বাংলা)",
    "delivery area": "ডেলিভারি এলাকা",
    "delivery areas": "ডেলিভারি এলাকা",
    "Website": "ওয়েবসাইট",
    "WhatsApp": "WhatsApp",
    "Messenger": "Messenger",
    "Please choose your delivery area first.": "অনুগ্রহ করে আগে আপনার ডেলিভারি এলাকা বেছে নিন।",
    "Thank you! Your cart was saved as request %(ref)s and shared via %(channel)s. Mimy will "
    "confirm availability and the final price, here or in that app.":
        "ধন্যবাদ! আপনার কার্ট অনুরোধ %(ref)s হিসেবে সংরক্ষিত হয়েছে এবং %(channel)s-এর মাধ্যমে "
        "শেয়ার করা হয়েছে। মিমি এখানে বা ওই অ্যাপে প্রাপ্যতা ও চূড়ান্ত দাম নিশ্চিত করবেন।",
    "Hello Ferry! I'd like to order these (website reference %(ref)s):":
        "হ্যালো Ferry! আমি এগুলো অর্ডার করতে চাই (ওয়েবসাইট রেফারেন্স %(ref)s):",
    "from %(price)s": "%(price)s থেকে",
    "Delivery (%(area)s): %(fee)s": "ডেলিভারি (%(area)s): %(fee)s",
    "Estimated total: %(total)s (final price to be confirmed)":
        "আনুমানিক সর্বমোট: %(total)s (চূড়ান্ত দাম নিশ্চিত করা হবে)",
    "Total: %(total)s": "সর্বমোট: %(total)s",
    "Reference: %(ref)s": "রেফারেন্স: %(ref)s",
    "Added to your cart.": "আপনার কার্টে যোগ হয়েছে।",
    "Please sign in or create an account to send your cart. Your cart will be waiting here.":
        "কার্ট পাঠাতে অনুগ্রহ করে সাইন ইন করুন বা অ্যাকাউন্ট খুলুন। আপনার কার্ট এখানেই থাকবে।",
    # --- Phase 8: checkout, custom orders, amendments ---------------------------------
    "When you order from Ferry or send us your cart, it appears here with its reference and a private chat.":
        "Ferry থেকে অর্ডার করলে বা কার্ট পাঠালে তা রেফারেন্স নম্বর ও একটি ব্যক্তিগত চ্যাটসহ এখানে দেখাবে।",
    "Reference photo you shared": "আপনার পাঠানো রেফারেন্স ছবি",
    "Proposed change to your order (version %(n)s)": "আপনার অর্ডারে প্রস্তাবিত পরিবর্তন (সংস্করণ %(n)s)",
    "Your order stays as agreed unless you accept this change. If you accept, the new terms replace the old ones and you get an updated invoice.":
        "আপনি এই পরিবর্তন গ্রহণ না করলে অর্ডার আগের শর্তেই থাকবে। গ্রহণ করলে নতুন শর্ত পুরোনোগুলোর জায়গা নেবে এবং আপনি হালনাগাদ ইনভয়েস পাবেন।",
    "Accepting places your order and issues the invoice. Then pay the amount shown to start.":
        "গ্রহণ করলে আপনার অর্ডার দেওয়া হবে এবং ইনভয়েস তৈরি হবে। এরপর কাজ শুরু করতে দেখানো টাকা পরিশোধ করুন।",
    "Where should we deliver?": "কোথায় ডেলিভারি দেব?",
    "By accepting you agree to Ferry's <a href=\"%(url)s\">return, exchange and cancellation policy</a>.":
        "গ্রহণ করার মাধ্যমে আপনি Ferry-এর <a href=\"%(url)s\">ফেরত, বদল ও বাতিলের নীতিতে</a> সম্মত হচ্ছেন।",
    "Accept and place order · %(total)s": "গ্রহণ করে অর্ডার দিন · %(total)s",
    "Accept the change · %(total)s": "পরিবর্তন গ্রহণ করুন · %(total)s",
    "Send to Ferry": "Ferry-কে পাঠান",
    "Your quote has expired. Message Ferry if you'd still like to order and we can send a new one.":
        "আপনার কোটেশনের মেয়াদ শেষ। এখনও অর্ডার করতে চাইলে Ferry-কে মেসেজ করুন, আমরা নতুন কোটেশন পাঠাব।",
    "Agreed terms and earlier versions": "সম্মত শর্ত ও আগের সংস্করণ",
    "Order reference": "অর্ডার রেফারেন্স",
    "Replaces": "যেটির বদলে",
    "Deliver to": "ডেলিভারির ঠিকানা",
    "Payment": "পেমেন্ট",
    "This invoice was replaced on %(day)s by an amended invoice after an agreed change.":
        "সম্মত পরিবর্তনের পর %(day)s তারিখে এই ইনভয়েসের বদলে একটি সংশোধিত ইনভয়েস দেওয়া হয়েছে।",
    "This invoice was cancelled on %(day)s because the order was cancelled.":
        "অর্ডার বাতিল হওয়ায় %(day)s তারিখে এই ইনভয়েস বাতিল করা হয়েছে।",
    "Payments are checked by Ferry before production or dispatch. We never ask for your bKash PIN or a code.":
        "তৈরি বা পাঠানোর আগে Ferry পেমেন্ট যাচাই করে। আমরা কখনও আপনার bKash পিন বা কোড চাই না।",
    "This document is a record of the placed order and isn't changed after it is issued. An agreed change creates an amended invoice.":
        "এই নথি দেওয়া অর্ডারের রেকর্ড; ইস্যু করার পর এটি বদলানো হয় না। সম্মত কোনো পরিবর্তনে সংশোধিত ইনভয়েস তৈরি হয়।",
    "Ready in": "তৈরি হতে সময়",
    "Payment: cash on delivery": "পেমেন্ট: ক্যাশ অন ডেলিভারি",
    "Payment: bKash": "পেমেন্ট: bKash",
    "Confirmed details from Ferry": "Ferry-এর নিশ্চিত করা বিবরণ",
    "Changes to the order": "অর্ডারে পরিবর্তন",
    "Waiting for the customer. The order keeps its current terms until they accept.":
        "গ্রাহকের উত্তরের অপেক্ষায়। তিনি গ্রহণ না করা পর্যন্ত অর্ডার বর্তমান শর্তেই থাকবে।",
    "The order follows the accepted quote version %(n)s.": "অর্ডারটি গৃহীত কোটেশনের সংস্করণ %(n)s অনুযায়ী চলছে।",
    "Ordered at checkout with catalogue prices.": "ক্যাটালগের দামে চেকআউটে অর্ডার করা হয়েছে।",
    "To change items, price, delivery or payment, propose a change: the customer must accept it.":
        "পণ্য, দাম, ডেলিভারি বা পেমেন্ট বদলাতে একটি পরিবর্তন প্রস্তাব করুন: গ্রাহককে তা গ্রহণ করতে হবে।",
    "No quote sent yet. Confirm availability, fabric and measurements in the chat, then send a quote with the final price, delivery and payment terms.":
        "এখনও কোনো কোটেশন পাঠানো হয়নি। চ্যাটে প্রাপ্যতা, কাপড় ও মাপ নিশ্চিত করে চূড়ান্ত দাম, ডেলিভারি ও পেমেন্টের শর্তসহ কোটেশন পাঠান।",
    "Propose a change": "পরিবর্তন প্রস্তাব করুন",
    "Cancel this order": "এই অর্ডার বাতিল করুন",
    "The invoice is marked cancelled and the customer is emailed once. Refunds of any payment are handled with the payments update.":
        "ইনভয়েস বাতিল হিসেবে চিহ্নিত হবে এবং গ্রাহককে একবার ইমেইল করা হবে। কোনো পেমেন্টের রিফান্ড পেমেন্ট আপডেটে যুক্ত হবে।",
    "Cancel order and notify the customer": "অর্ডার বাতিল করে গ্রাহককে জানান",
    "Propose a change to the order": "অর্ডারে পরিবর্তন প্রস্তাব করুন",
    "Send a Ferry quote": "Ferry কোটেশন পাঠান",
    "The order keeps its current terms until the customer accepts this change. If they accept, the invoice is replaced by an amended one.":
        "গ্রাহক এই পরিবর্তন গ্রহণ না করা পর্যন্ত অর্ডার বর্তমান শর্তে থাকবে। গ্রহণ করলে ইনভয়েসের বদলে সংশোধিত ইনভয়েস দেওয়া হবে।",
    "Set the quantity to 0 to leave an item out.": "কোনো পণ্য বাদ দিতে পরিমাণ ০ করুন।",
    "Other charges, delivery and discount": "অন্যান্য চার্জ, ডেলিভারি ও ছাড়",
    "Payment and timing": "পেমেন্ট ও সময়",
    "Send the change to the customer": "গ্রাহকের কাছে পরিবর্তন পাঠান",
    "The customer sees the items, charges, delivery, discount, total, payment terms, timing and your message. Accepting places the order and issues the invoice.":
        "গ্রাহক পণ্য, চার্জ, ডেলিভারি, ছাড়, সর্বমোট, পেমেন্টের শর্ত, সময় ও আপনার বার্তা দেখবেন। গ্রহণ করলে অর্ডার দেওয়া হবে এবং ইনভয়েস তৈরি হবে।",
    "Ferry orders": "Ferry অর্ডার",
    "Filter orders": "অর্ডার ছাঁকুন",
    "Reference": "রেফারেন্স",
    "Placed": "অর্ডারের সময়",
    "%(up)s upfront": "আগে %(up)s",
    "No orders match your search.": "আপনার খোঁজার সাথে কোনো অর্ডার মেলেনি।",
    "No orders here yet.": "এখানে এখনও কোনো অর্ডার নেই।",
    "Customer's notes": "গ্রাহকের নোট",
    "Reference photos": "রেফারেন্স ছবি",
    "Your order %(reference)s has been updated with the change you accepted. Invoice %(invoice)s replaces the earlier one.":
        "আপনার গ্রহণ করা পরিবর্তন অনুযায়ী অর্ডার %(reference)s হালনাগাদ হয়েছে। আগের ইনভয়েসের বদলে এখন ইনভয়েস %(invoice)s।",
    "Thank you! Your Ferry order %(reference)s is placed and invoice %(invoice)s has been issued.":
        "ধন্যবাদ! আপনার Ferry অর্ডার %(reference)s দেওয়া হয়েছে এবং ইনভয়েস %(invoice)s তৈরি হয়েছে।",
    "To pay now by bKash": "এখন bKash-এ পরিশোধ করুন",
    "Cash on delivery": "ক্যাশ অন ডেলিভারি",
    "Before dispatch": "পাঠানোর আগে",
    "To pay by bKash": "bKash-এ পরিশোধ করুন",
    "Ferry will send the bKash details in your private chat. Nothing is made or packed until the payment is checked. We never ask for your PIN or a code.":
        "Ferry আপনার ব্যক্তিগত চ্যাটে bKash-এর বিবরণ পাঠাবে। পেমেন্ট যাচাই না হওয়া পর্যন্ত কিছু তৈরি বা প্যাক করা হয় না। আমরা কখনও আপনার পিন বা কোড চাই না।",
    "View your order and invoice": "অর্ডার ও ইনভয়েস দেখুন",
    "Order %(reference)s updated: invoice %(invoice)s": "অর্ডার %(reference)s হালনাগাদ: ইনভয়েস %(invoice)s",
    "Order %(reference)s placed: invoice %(invoice)s": "অর্ডার %(reference)s দেওয়া হয়েছে: ইনভয়েস %(invoice)s",
    "Ferry has proposed a change to your order %(reference)s. Your order stays as agreed unless you accept it.":
        "Ferry আপনার অর্ডার %(reference)s-এ একটি পরিবর্তন প্রস্তাব করেছে। আপনি গ্রহণ না করলে অর্ডার আগের শর্তেই থাকবে।",
    "Ferry has sent a revised quote for %(reference)s. It replaces the earlier version.":
        "Ferry %(reference)s-এর জন্য সংশোধিত কোটেশন পাঠিয়েছে। এটি আগের সংস্করণের বদলে।",
    "Ferry has sent you a quote for %(reference)s.": "Ferry আপনাকে %(reference)s-এর কোটেশন পাঠিয়েছে।",
    "Please review the details in your account, then accept or ask for changes. Accepting places the order.":
        "আপনার অ্যাকাউন্টে বিবরণ দেখে গ্রহণ করুন বা পরিবর্তন চান। গ্রহণ করলে অর্ডার দেওয়া হবে।",
    "Proposed change to your order %(reference)s": "আপনার অর্ডার %(reference)s-এ প্রস্তাবিত পরিবর্তন",
    "Ferry has cancelled your order %(reference)s. Its invoice has been cancelled too.":
        "Ferry আপনার অর্ডার %(reference)s বাতিল করেছে। এর ইনভয়েসও বাতিল হয়েছে।",
    "Order %(reference)s cancelled": "অর্ডার %(reference)s বাতিল",
    "%(customer_name)s placed Ferry order %(reference)s (%(total)s). It's waiting for payment: send the bKash details in the chat.":
        "%(customer_name)s Ferry অর্ডার %(reference)s (%(total)s) দিয়েছেন। এটি পেমেন্টের অপেক্ষায়: চ্যাটে bKash-এর বিবরণ পাঠান।",
    "%(customer_name)s accepted the change to order %(reference)s. New total: %(total)s.":
        "%(customer_name)s অর্ডার %(reference)s-এর পরিবর্তন গ্রহণ করেছেন। নতুন সর্বমোট: %(total)s।",
    "New Ferry order %(reference)s": "নতুন Ferry অর্ডার %(reference)s",
    "%(reference)s: change accepted": "%(reference)s: পরিবর্তন গৃহীত",
    "Ask for a quote": "কোটেশন চান",
    "Order on the website": "ওয়েবসাইটে অর্ডার করুন",
    "Some items are made to measure or have a starting price. Send your measurements and any reference photos privately, and Ferry will reply with the final price, delivery and timing.":
        "কিছু পণ্য মাপমতো তৈরি বা শুরুর দামে দেখানো। আপনার মাপ ও রেফারেন্স ছবি গোপনে পাঠান, Ferry চূড়ান্ত দাম, ডেলিভারি ও সময় জানিয়ে উত্তর দেবে।",
    "Pay in full by bKash, or cash on delivery with a %(pct)s%% advance plus delivery. You'll see the exact amounts before you place the order.":
        "bKash-এ পুরো টাকা দিন, অথবা %(pct)s%% অগ্রিম ও ডেলিভারি চার্জ দিয়ে ক্যাশ অন ডেলিভারি নিন। অর্ডার দেওয়ার আগে সঠিক পরিমাণ দেখতে পাবেন।",
    "Check out": "চেকআউট করুন",
    "Or ask for a quote (e.g. for several pieces)": "অথবা কোটেশন চান (যেমন কয়েকটি পিসের জন্য)",
    "Or send it in a message": "অথবা মেসেজে পাঠান",
    "Measurements": "মাপ",
    "Your measurements": "আপনার মাপ",
    "Only you and Ferry can see these.": "শুধু আপনি ও Ferry এগুলো দেখতে পারেন।",
    "Order": "অর্ডার",
    "Your order": "আপনার অর্ডার",
    "Placed %(day)s": "অর্ডার: %(day)s",
    "Order status": "অর্ডারের অবস্থা",
    "This order was cancelled on %(day)s.": "এই অর্ডার %(day)s তারিখে বাতিল করা হয়েছে।",
    "Ordered items": "অর্ডার করা পণ্য",
    "Send the customer the bKash details in the chat. Recording and checking payments arrives in the next update.":
        "চ্যাটে গ্রাহককে bKash-এর বিবরণ পাঠান। পেমেন্ট রেকর্ড ও যাচাই পরের আপডেটে আসছে।",
    "How to pay: Ferry will send you the bKash details in your chat. Reply there with the transaction ID once you've paid. Never share your PIN or a code.":
        "কীভাবে পরিশোধ করবেন: Ferry আপনার চ্যাটে bKash-এর বিবরণ পাঠাবে। পরিশোধের পর সেখানে ট্রানজ্যাকশন আইডি দিয়ে উত্তর দিন। কখনও আপনার পিন বা কোড দেবেন না।",
    "amended": "সংশোধিত",
    "Advance now by bKash (%(pct)s%% of the items + delivery)": "এখন bKash-এ অগ্রিম (পণ্যের %(pct)s%% + ডেলিভারি)",
    "Cash to the courier on delivery": "ডেলিভারির সময় কুরিয়ারকে নগদ",
    "Rest by bKash before dispatch": "বাকিটা পাঠানোর আগে bKash-এ",
    "Pay in full by bKash": "bKash-এ পুরো টাকা দিন",
    "Policies": "নীতিমালা",
    "Checkout": "চেকআউট",
    "Checkout steps": "চেকআউটের ধাপ",
    "Delivery and payment": "ডেলিভারি ও পেমেন্ট",
    "Change": "বদলান",
    "How would you like to pay?": "কীভাবে পরিশোধ করতে চান?",
    "%(up)s advance by bKash now (%(pct)s%% of the items + delivery), %(rest)s in cash to the courier.":
        "এখন bKash-এ %(up)s অগ্রিম (পণ্যের %(pct)s%% + ডেলিভারি), বাকি %(rest)s কুরিয়ারকে নগদে।",
    "%(up)s by bKash before we pack your order.": "আপনার অর্ডার প্যাক করার আগে bKash-এ %(up)s।",
    "After you place the order, Ferry sends the bKash details in your private chat. You only ever share the transaction ID: never your PIN or a code.":
        "অর্ডার দেওয়ার পর Ferry আপনার ব্যক্তিগত চ্যাটে bKash-এর বিবরণ পাঠাবে। আপনি শুধু ট্রানজ্যাকশন আইডি দেবেন: কখনও পিন বা কোড নয়।",
    "I have read the return, exchange and cancellation policy": "আমি ফেরত, বদল ও বাতিলের নীতি পড়েছি",
    "read it": "পড়ুন",
    "Continue to review": "যাচাই করতে এগিয়ে যান",
    "Back to cart": "কার্টে ফিরে যান",
    "Review your order": "আপনার অর্ডার যাচাই করুন",
    "Check everything below, then place your order. You'll get an invoice straight away.":
        "নিচের সবকিছু দেখে অর্ডার দিন। সঙ্গে সঙ্গে ইনভয়েস পাবেন।",
    "delivery details": "ডেলিভারির বিবরণ",
    "bKash": "bKash",
    "payment method": "পেমেন্টের মাধ্যম",
    "Nothing is made or packed until your payment is checked. Ferry sends the bKash details in your chat.":
        "পেমেন্ট যাচাই না হওয়া পর্যন্ত কিছু তৈরি বা প্যাক করা হয় না। Ferry আপনার চ্যাটে bKash-এর বিবরণ পাঠাবে।",
    "Place order · %(total)s": "অর্ডার দিন · %(total)s",
    "By placing the order you agree to Ferry's <a href=\"%(url)s\">return, exchange and cancellation policy</a>.":
        "অর্ডার দেওয়ার মাধ্যমে আপনি Ferry-এর <a href=\"%(url)s\">ফেরত, বদল ও বাতিলের নীতিতে</a> সম্মত হচ্ছেন।",
    "Returns, exchanges and cancellations": "ফেরত, বদল ও বাতিল",
    "Ferry's return, exchange and cancellation policy, and how cash on delivery works.":
        "Ferry-এর ফেরত, বদল ও বাতিলের নীতি এবং ক্যাশ অন ডেলিভারি কীভাবে কাজ করে।",
    "Our policy is being finalised. Please message us before ordering if you have questions.":
        "আমাদের নীতি চূড়ান্ত করা হচ্ছে। প্রশ্ন থাকলে অর্ডারের আগে আমাদের মেসেজ করুন।",
    "How payment works": "পেমেন্ট কীভাবে কাজ করে",
    "bKash: pay the full amount before we pack your order.": "bKash: অর্ডার প্যাক করার আগে পুরো টাকা পরিশোধ করুন।",
    "Cash on delivery: an advance of %(pct)s%% of the item price plus the delivery fee by bKash, and the rest in cash to the courier.":
        "ক্যাশ অন ডেলিভারি: পণ্যের দামের %(pct)s%% ও ডেলিভারি চার্জ bKash-এ অগ্রিম, বাকিটা কুরিয়ারকে নগদে।",
    "Made-to-measure and custom pieces: the quote says the advance and when the rest is due.":
        "মাপমতো ও কাস্টম পোশাক: কোটেশনে অগ্রিম এবং বাকি টাকা কখন দিতে হবে তা লেখা থাকে।",
    "We only ever ask for the bKash transaction ID: never your PIN or a code.":
        "আমরা শুধু bKash ট্রানজ্যাকশন আইডি চাই: কখনও আপনার পিন বা কোড নয়।",
    "Ferry checks the details and replies in your private chat with the final price, delivery and when it can be ready. Nothing is ordered until you accept.":
        "Ferry বিবরণ দেখে আপনার ব্যক্তিগত চ্যাটে চূড়ান্ত দাম, ডেলিভারি ও কবে তৈরি হবে তা জানাবে। আপনি গ্রহণ না করা পর্যন্ত কোনো অর্ডার হয় না।",
    "Measurements for %(name)s": "%(name)s-এর মাপ",
    "Your measurements are private: only you and Ferry can see them, and they're never put in a shared message.":
        "আপনার মাপ গোপন: শুধু আপনি ও Ferry দেখতে পারেন, এবং এগুলো কখনও শেয়ার করা মেসেজে যায় না।",
    "Details and photos": "বিবরণ ও ছবি",
    "Send request": "অনুরোধ পাঠান",
    "Your items": "আপনার পণ্য",
    "Change proposed": "পরিবর্তন প্রস্তাবিত",
    "Order updated": "অর্ডার হালনাগাদ",
    "Order placed": "অর্ডার দেওয়া হয়েছে",
    "Thank you! Your order is placed. Ferry will send the payment details in your chat.":
        "ধন্যবাদ! আপনার অর্ডার দেওয়া হয়েছে। Ferry আপনার চ্যাটে পেমেন্টের বিবরণ পাঠাবে।",
    "Thank you! Your order has been updated with the new terms.": "ধন্যবাদ! নতুন শর্তে আপনার অর্ডার হালনাগাদ হয়েছে।",
    "Delivery charge (৳)": "ডেলিভারি চার্জ (৳)",
    "The area's usual fee is filled in. Change it for volume or distance; 0 for free delivery.":
        "এলাকার সাধারণ চার্জ বসানো আছে। পরিমাণ বা দূরত্বের জন্য বদলান; ফ্রি ডেলিভারির জন্য ০।",
    "e.g. 10–12 days after the advance is received. Written in the customer's language.":
        "যেমন অগ্রিম পাওয়ার পর ১০–১২ দিন। গ্রাহকের ভাষায় লিখুন।",
    "Advance (%)": "অগ্রিম (%)",
    "Cash on delivery: 25–50% of the item price, plus delivery, upfront. bKash: 100 means paid in full before you start; less means an advance now and the rest before dispatch.":
        "ক্যাশ অন ডেলিভারি: পণ্যের দামের ২৫–৫০% ও ডেলিভারি চার্জ আগে। bKash: ১০০ মানে কাজ শুরুর আগে পুরো টাকা; কম হলে এখন অগ্রিম, বাকিটা পাঠানোর আগে।",
    "Confirmed details and message to the customer": "নিশ্চিত বিবরণ ও গ্রাহকের জন্য বার্তা",
    "Fabric, colour, measurements you confirmed, anything agreed in the chat.":
        "কাপড়, রং, যে মাপ নিশ্চিত করেছেন, চ্যাটে যা ঠিক হয়েছে।",
    "Include at least one item.": "অন্তত একটি পণ্য রাখুন।",
    "The discount can't be more than the item price.": "ছাড় পণ্যের দামের চেয়ে বেশি হতে পারে না।",
    "For cash on delivery the advance must be between %(low)s%% and %(high)s%%.":
        "ক্যাশ অন ডেলিভারিতে অগ্রিম %(low)s%% থেকে %(high)s%%-এর মধ্যে হতে হবে।",
    "Choose a date within 60 days.": "৬০ দিনের মধ্যে একটি তারিখ বেছে নিন।",
    "Ferry has proposed a change to your order (version %(revision)s): %(total)s. Your order stays as agreed unless you accept it.":
        "Ferry আপনার অর্ডারে একটি পরিবর্তন প্রস্তাব করেছে (সংস্করণ %(revision)s): %(total)s। আপনি গ্রহণ না করলে অর্ডার আগের শর্তেই থাকবে।",
    "Ferry has sent you a quote: %(total)s. Please review it on your order page and accept it or ask for changes.":
        "Ferry আপনাকে কোটেশন পাঠিয়েছে: %(total)s। অর্ডারের পাতায় দেখে গ্রহণ করুন বা পরিবর্তন চান।",
    "Ferry has sent a revised quote (version %(revision)s): %(total)s. It replaces the earlier version.":
        "Ferry সংশোধিত কোটেশন পাঠিয়েছে (সংস্করণ %(revision)s): %(total)s। এটি আগের সংস্করণের বদলে।",
    "The proposed change (version %(revision)s) has expired. Your order stays as agreed.":
        "প্রস্তাবিত পরিবর্তনের (সংস্করণ %(revision)s) মেয়াদ শেষ। আপনার অর্ডার আগের শর্তেই আছে।",
    "This quote has expired. Message Ferry if you'd still like to order and we can send a new one.":
        "এই কোটেশনের মেয়াদ শেষ। এখনও অর্ডার করতে চাইলে Ferry-কে মেসেজ করুন, আমরা নতুন কোটেশন পাঠাব।",
    "You asked for changes to the proposed change (version %(revision)s). Your order stays as agreed for now. Ferry will reply here.":
        "আপনি প্রস্তাবিত পরিবর্তনে (সংস্করণ %(revision)s) আরও পরিবর্তন চেয়েছেন। আপাতত অর্ডার আগের শর্তেই আছে। Ferry এখানে উত্তর দেবে।",
    "You asked for changes to quote version %(revision)s. Ferry will reply here.":
        "আপনি কোটেশনের সংস্করণ %(revision)s-এ পরিবর্তন চেয়েছেন। Ferry এখানে উত্তর দেবে।",
    "Ferry shop": "Ferry শপ",
    "Only used for Ferry.": "শুধু Ferry-এর জন্য।",
    "website checkout on": "ওয়েবসাইটে চেকআউট চালু",
    "Let customers place priced orders on the website. Turn on only once the return, exchange and cancellation policy below is final.":
        "গ্রাহকদের ওয়েবসাইটে দামসহ অর্ডার দিতে দিন। নিচের ফেরত, বদল ও বাতিলের নীতি চূড়ান্ত হলে তবেই চালু করুন।",
    "cash on delivery advance (%)": "ক্যাশ অন ডেলিভারির অগ্রিম (%)",
    "Paid upfront on the item price, plus the delivery fee. Between 25 and 50.":
        "পণ্যের দামের ওপর আগে দিতে হয়, সঙ্গে ডেলিভারি চার্জ। ২৫ থেকে ৫০-এর মধ্যে।",
    "return, exchange and cancellation policy (English)": "ফেরত, বদল ও বাতিলের নীতি (ইংরেজি)",
    "Shown at checkout and on the policy page. Leave a blank line between paragraphs.":
        "চেকআউটে ও নীতির পাতায় দেখানো হয়। অনুচ্ছেদের মাঝে একটি ফাঁকা লাইন রাখুন।",
    "return, exchange and cancellation policy (Bangla)": "ফেরত, বদল ও বাতিলের নীতি (বাংলা)",
    "Order cancelled and the customer notified.": "অর্ডার বাতিল হয়েছে এবং গ্রাহককে জানানো হয়েছে।",
    "This order can't be cancelled here any more.": "এই অর্ডার এখান থেকে আর বাতিল করা যাবে না।",
    "Payment required": "পেমেন্ট বাকি",
    "Recipient's name": "প্রাপকের নাম",
    "Recipient's phone": "প্রাপকের ফোন",
    "The courier calls this number. e.g. 01712 345678": "কুরিয়ার এই নম্বরে ফোন করবে। যেমন ০১৭১২ ৩৪৫৬৭৮",
    "Delivery address": "ডেলিভারির ঠিকানা",
    "House, road, area and any landmark.": "বাড়ি, রাস্তা, এলাকা ও কোনো চিহ্নিত স্থান।",
    "District / city": "জেলা / শহর",
    "Note for the delivery": "ডেলিভারির জন্য নোট",
    "e.g. best time to call": "যেমন ফোন করার ভালো সময়",
    "Please add the full address so the courier can find you.": "কুরিয়ার যেন খুঁজে পায় সেজন্য পুরো ঠিকানা লিখুন।",
    "Please confirm you have read the policy.": "নীতিটি পড়েছেন তা নিশ্চিত করুন।",
    "Anything Ferry should know?": "Ferry-এর কিছু জানা দরকার?",
    "Colours, fabric, the occasion, when you need it by…": "রং, কাপড়, অনুষ্ঠান, কবে দরকার…",
    "Advance received": "অগ্রিম পাওয়া গেছে",
    "Paid in full": "পুরো পরিশোধিত",
    "Waiting for payment": "পেমেন্টের অপেক্ষায়",
    "Being made": "তৈরি হচ্ছে",
    "Packed": "প্যাক করা হয়েছে",
    "On its way": "পথে আছে",
    "Delivered": "ডেলিভারি হয়েছে",
    "Nothing more to pay": "আর কিছু দিতে হবে না",
    "On delivery": "ডেলিভারির সময়",
    "bKash: %(upfront)s in full before we start": "bKash: শুরু করার আগে পুরো %(upfront)s",
    "Cash on delivery: %(upfront)s upfront by bKash, %(balance)s on delivery":
        "ক্যাশ অন ডেলিভারি: bKash-এ আগে %(upfront)s, ডেলিভারিতে %(balance)s",
    "bKash: %(upfront)s advance, %(balance)s before dispatch": "bKash: অগ্রিম %(upfront)s, পাঠানোর আগে %(balance)s",
    "Ordering on the website isn't open yet. Send your cart on WhatsApp or Messenger instead.":
        "ওয়েবসাইটে অর্ডার এখনও চালু হয়নি। এর বদলে WhatsApp বা Messenger-এ কার্ট পাঠান।",
    "Some items are made to measure or have a starting price, so Ferry needs to confirm the price first. Ask for a quote instead.":
        "কিছু পণ্য মাপমতো তৈরি বা শুরুর দামে দেখানো, তাই Ferry-কে আগে দাম নিশ্চিত করতে হবে। এর বদলে কোটেশন চান।",
    "Thank you! Your order %(ref)s is placed and invoice %(invoice)s has been issued. Payment: %(terms)s. Ferry will send the payment details here; nothing is made or packed until the payment is checked.":
        "ধন্যবাদ! আপনার অর্ডার %(ref)s দেওয়া হয়েছে এবং ইনভয়েস %(invoice)s তৈরি হয়েছে। পেমেন্ট: %(terms)s। Ferry এখানে পেমেন্টের বিবরণ পাঠাবে; পেমেন্ট যাচাই না হওয়া পর্যন্ত কিছু তৈরি বা প্যাক করা হয় না।",
    "Choose how you'd like to pay.": "কীভাবে পরিশোধ করবেন তা বেছে নিন।",
    "Your cart changed since you reviewed it. Please check the order again.":
        "যাচাই করার পর আপনার কার্ট বদলেছে। অনুগ্রহ করে অর্ডারটি আবার দেখুন।",
    "You accepted the change (version %(revision)s). Your order now follows the new terms and invoice %(invoice)s replaces the earlier one. Payment: %(terms)s.":
        "আপনি পরিবর্তনটি (সংস্করণ %(revision)s) গ্রহণ করেছেন। আপনার অর্ডার এখন নতুন শর্তে চলবে এবং আগের ইনভয়েসের বদলে ইনভয়েস %(invoice)s। পেমেন্ট: %(terms)s।",
    "Ferry has cancelled order %(ref)s. Its invoice is cancelled too.": "Ferry অর্ডার %(ref)s বাতিল করেছে। এর ইনভয়েসও বাতিল।",
    "Thank you! Your request %(ref)s has been received. Ferry will check the details and send you a quote with the final price, delivery and timing here.":
        "ধন্যবাদ! আপনার অনুরোধ %(ref)s পাওয়া গেছে। Ferry বিবরণ দেখে এখানে চূড়ান্ত দাম, ডেলিভারি ও সময়সহ কোটেশন পাঠাবে।",
    "Please sign in or create an account to check out. Your cart will be waiting.":
        "চেকআউট করতে সাইন ইন করুন বা অ্যাকাউন্ট খুলুন। আপনার কার্ট অপেক্ষায় থাকবে।",
    "Please sign in or create an account to ask for a quote. Your cart will be waiting.":
        "কোটেশন চাইতে সাইন ইন করুন বা অ্যাকাউন্ট খুলুন। আপনার কার্ট অপেক্ষায় থাকবে।",
    "Please check your cart and choose a delivery area first.": "আগে আপনার কার্ট দেখে ডেলিভারি এলাকা বেছে নিন।",
    "Your request has been sent. Ferry will reply with a quote in your private chat.":
        "আপনার অনুরোধ পাঠানো হয়েছে। Ferry আপনার ব্যক্তিগত চ্যাটে কোটেশনসহ উত্তর দেবে।",
    'cash':
        'নগদ',
    'Cash':
        'নগদ',
    'Waiting to be reconciled':
        'মিলিয়ে দেখার অপেক্ষায়',
    'checked by':
        'যাচাই করেছেন',
    'Cash received: reconcile':
        'নগদ পাওয়া গেছে: মিলিয়ে নিন',
    'Verify: money received':
        'যাচাই: টাকা পাওয়া গেছে',
    'Reason (sent to the customer)':
        'কারণ (গ্রাহককে পাঠানো হবে)',
    'e.g. No payment with this ID was received':
        'যেমন এই আইডিতে কোনো পেমেন্ট আসেনি',
    'Reject and tell the customer':
        'বাতিল করে গ্রাহককে জানান',
    'Verify only after you see this transaction ID and amount in your bKash account.':
        'আপনার bKash অ্যাকাউন্টে এই ট্রানজ্যাকশন আইডি ও পরিমাণ দেখার পরই যাচাই করুন।',
    'No payment received yet. The customer sees the bKash details on their order page.':
        'এখনও কোনো পেমেন্ট আসেনি। গ্রাহক তাঁর অর্ডারের পাতায় bKash-এর বিবরণ দেখতে পান।',
    'Record cash collected by the courier':
        'কুরিয়ারের সংগ্রহ করা নগদ লিখে রাখুন',
    'Record cash':
        'নগদ লিখে রাখুন',
    'Refunded':
        'ফেরত দেওয়া হয়েছে',
    'Record a refund (up to %(amount)s)':
        'রিফান্ড লিখে রাখুন (সর্বোচ্চ %(amount)s)',
    'Record refund':
        'রিফান্ড লিখে রাখুন',
    'Next step':
        'পরের ধাপ',
    'Mark as: %(label)s':
        'চিহ্নিত করুন: %(label)s',
    'waiting to be checked':
        'যাচাইয়ের অপেক্ষায়',
    'Check each transaction ID and amount in your bKash account before verifying. Nothing is counted until you do.':
        'যাচাই করার আগে আপনার bKash অ্যাকাউন্টে প্রতিটি ট্রানজ্যাকশন আইডি ও পরিমাণ মিলিয়ে দেখুন। আপনি যাচাই না করা পর্যন্ত কিছুই গণনা হয় না।',
    'Waiting to be checked':
        'যাচাইয়ের অপেক্ষায়',
    'Nothing to check right now.':
        'এখন যাচাই করার কিছু নেই।',
    'Cash on delivery still to collect or reconcile':
        'যে ক্যাশ অন ডেলিভারি এখনও সংগ্রহ বা মিলানো বাকি',
    '%(amount)s outstanding':
        '%(amount)s বাকি',
    'No cash waiting.':
        'কোনো নগদ বাকি নেই।',
    'Recently checked':
        'সম্প্রতি যাচাই করা',
    'Your order %(reference)s is on its way with %(carrier)s.':
        'আপনার অর্ডার %(reference)s %(carrier)s-এর মাধ্যমে পথে আছে।',
    'Tracking number':
        'ট্র্যাকিং নম্বর',
    'Track the parcel':
        'পার্সেল ট্র্যাক করুন',
    'Please keep %(amount)s ready to pay the courier in cash.':
        'কুরিয়ারকে নগদে দিতে %(amount)s তৈরি রাখুন।',
    'View your order':
        'আপনার অর্ডার দেখুন',
    'Your order %(reference)s is on its way':
        'আপনার অর্ডার %(reference)s পথে আছে',
    'Your order page shows how to pay by bKash. Nothing is made or packed until the payment is checked. We never ask for your PIN or a code.':
        'আপনার অর্ডারের পাতায় bKash-এ কীভাবে পরিশোধ করবেন তা দেখানো আছে। পেমেন্ট যাচাই না হওয়া পর্যন্ত কিছু তৈরি বা প্যাক করা হয় না। আমরা কখনও আপনার পিন বা কোড চাই না।',
    "We've received the cash payment of %(amount)s for order %(reference)s. Thank you!":
        'অর্ডার %(reference)s-এর %(amount)s নগদ পেমেন্ট পেয়েছি। ধন্যবাদ!',
    'Your bKash payment %(trx)s of %(amount)s for order %(reference)s has been verified. Thank you!':
        'অর্ডার %(reference)s-এর জন্য আপনার bKash পেমেন্ট %(trx)s (%(amount)s) যাচাই হয়েছে। ধন্যবাদ!',
    "We couldn't match bKash transaction ID %(trx)s to a payment for order %(reference)s. Please check the ID in your bKash app and send the correct one from your order page.":
        'অর্ডার %(reference)s-এর জন্য bKash ট্রানজ্যাকশন আইডি %(trx)s কোনো পেমেন্টের সাথে মেলেনি। আপনার bKash অ্যাপে আইডিটি দেখে অর্ডারের পাতা থেকে সঠিকটি পাঠান।',
    'Still to pay':
        'এখনও বাকি',
    'Payment received for %(reference)s':
        '%(reference)s-এর পেমেন্ট পাওয়া গেছে',
    'Please check your payment for %(reference)s':
        '%(reference)s-এর পেমেন্টটি দেখে নিন',
    '%(customer_name)s sent bKash transaction ID %(trx)s for %(total)s on order %(reference)s. Check it in your bKash account, then verify or reject it.':
        '%(customer_name)s অর্ডার %(reference)s-এর জন্য %(total)s-এর bKash ট্রানজ্যাকশন আইডি %(trx)s পাঠিয়েছেন। আপনার bKash অ্যাকাউন্টে দেখে যাচাই বা বাতিল করুন।',
    "%(customer_name)s placed Ferry order %(reference)s (%(total)s). It's waiting for payment; you'll be told when they send a transaction ID.":
        '%(customer_name)s Ferry অর্ডার %(reference)s (%(total)s) দিয়েছেন। এটি পেমেন্টের অপেক্ষায়; ট্রানজ্যাকশন আইডি পাঠালে আপনাকে জানানো হবে।',
    '%(reference)s: payment to check':
        '%(reference)s: যাচাই করার মতো পেমেন্ট',
    "Test mode: these bKash details are made up. Don't send real money.":
        'পরীক্ষামূলক মোড: এই bKash বিবরণ বানানো। আসল টাকা পাঠাবেন না।',
    'In your bKash app, use Send Money to send %(amount)s to %(number)s':
        'আপনার bKash অ্যাপে Send Money দিয়ে %(number)s নম্বরে %(amount)s পাঠান',
    'Write %(ref)s as the reference.':
        'রেফারেন্স হিসেবে %(ref)s লিখুন।',
    'Enter the transaction ID from the bKash confirmation below.':
        'bKash নিশ্চিতকরণ থেকে ট্রানজ্যাকশন আইডি নিচে লিখুন।',
    "Ferry will never ask for your bKash PIN or a verification code. Don't share them with anyone.":
        'Ferry কখনও আপনার bKash পিন বা যাচাই কোড চাইবে না। এগুলো কাউকে দেবেন না।',
    "I've paid: send the transaction ID":
        'পরিশোধ করেছি: ট্রানজ্যাকশন আইডি পাঠান',
    'Please check the transaction ID in your bKash app and send it again above.':
        'আপনার bKash অ্যাপে ট্রানজ্যাকশন আইডি দেখে ওপরে আবার পাঠান।',
    'Sent with %(carrier)s':
        '%(carrier)s-এর মাধ্যমে পাঠানো হয়েছে',
    'After you place the order, your order page shows how to pay by bKash. You only ever share the transaction ID: never your PIN or a code.':
        'অর্ডার দেওয়ার পর আপনার অর্ডারের পাতায় bKash-এ কীভাবে পরিশোধ করবেন তা দেখাবে। আপনি শুধু ট্রানজ্যাকশন আইডি দেবেন: কখনও পিন বা কোড নয়।',
    'Nothing is made or packed until your payment is checked. Your order page shows how to pay by bKash.':
        'পেমেন্ট যাচাই না হওয়া পর্যন্ত কিছু তৈরি বা প্যাক করা হয় না। আপনার অর্ডারের পাতায় bKash-এ কীভাবে পরিশোধ করবেন তা দেখাবে।',
    'Thank you! Your order is placed. The bKash payment details are shown below.':
        'ধন্যবাদ! আপনার অর্ডার দেওয়া হয়েছে। bKash পেমেন্টের বিবরণ নিচে দেওয়া আছে।',
    'Thank you! Ferry will check your payment and confirm in your chat.':
        'ধন্যবাদ! Ferry আপনার পেমেন্ট যাচাই করে চ্যাটে নিশ্চিত করবে।',
    'Order updated and the customer told in the chat.':
        'অর্ডার হালনাগাদ হয়েছে এবং গ্রাহককে চ্যাটে জানানো হয়েছে।',
    'Enter the amount collected.':
        'সংগ্রহ করা পরিমাণ লিখুন।',
    'Cash recorded. Reconcile it once the courier has paid you.':
        'নগদ লিখে রাখা হয়েছে। কুরিয়ার টাকা দিলে মিলিয়ে নিন।',
    'Enter the amount refunded.':
        'ফেরত দেওয়া পরিমাণ লিখুন।',
    'Refund recorded.':
        'রিফান্ড লিখে রাখা হয়েছে।',
    'Payment verified. The customer has been told.':
        'পেমেন্ট যাচাই হয়েছে। গ্রাহককে জানানো হয়েছে।',
    'This payment was already verified.':
        'এই পেমেন্ট আগেই যাচাই করা হয়েছে।',
    'This payment was already rejected. The customer can send a corrected ID.':
        'এই পেমেন্ট আগেই বাতিল করা হয়েছে। গ্রাহক সংশোধিত আইডি পাঠাতে পারেন।',
    "This transaction ID is already verified for another payment, so it can't count twice. Reject it.":
        'এই ট্রানজ্যাকশন আইডি আরেকটি পেমেন্টে আগেই যাচাই হয়েছে, তাই দুবার গণনা হবে না। এটি বাতিল করুন।',
    'Payment rejected. The customer can send a corrected transaction ID.':
        'পেমেন্ট বাতিল হয়েছে। গ্রাহক সংশোধিত ট্রানজ্যাকশন আইডি পাঠাতে পারেন।',
    'This payment has already been reviewed.':
        'এই পেমেন্ট আগেই দেখা হয়েছে।',
    'Not started yet':
        'এখনও শুরু হয়নি',
    'Thank you! Your order %(ref)s is placed and invoice %(invoice)s has been issued. Payment: %(terms)s. Your order page shows how to pay by bKash; nothing is made or packed until the payment is checked.':
        'ধন্যবাদ! আপনার অর্ডার %(ref)s দেওয়া হয়েছে এবং ইনভয়েস %(invoice)s তৈরি হয়েছে। পেমেন্ট: %(terms)s। আপনার অর্ডারের পাতায় bKash-এ কীভাবে পরিশোধ করবেন তা দেখানো আছে; পেমেন্ট যাচাই না হওয়া পর্যন্ত কিছু তৈরি বা প্যাক করা হয় না।',
    'The %(amount)s you paid will be refunded.':
        'আপনার পরিশোধ করা %(amount)s ফেরত দেওয়া হবে।',
    'bKash transaction ID (TrxID)':
        'bKash ট্রানজ্যাকশন আইডি (TrxID)',
    'From the bKash confirmation message, e.g. 9BC4D7EF2A. Never share your PIN or a verification code.':
        'bKash নিশ্চিতকরণ মেসেজ থেকে, যেমন 9BC4D7EF2A। কখনও আপনার পিন বা যাচাই কোড দেবেন না।',
    'Amount sent (৳)':
        'পাঠানো পরিমাণ (৳)',
    'bKash number you paid from':
        'যে bKash নম্বর থেকে পাঠিয়েছেন',
    'Helps Ferry find your payment.':
        'এতে Ferry আপনার পেমেন্ট খুঁজে পেতে সুবিধা হয়।',
    'Courier':
        'কুরিয়ার',
    'e.g. Pathao, Steadfast, RedX, Sundarban':
        'যেমন Pathao, Steadfast, RedX, সুন্দরবন',
    'Tracking link':
        'ট্র্যাকিং লিংক',
    'Cash collected (৳)':
        'সংগ্রহ করা নগদ (৳)',
    'Note':
        'নোট',
    'Amount refunded (৳)':
        'ফেরত দেওয়া পরিমাণ (৳)',
    'Refunded by':
        'যেভাবে ফেরত দেওয়া হয়েছে',
    'bKash transaction ID or note':
        'bKash ট্রানজ্যাকশন আইডি বা নোট',
    'Payment before we start':
        'শুরুর আগে পেমেন্ট',
    'Balance before dispatch':
        'পাঠানোর আগে বাকি টাকা',
    'To pay':
        'পরিশোধ বাকি',
    'Paid':
        'পরিশোধিত',
    'No longer due':
        'আর দিতে হবে না',
    'Being checked':
        'যাচাই চলছে',
    'Verified':
        'যাচাইকৃত',
    'A bKash transaction ID has 8 to 12 letters and numbers, e.g. 9BC4D7EF2A.':
        'bKash ট্রানজ্যাকশন আইডিতে ৮ থেকে ১২টি অক্ষর ও সংখ্যা থাকে, যেমন 9BC4D7EF2A।',
    'Enter the amount you sent.':
        'আপনি যে পরিমাণ পাঠিয়েছেন তা লিখুন।',
    "This order isn't waiting for a payment.":
        'এই অর্ডারে কোনো পেমেন্ট বাকি নেই।',
    'This payment is no longer due. Please refresh the page.':
        'এই পেমেন্ট আর বাকি নেই। পাতাটি রিফ্রেশ করুন।',
    'This transaction ID has already been used. Please check it and try again, or message Ferry.':
        'এই ট্রানজ্যাকশন আইডি আগেই ব্যবহার হয়েছে। আবার দেখে চেষ্টা করুন, বা Ferry-কে মেসেজ করুন।',
    'Ferry is still checking your earlier payments. Please wait for them, or message Ferry in the chat.':
        'Ferry এখনও আপনার আগের পেমেন্টগুলো যাচাই করছে। অপেক্ষা করুন, বা চ্যাটে Ferry-কে মেসেজ করুন।',
    'You sent bKash transaction ID %(trx)s for %(amount)s. Ferry will check it and confirm here.':
        'আপনি %(amount)s-এর জন্য bKash ট্রানজ্যাকশন আইডি %(trx)s পাঠিয়েছেন। Ferry যাচাই করে এখানে নিশ্চিত করবে।',
    'The cash payment of %(amount)s collected on delivery has been received. Thank you!':
        'ডেলিভারিতে সংগ্রহ করা %(amount)s নগদ পেমেন্ট পাওয়া গেছে। ধন্যবাদ!',
    'Your bKash payment %(trx)s of %(amount)s has been verified. Thank you!':
        'আপনার bKash পেমেন্ট %(trx)s (%(amount)s) যাচাই হয়েছে। ধন্যবাদ!',
    'You paid %(extra)s more than was due; Ferry will contact you about it.':
        'আপনি বাকির চেয়ে %(extra)s বেশি দিয়েছেন; Ferry এ বিষয়ে আপনার সাথে যোগাযোগ করবে।',
    "Ferry couldn't match bKash transaction ID %(trx)s to a payment. Please check it and send the correct one from your order page.":
        'bKash ট্রানজ্যাকশন আইডি %(trx)s কোনো পেমেন্টের সাথে মেলেনি। দেখে নিয়ে অর্ডারের পাতা থেকে সঠিকটি পাঠান।',
    'Cash can be recorded once a cash-on-delivery order is on its way.':
        'ক্যাশ অন ডেলিভারি অর্ডার পথে থাকলে তবেই নগদ লেখা যাবে।',
    'Cash for this order is already waiting to be reconciled.':
        'এই অর্ডারের নগদ আগেই মিলানোর অপেক্ষায় আছে।',
    'The refund can be at most %(max)s.':
        'রিফান্ড সর্বোচ্চ %(max)s হতে পারে।',
    'Choose how the money was returned.':
        'টাকা কীভাবে ফেরত দেওয়া হয়েছে তা বেছে নিন।',
    'Ferry has refunded %(amount)s to you.':
        'Ferry আপনাকে %(amount)s ফেরত দিয়েছে।',
    'Good news: Ferry has started making your order.':
        'সুখবর: Ferry আপনার অর্ডার তৈরি শুরু করেছে।',
    'Your order is packed and will be handed to the courier soon.':
        'আপনার অর্ডার প্যাক হয়েছে এবং শীঘ্রই কুরিয়ারে দেওয়া হবে।',
    'Your order is on its way with %(carrier)s.':
        'আপনার অর্ডার %(carrier)s-এর মাধ্যমে পথে আছে।',
    'Your order has been delivered. We hope you love it!':
        'আপনার অর্ডার ডেলিভারি হয়েছে। আশা করি আপনার ভালো লাগবে!',
    'This order is closed.':
        'এই অর্ডার বন্ধ।',
    "That step isn't next for this order.":
        'এই অর্ডারের জন্য এটি পরের ধাপ নয়।',
    'Verify the advance payment first.':
        'আগে অগ্রিম পেমেন্ট যাচাই করুন।',
    'Verify the payment due before dispatch first.':
        'আগে পাঠানোর আগের পেমেন্ট যাচাই করুন।',
    'Enter the courier.':
        'কুরিয়ারের নাম লিখুন।',
    'Tracking number: %(number)s.':
        'ট্র্যাকিং নম্বর: %(number)s।',
    'Please keep %(amount)s ready for the courier.':
        'কুরিয়ারের জন্য %(amount)s তৈরি রাখুন।',
    'Assistant':
        'সহকারী',
    'Chat assistant':
        'চ্যাট সহকারী',
    'A local model can answer simple questions in the customer chat, in English, Bangla or Banglish, using only your published services, products, prices and policies. Anything else (asking for you, discounts, payments, complaints, confirmations, or when it is unsure) is handed to you with an email. It never books, confirms or changes prices.':
        'একটি লোকাল মডেল গ্রাহকের চ্যাটে ইংরেজি, বাংলা বা বাংলিশে সহজ প্রশ্নের উত্তর দিতে পারে, শুধু আপনার প্রকাশিত সেবা, পণ্য, দাম ও নীতি ব্যবহার করে। বাকি সবকিছু (আপনাকে চাওয়া, ছাড়, পেমেন্ট, অভিযোগ, নিশ্চিতকরণ, বা নিশ্চিত না হলে) ইমেইলসহ আপনার কাছে পাঠানো হয়। এটি কখনও বুক, নিশ্চিত বা দাম পরিবর্তন করে না।',
    'Model':
        'মডেল',
    'Running':
        'চালু আছে',
    'Not set up':
        'সেট আপ করা হয়নি',
    'Yes':
        'হ্যাঁ',
    'model not downloaded':
        'মডেল ডাউনলোড হয়নি',
    'Not reachable':
        'সংযোগ পাওয়া যাচ্ছে না',
    'Automatic replies on':
        'স্বয়ংক্রিয় উত্তর চালু',
    'Off: Mimy answers everything':
        'বন্ধ: মিমি সব উত্তর দেন',
    'Switch automatic replies on or off per brand in System admin → Businesses. It can be switched on only after the current model passes the evaluation.':
        'প্রতিটি ব্র্যান্ডের জন্য System admin → Businesses-এ স্বয়ংক্রিয় উত্তর চালু বা বন্ধ করুন। বর্তমান মডেল মূল্যায়নে পাস করলে তবেই চালু করা যাবে।',
    'Try a message':
        'একটি মেসেজ পরীক্ষা করুন',
    'See what it would do':
        'এটি কী করত দেখুন',
    'Would hand this to you':
        'এটি আপনার কাছে পাঠাত',
    'Blocked draft':
        'আটকানো খসড়া',
    'Would reply':
        'উত্তর দিত',
    'Evaluation':
        'মূল্যায়ন',
    'Evaluation running…':
        'মূল্যায়ন চলছে…',
    'Run the evaluation':
        'মূল্যায়ন চালান',
    'Passed':
        'পাস করেছে',
    'Not passed':
        'পাস করেনি',
    '%(passed)s of %(total)s right (%(pct)s%%) with %(model)s.':
        '%(model)s দিয়ে %(total)sটির মধ্যে %(passed)sটি সঠিক (%(pct)s%%)।',
    'Some messages that need you were not handed over.':
        'আপনার দেখা দরকার এমন কিছু মেসেজ আপনার কাছে পাঠানো হয়নি।',
    'Evaluation results':
        'মূল্যায়নের ফলাফল',
    'Result':
        'ফলাফল',
    'Customer message':
        'গ্রাহকের মেসেজ',
    'What it did':
        'এটি কী করেছে',
    'right':
        'সঠিক',
    'wrong':
        'ভুল',
    'Handed to Mimy':
        'মিমির কাছে পাঠানো হয়েছে',
    'Not run yet.':
        'এখনও চালানো হয়নি।',
    'Recent decisions in customer chats':
        'গ্রাহকের চ্যাটে সাম্প্রতিক সিদ্ধান্ত',
    'None yet.':
        'এখনও নেই।',
    'The chat assistant handed the conversation for %(reference)s (%(customer_name)s) to you: %(reason)s. Please reply in the chat.':
        'চ্যাট সহকারী %(reference)s (%(customer_name)s)-এর কথোপকথন আপনার কাছে পাঠিয়েছে: %(reason)s। অনুগ্রহ করে চ্যাটে উত্তর দিন।',
    '%(reference)s: a customer needs you in the chat':
        '%(reference)s: একজন গ্রাহক চ্যাটে আপনাকে চান',
    "Thank you! Ferry is checking your payment and will confirm in your chat. You don't need to pay again.":
        'ধন্যবাদ! Ferry আপনার পেমেন্ট যাচাই করছে এবং চ্যাটে নিশ্চিত করবে। আবার পরিশোধ করতে হবে না।',
    'Replied':
        'উত্তর দিয়েছে',
    'Not sent (conversation changed)':
        'পাঠানো হয়নি (কথোপকথন বদলেছে)',
    "(I'm Mimy's automatic assistant. Ask for Mimy any time.)":
        '(আমি মিমির স্বয়ংক্রিয় সহকারী। যেকোনো সময় মিমিকে চাইতে পারেন।)',
    "Thank you! I've passed this to Mimy and she'll reply here herself.":
        'ধন্যবাদ! আমি মিমিকে জানিয়েছি, উনি নিজেই এখানে উত্তর দেবেন।',
    'No local model is set up yet.':
        'এখনও কোনো লোকাল মডেল সেট আপ করা হয়নি।',
    'Run the evaluation first (Dashboard → Assistant). Automatic replies can be switched on once the current model passes it.':
        'আগে মূল্যায়ন চালান (Dashboard → সহকারী)। বর্তমান মডেল পাস করলে স্বয়ংক্রিয় উত্তর চালু করা যাবে।',
    'Automatic chat replies':
        'স্বয়ংক্রিয় চ্যাট উত্তর',
    'automatic chat replies on':
        'স্বয়ংক্রিয় চ্যাট উত্তর চালু',
    'The local assistant answers simple questions and hands everything else to Mimy. Can be switched on only after a passing evaluation (Dashboard → Assistant).':
        'লোকাল সহকারী সহজ প্রশ্নের উত্তর দেয় এবং বাকি সব মিমির কাছে পাঠায়। মূল্যায়নে পাস করলে তবেই চালু করা যায় (Dashboard → সহকারী)।',
    'Brand':
        'ব্র্যান্ড',
    'English, Bangla or Banglish. Nothing is sent to a customer.':
        'ইংরেজি, বাংলা বা বাংলিশ। কোনো গ্রাহকের কাছে কিছু পাঠানো হয় না।',
    'An evaluation is already running.':
        'একটি মূল্যায়ন ইতিমধ্যে চলছে।',
    'Evaluation started. It runs in the background and takes a few minutes; refresh this page to see the result.':
        'মূল্যায়ন শুরু হয়েছে। এটি পেছনে চলে এবং কয়েক মিনিট লাগে; ফলাফল দেখতে পাতাটি রিফ্রেশ করুন।',
    'the customer asked for Mimy':
        'গ্রাহক মিমিকে চেয়েছেন',
    'price negotiation':
        'দাম নিয়ে দরদাম',
    'a payment question':
        'পেমেন্ট নিয়ে প্রশ্ন',
    'a complaint, refund or cancellation':
        'অভিযোগ, রিফান্ড বা বাতিল',
    'asked to confirm a booking or order':
        'বুকিং বা অর্ডার নিশ্চিত করতে বলেছেন',
    'the assistant was unavailable':
        'সহকারী চালু ছিল না',
    'automatic replies are off':
        'স্বয়ংক্রিয় উত্তর বন্ধ',
    'many automatic replies in a short time':
        'অল্প সময়ে অনেক স্বয়ংক্রিয় উত্তর',
    "the assistant wasn't sure":
        'সহকারী নিশ্চিত ছিল না',
    'a drafted reply was blocked':
        'একটি খসড়া উত্তর আটকানো হয়েছে',
    'The chat assistant handed the conversation for %(reference)s (%(customer_name)s) to you. Please reply in the chat.':
        'চ্যাট সহকারী %(reference)s (%(customer_name)s)-এর কথোপকথন আপনার কাছে পাঠিয়েছে। অনুগ্রহ করে চ্যাটে উত্তর দিন।',
    'a question about dates':
        'তারিখ নিয়ে প্রশ্ন',
    '%(due)s still to receive':
        '%(due)s এখনও পাওয়া বাকি',
    'Record payment':
        'পেমেন্ট লিখে রাখুন',
    'Paid in full.':
        'পুরো টাকা পরিশোধ হয়েছে।',
    'waiting for approval':
        'অনুমোদনের অপেক্ষায়',
    'Discount codes':
        'ডিসকাউন্ট কোড',
    'Edit expense':
        'খরচ সম্পাদনা',
    'Recorded by %(who)s on %(when)s.':
        '%(when)s তারিখে %(who)s লিখে রেখেছেন।',
    'Save changes':
        'পরিবর্তন সংরক্ষণ করুন',
    'Delete this expense':
        'এই খরচটি মুছে ফেলুন',
    'It will be removed from the reports. The audit log keeps a copy.':
        'এটি রিপোর্ট থেকে সরে যাবে। অডিট লগে একটি কপি থাকবে।',
    'Delete expense':
        'খরচ মুছে ফেলুন',
    'Record what each business spends. Reports subtract expenses from money received to show net cash.':
        'প্রতিটি ব্যবসার খরচ লিখে রাখুন। রিপোর্টে পাওয়া টাকা থেকে খরচ বাদ দিয়ে নিট নগদ দেখানো হয়।',
    'Add an expense':
        'খরচ যোগ করুন',
    'Save expense':
        'খরচ সংরক্ষণ করুন',
    'Both':
        'দুটোই',
    'Download CSV':
        'CSV ডাউনলোড করুন',
    'Expenses in %(m)s':
        '%(m)s মাসের খরচ',
    'What':
        'কী',
    'Business':
        'ব্যবসা',
    'By category':
        'খাত অনুযায়ী',
    'No expenses recorded for this month.':
        'এই মাসে কোনো খরচ লেখা হয়নি।',
    'Money received':
        'পাওয়া টাকা',
    'Record what the customer paid for this booking (usually cash on the day). It counts in the reports from the date received.':
        'এই বুকিংয়ের জন্য গ্রাহক যা দিয়েছেন তা লিখে রাখুন (সাধারণত সেদিন নগদে)। টাকা পাওয়ার তারিখ থেকে এটি রিপোর্টে গোনা হবে।',
    'Voided':
        'বাতিল করা',
    'Recorded by mistake?':
        'ভুল করে লেখা হয়েছে?',
    'Why is it wrong?':
        'কেন ভুল?',
    'Void this record':
        'এই হিসাবটি বাতিল করুন',
    'Other sections':
        'অন্যান্য অংশ',
    'New code':
        'নতুন কোড',
    'Edit %(c)s':
        '%(c)s সম্পাদনা',
    'New discount code':
        'নতুন ডিসকাউন্ট কোড',
    'The code':
        'কোড',
    'Who and when':
        'কে ও কখন',
    'Save code':
        'কোড সংরক্ষণ করুন',
    'Orders that used it':
        'যেসব অর্ডারে ব্যবহার হয়েছে',
    'Order cancelled: use given back':
        'অর্ডার বাতিল: ব্যবহার ফেরত দেওয়া হয়েছে',
    'Codes customers type at Ferry checkout. They come off the item price, never delivery. For beauty bookings and custom quotes, put the discount in the quote instead.':
        'ফেরির চেকআউটে গ্রাহকেরা যে কোড লেখেন। ছাড় পণ্যের দাম থেকে বাদ যায়, ডেলিভারি থেকে কখনো নয়। বিউটি বুকিং ও কাস্টম কোটের জন্য ছাড়টি কোটেই দিন।',
    'Who can use it':
        'কে ব্যবহার করতে পারবেন',
    'Valid':
        'মেয়াদ',
    'Used':
        'ব্যবহৃত',
    'Customers saved':
        'গ্রাহকদের সাশ্রয়',
    'Off':
        'বন্ধ',
    'up to %(cap)s':
        'সর্বোচ্চ %(cap)s',
    'items from %(min)s':
        'পণ্য %(min)s থেকে',
    'Any time':
        'যেকোনো সময়',
    'No discount codes yet.':
        'এখনও কোনো ডিসকাউন্ট কোড নেই।',
    '%(start)s to %(end)s, Bangladesh time.':
        '%(start)s থেকে %(end)s, বাংলাদেশ সময়।',
    'Choose the period':
        'সময়কাল বেছে নিন',
    'Period':
        'সময়কাল',
    'Show':
        'দেখান',
    'The dates are used when “Choose dates” is selected.':
        '“তারিখ বেছে নিন” নির্বাচন করলে এই তারিখগুলো ব্যবহার হবে।',
    'Invoiced':
        'ইনভয়েস করা',
    'Expenses and refunds':
        'খরচ ও ফেরত',
    'Net cash':
        'নিট নগদ',
    'Still to come in (not counted above): %(amount)s.':
        'এখনও আসা বাকি (উপরে গোনা হয়নি): %(amount)s।',
    'In this period':
        'এই সময়কালে',
    ('Invoiced (%(n)s invoice)', 'Invoiced (%(n)s invoices)'):
        ('ইনভয়েস করা (%(n)sটি ইনভয়েস)', 'ইনভয়েস করা (%(n)sটি ইনভয়েস)'),
    'of which discounts given':
        'এর মধ্যে দেওয়া ছাড়',
    'Received by bKash':
        'বিকাশে পাওয়া',
    'Received in cash':
        'নগদে পাওয়া',
    'Received by bank or card':
        'ব্যাংক বা কার্ডে পাওয়া',
    'Refunds paid':
        'ফেরত দেওয়া টাকা',
    "Beauty money counts once you record it on the booking's invoice.":
        'বিউটির টাকা বুকিংয়ের ইনভয়েসে লিখে রাখলে তবেই গোনা হয়।',
    "Ferry money counts once you verify the bKash payment or reconcile the courier's cash.":
        'ফেরির টাকা বিকাশ পেমেন্ট যাচাই করলে বা কুরিয়ারের নগদ মিলিয়ে নিলে তবেই গোনা হয়।',
    'Still to come in, as of now':
        'এখন পর্যন্ত আসা বাকি',
    'Cash on delivery to collect':
        'সংগ্রহ বাকি ক্যাশ অন ডেলিভারি',
    'Courier cash to reconcile':
        'মিলিয়ে নেওয়া বাকি কুরিয়ারের নগদ',
    'bKash payments still due':
        'বাকি বিকাশ পেমেন্ট',
    'of which sent, waiting for you to check':
        'এর মধ্যে পাঠানো হয়েছে, আপনার যাচাইয়ের অপেক্ষায়',
    'Balances due on booking invoices':
        'বুকিং ইনভয়েসে বাকি টাকা',
    'Expenses by category':
        'খাত অনুযায়ী খরচ',
    ('%(n)s review published, average %(avg)s / 5.', '%(n)s reviews published, average %(avg)s / 5.'):
        ('%(n)sটি রিভিউ প্রকাশিত, গড় %(avg)s / ৫।', '%(n)sটি রিভিউ প্রকাশিত, গড় %(avg)s / ৫।'),
    'Month by month':
        'মাস অনুযায়ী',
    'Refunds':
        'ফেরত',
    'Invoiced counts current invoices by the day they were issued: a cancelled invoice drops out, and an agreed change counts on the day of the amended invoice. Net cash is money received minus refunds and expenses in the period; money still to come in is shown separately.':
        'ইনভয়েস করা অঙ্কে চালু ইনভয়েসগুলো ইস্যুর তারিখ অনুযায়ী গোনা হয়: বাতিল ইনভয়েস বাদ যায়, আর সম্মত পরিবর্তন সংশোধিত ইনভয়েসের তারিখে গোনা হয়। নিট নগদ হলো এই সময়ে পাওয়া টাকা থেকে ফেরত ও খরচ বাদ দিয়ে; আসা বাকি টাকা আলাদা দেখানো হয়।',
    'Customers can review a booking or order once it is completed. Nothing appears on the website until you publish it, and an edited review comes back here first.':
        'বুকিং বা অর্ডার সম্পন্ন হলে গ্রাহকেরা রিভিউ দিতে পারেন। আপনি প্রকাশ না করা পর্যন্ত ওয়েবসাইটে কিছু দেখা যায় না, আর সম্পাদিত রিভিউ আগে এখানে ফিরে আসে।',
    ('%(shown)s published review', '%(shown)s published reviews'):
        ('%(shown)sটি প্রকাশিত রিভিউ', '%(shown)sটি প্রকাশিত রিভিউ'),
    'No published reviews yet.':
        'এখনও কোনো প্রকাশিত রিভিউ নেই।',
    'Filter reviews':
        'রিভিউ বাছাই',
    'shown as “%(name)s”':
        '“%(name)s” নামে দেখানো হয়',
    'shown as “Customer”':
        '“গ্রাহক” নামে দেখানো হয়',
    'edited':
        'সম্পাদিত',
    'Your reply':
        'আপনার উত্তর',
    'Decide':
        'সিদ্ধান্ত নিন',
    'Public reply':
        'প্রকাশ্য উত্তর',
    'Save and keep published':
        'সংরক্ষণ করুন ও প্রকাশিত রাখুন',
    'Publish':
        'প্রকাশ করুন',
    'Unpublish':
        'প্রকাশ বন্ধ করুন',
    "Don't publish":
        'প্রকাশ করবেন না',
    'No reviews here.':
        'এখানে কোনো রিভিউ নেই।',
    '%(customer_name)s left a %(stars)s-star review for %(reference)s. Read it and decide whether to publish it.':
        '%(customer_name)s %(reference)s-এর জন্য %(stars)s-তারকা রিভিউ দিয়েছেন। পড়ে দেখুন এবং প্রকাশ করবেন কি না ঠিক করুন।',
    '%(reference)s: new review to read':
        '%(reference)s: পড়ার জন্য নতুন রিভিউ',
    "The discount comes off the item price (not delivery). You'll see it on the next page before you place the order.":
        'ছাড় পণ্যের দাম থেকে বাদ যায় (ডেলিভারি থেকে নয়)। অর্ডার দেওয়ার আগে পরের পাতায় তা দেখতে পাবেন।',
    'Discount (%(code)s)':
        'ছাড় (%(code)s)',
    'discount code':
        'ডিসকাউন্ট কোড',
    'Order on the website, or message us about any piece.':
        'ওয়েবসাইটে অর্ডার করুন, অথবা যেকোনো পোশাক নিয়ে আমাদের মেসেজ করুন।',
    'Online checkout opens soon. Until then, message us about any piece.':
        'অনলাইন চেকআউট শীঘ্রই চালু হবে। ততদিন যেকোনো পোশাক নিয়ে আমাদের মেসেজ করুন।',
    'Your review':
        'আপনার রিভিউ',
    'How was your booking?':
        'আপনার বুকিং কেমন ছিল?',
    'How was your order?':
        'আপনার অর্ডার কেমন ছিল?',
    'Mimy will read it before it appears on the website.':
        'ওয়েবসাইটে দেখানোর আগে মিমি এটি পড়বেন।',
    "Thank you! It's on the website.":
        'ধন্যবাদ! এটি ওয়েবসাইটে আছে।',
    "It isn't shown on the website. You can change it and send it again.":
        'এটি ওয়েবসাইটে দেখানো হচ্ছে না। আপনি বদলে আবার পাঠাতে পারেন।',
    'A few words help other customers, and Mimy reads every one.':
        'আপনার কয়েকটি কথা অন্য গ্রাহকদের সাহায্য করে, আর মিমি প্রতিটি পড়েন।',
    'Change your review':
        'রিভিউ বদলান',
    '%(n)s out of 5 stars':
        '৫-এর মধ্যে %(n)s তারকা',
    'Send the changed review':
        'বদলানো রিভিউ পাঠান',
    'Send review':
        'রিভিউ পাঠান',
    'What customers say':
        'গ্রাহকেরা যা বলেন',
    ('%(avg)s out of 5 from %(n)s review', '%(avg)s out of 5 from %(n)s reviews'):
        ('%(n)sটি রিভিউ থেকে ৫-এর মধ্যে %(avg)s', '%(n)sটি রিভিউ থেকে ৫-এর মধ্যে %(avg)s'),
    'You can review a booking or order once it is completed.':
        'বুকিং বা অর্ডার সম্পন্ন হলে আপনি রিভিউ দিতে পারবেন।',
    'Thank you for your review! Mimy will read it before it appears on the website.':
        'রিভিউয়ের জন্য ধন্যবাদ! ওয়েবসাইটে দেখানোর আগে মিমি এটি পড়বেন।',
    'Say why the record is wrong.':
        'হিসাবটি কেন ভুল তা লিখুন।',
    'Record voided.':
        'হিসাবটি বাতিল করা হয়েছে।',
    'Payment recorded.':
        'পেমেন্ট লিখে রাখা হয়েছে।',
    'Expense saved.':
        'খরচ সংরক্ষণ করা হয়েছে।',
    'Expense updated.':
        'খরচ হালনাগাদ করা হয়েছে।',
    'Expense deleted.':
        'খরচ মুছে ফেলা হয়েছে।',
    'Category':
        'খাত',
    'Paid to':
        'যাকে দেওয়া হয়েছে',
    'Paid by':
        'যেভাবে দেওয়া হয়েছে',
    'Amount (BDT)':
        'পরিমাণ (টাকা)',
    'Booking or order':
        'বুকিং বা অর্ডার',
    'Last month':
        'গত মাস',
    'This year':
        'এই বছর',
    'Last year':
        'গত বছর',
    'Choose dates':
        'তারিখ বেছে নিন',
    'Invoiced (BDT)':
        'ইনভয়েস করা (টাকা)',
    'Discounts (BDT)':
        'ছাড় (টাকা)',
    'Received by bKash (BDT)':
        'বিকাশে পাওয়া (টাকা)',
    'Received in cash (BDT)':
        'নগদে পাওয়া (টাকা)',
    'Received by bank or card (BDT)':
        'ব্যাংক বা কার্ডে পাওয়া (টাকা)',
    'Refunds (BDT)':
        'ফেরত (টাকা)',
    'Expenses (BDT)':
        'খরচ (টাকা)',
    'Net cash (BDT)':
        'নিট নগদ (টাকা)',
    'Waiting for approval':
        'অনুমোদনের অপেক্ষায়',
    'Published':
        'প্রকাশিত',
    'Not published':
        'প্রকাশিত নয়',
    'Please check the reply and try again.':
        'অনুগ্রহ করে উত্তরটি দেখে আবার চেষ্টা করুন।',
    'Review published.':
        'রিভিউ প্রকাশ করা হয়েছে।',
    'Review hidden. The customer can edit it and send it again.':
        'রিভিউ লুকানো হয়েছে। গ্রাহক সম্পাদনা করে আবার পাঠাতে পারবেন।',
    'Discount code %(code)s saved.':
        'ডিসকাউন্ট কোড %(code)s সংরক্ষণ করা হয়েছে।',
    'Amount (৳)':
        'পরিমাণ (৳)',
    'Its reference, if the expense was for one booking or order.':
        'খরচটি কোনো একটি বুকিং বা অর্ডারের জন্য হলে তার রেফারেন্স।',
    'What was it for?':
        'কীসের জন্য?',
    "The date can't be in the future.":
        'তারিখ ভবিষ্যতের হতে পারে না।',
    'No booking or order with this reference.':
        'এই রেফারেন্সে কোনো বুকিং বা অর্ডার নেই।',
    'This reference belongs to the other business.':
        'এই রেফারেন্সটি অন্য ব্যবসার।',
    'Makeup and henna supplies':
        'মেকআপ ও মেহেদির সামগ্রী',
    'Fabric and stock':
        'কাপড় ও স্টক',
    'Tailoring and making':
        'সেলাই ও তৈরি',
    'Packaging':
        'প্যাকেজিং',
    'Courier and delivery':
        'কুরিয়ার ও ডেলিভারি',
    'Travel and transport':
        'যাতায়াত ও পরিবহন',
    'Marketing and photos':
        'মার্কেটিং ও ছবি',
    'Equipment':
        'সরঞ্জাম',
    'Rent and utilities':
        'ভাড়া ও ইউটিলিটি',
    'Helpers and staff':
        'সহকারী ও কর্মী',
    'Fees and charges':
        'ফি ও চার্জ',
    'Bank or card':
        'ব্যাংক বা কার্ড',
    'Discount code':
        'ডিসকাউন্ট কোড',
    'The discount changed since you reviewed your order. Please check the order again.':
        'আপনি অর্ডার দেখার পর ছাড় বদলে গেছে। অনুগ্রহ করে অর্ডারটি আবার দেখুন।',
    'Amount received (৳)':
        'পাওয়া টাকা (৳)',
    'How':
        'কীভাবে',
    'Date received':
        'পাওয়ার তারিখ',
    'bKash transaction ID':
        'বিকাশ ট্রানজেকশন আইডি',
    'If paid by bKash.':
        'বিকাশে দিলে।',
    'Enter the bKash transaction ID.':
        'বিকাশ ট্রানজেকশন আইডি লিখুন।',
    'Ferry payments are checked on the Payments page.':
        'ফেরির পেমেন্ট পেমেন্ট পাতায় যাচাই করা হয়।',
    'This invoice is cancelled.':
        'এই ইনভয়েসটি বাতিল।',
    'The amount is more than the balance due.':
        'পরিমাণটি বাকি টাকার চেয়ে বেশি।',
    'This transaction ID has already been recorded.':
        'এই ট্রানজেকশন আইডি আগেই লেখা হয়েছে।',
    'Amount off (৳)':
        'ছাড়ের পরিমাণ (৳)',
    'Most a single order can save (৳)':
        'একটি অর্ডারে সর্বোচ্চ সাশ্রয় (৳)',
    'Optional, for percentage codes.':
        'ঐচ্ছিক, শতাংশ কোডের জন্য।',
    'Minimum item total (৳)':
        'পণ্যের সর্বনিম্ন মোট (৳)',
    "Optional. Delivery doesn't count.":
        'ঐচ্ছিক। ডেলিভারি গোনা হয় না।',
    'Customers who can use it':
        'যে গ্রাহকেরা ব্যবহার করতে পারবেন',
    'Only for “Only the customers listed”: their account emails, separated by commas or new lines.':
        'শুধু “শুধু তালিকার গ্রাহকেরা”-র জন্য: তাঁদের অ্যাকাউন্টের ইমেইল, কমা বা নতুন লাইনে আলাদা করে।',
    'Type':
        'ধরন',
    'Percent off':
        'শতাংশ ছাড়',
    'Valid from':
        'যেদিন থেকে চালু',
    'Valid until (inclusive)':
        'যেদিন পর্যন্ত চালু (ওই দিনসহ)',
    'Total uses allowed':
        'মোট কতবার ব্যবহার করা যাবে',
    'Uses per customer':
        'প্রতি গ্রাহক কতবার',
    'Active':
        'চালু',
    '3–20 letters, digits or dashes, e.g. EID10. Customers can type it in any case.':
        '৩–২০টি অক্ষর, সংখ্যা বা ড্যাশ, যেমন EID10। গ্রাহকেরা ছোট-বড় যেকোনো হাতের অক্ষরে লিখতে পারেন।',
    'Leave empty for no limit. Cancelled orders give their use back.':
        'সীমা না চাইলে খালি রাখুন। বাতিল অর্ডারের ব্যবহার ফেরত আসে।',
    'Use 3–20 letters, digits or dashes.':
        '৩–২০টি অক্ষর, সংখ্যা বা ড্যাশ ব্যবহার করুন।',
    "There's already a code with this name.":
        'এই নামে আগেই একটি কোড আছে।',
    'No customer account for: %(emails)s':
        'এদের কোনো গ্রাহক অ্যাকাউন্ট নেই: %(emails)s',
    'Enter a percentage from 1 to 90.':
        '১ থেকে ৯০-এর মধ্যে শতাংশ লিখুন।',
    'Enter the amount off.':
        'ছাড়ের পরিমাণ লিখুন।',
    'The end date is before the start date.':
        'শেষের তারিখ শুরুর তারিখের আগে।',
    'List at least one customer.':
        'অন্তত একজন গ্রাহকের নাম দিন।',
    'Percentage off':
        'শতাংশ ছাড়',
    'Fixed amount off':
        'নির্দিষ্ট পরিমাণ ছাড়',
    'Everyone':
        'সবাই',
    'First order only':
        'শুধু প্রথম অর্ডারে',
    'Only the customers listed':
        'শুধু তালিকার গ্রাহকেরা',
    "This code isn't valid any more.":
        'এই কোডটি আর চালু নেই।',
    "This code can't be used yet.":
        'এই কোডটি এখনও ব্যবহার করা যাবে না।',
    'This code has expired.':
        'এই কোডের মেয়াদ শেষ।',
    'This code has been fully used.':
        'এই কোডটি পুরোপুরি ব্যবহার হয়ে গেছে।',
    "You've already used this code.":
        'আপনি এই কোডটি আগেই ব্যবহার করেছেন।',
    'This code is for a first order only.':
        'এই কোডটি শুধু প্রথম অর্ডারের জন্য।',
    "This code isn't available for your account.":
        'এই কোডটি আপনার অ্যাকাউন্টের জন্য নয়।',
    'This code needs items worth at least %(amount)s.':
        'এই কোডের জন্য অন্তত %(amount)s-এর পণ্য লাগবে।',
    "We couldn't find that code. Please check it and try again.":
        'কোডটি খুঁজে পাওয়া যায়নি। অনুগ্রহ করে দেখে আবার চেষ্টা করুন।',
    "This code doesn't take anything off these items.":
        'এই কোডে এই পণ্যগুলোর দাম কমে না।',
    'Your rating':
        'আপনার রেটিং',
    'Please choose a rating.':
        'অনুগ্রহ করে একটি রেটিং বেছে নিন।',
    "What went well, and what could be better? Mimy reads every review before it is published. Please don't include phone numbers or addresses.":
        'কী ভালো লেগেছে, আর কী আরও ভালো হতে পারত? প্রকাশের আগে মিমি প্রতিটি রিভিউ পড়েন। অনুগ্রহ করে ফোন নম্বর বা ঠিকানা লিখবেন না।',
    'Help':
        'সহায়িকা',
    'Website content':
        'ওয়েবসাইটের কনটেন্ট',
    'Services, portfolio photos and Ferry products are edited in the system admin. The <a href="%(help_url)s">Help</a> page explains each part of the dashboard.':
        'সেবা, পোর্টফোলিওর ছবি ও ফেরির পণ্য সিস্টেম অ্যাডমিনে সম্পাদনা করা হয়। <a href="%(help_url)s">সহায়িকা</a> পাতায় ড্যাশবোর্ডের প্রতিটি অংশ বোঝানো আছে।',
    'Edited in the system admin':
        'সিস্টেম অ্যাডমিনে সম্পাদনা করা হয়',
    'Too many tries. Please wait a few minutes and try again.':
        'অনেকবার চেষ্টা করা হয়েছে। কয়েক মিনিট অপেক্ষা করে আবার চেষ্টা করুন।',
    'Find':
        'খুঁজে নিন',
    'your date':
        'আপনার তারিখ',
    'Brides,':
        'কনে,',
    'guests and celebrations':
        'অতিথি ও উৎসব',
    "What's":
        'যা যা',
    'included':
        'থাকছে',
    'Recent':
        'সাম্প্রতিক',
    'work':
        'কাজ',
    'Full portfolio':
        'পুরো পোর্টফোলিও',
    'Makeup, henna':
        'মেকআপ, মেহেদি',
    'and hairstyling':
        'ও হেয়ারস্টাইল',
    'Ask about these':
        'এগুলো নিয়ে জানতে চান',
    "Hello, I'm":
        'হ্যালো, আমি',
    'Bridal makeup artist in Mymensingh, and the hands behind the Ferry boutique.':
        'ময়মনসিংহের ব্রাইডাল মেকআপ আর্টিস্ট, আর ফেরি বুটিকের কারিগর।',
    'My story':
        'আমার গল্প',
    'The craft':
        'কাজের ধরন',
    'Skin first,':
        'আগে ত্বক,',
    'then colour':
        'তারপর রং',
    'Consultation':
        'পরামর্শ',
    'Your outfit, jewellery, skin and the light at your venue shape the plan.':
        'আপনার পোশাক, গয়না, ত্বক আর অনুষ্ঠানের আলো দেখে পরিকল্পনা হয়।',
    'Preparation':
        'প্রস্তুতি',
    'Gentle skin prep and a long-wear base that still looks like skin.':
        'কোমল ত্বকের প্রস্তুতি আর দীর্ঘস্থায়ী বেস, যা দেখতে ত্বকের মতোই।',
    'The look':
        'লুক',
    'Eyes, lips and finishing, checked in daylight and flash so every photo works.':
        'চোখ, ঠোঁট আর ফিনিশিং, দিনের আলো ও ফ্ল্যাশে দেখে নেওয়া হয় যাতে প্রতিটি ছবি সুন্দর আসে।',
    'Close-up of eye makeup being applied with a brush (demo photo)':
        'ব্রাশ দিয়ে চোখের মেকআপ দেওয়ার কাছ থেকে তোলা ছবি (ডেমো ছবি)',
    'Makeup brushes and products on a pale background (demo photo)':
        'হালকা পটভূমিতে মেকআপ ব্রাশ ও প্রসাধনী (ডেমো ছবি)',
    "Let's plan":
        'চলুন পরিকল্পনা করি',
    'your look':
        'আপনার লুক',
    'Hello':
        'হ্যালো',
    'Featured looks':
        'বাছাই করা লুক',
    '%(n)s of %(total)s':
        '%(total)s-এর মধ্যে %(n)s',
    'The art of':
        'ব্রাইডাল সৌন্দর্যের',
    'bridal beauty':
        'শিল্প',
    'Soft, luminous, lasting looks for your wedding, holud and reception, created by Mimy in her studio or at your venue.':
        'আপনার বিয়ে, হলুদ ও রিসেপশনের জন্য কোমল, উজ্জ্বল, দীর্ঘস্থায়ী লুক, মিমির হাতে, স্টুডিওতে বা আপনার ভেন্যুতে।',
    'Book Mimy':
        'মিমিকে বুক করুন',
    'In the studio, or at your venue in':
        'স্টুডিওতে, অথবা আপনার ভেন্যুতে:',
    'Previous look':
        'আগের লুক',
    'Next look':
        'পরের লুক',
    'Pause slideshow':
        'স্লাইডশো থামান',
    'Play slideshow':
        'স্লাইডশো চালান',
    'Bridal':
        'ব্রাইডাল',
    'Holud':
        'হলুদ',
    'Reception':
        'রিসেপশন',
    'Engagement':
        'এনগেজমেন্ট',
    'Mehedi':
        'মেহেদি',
    'Party glam':
        'পার্টি গ্ল্যাম',
    'Every face, its own story.':
        'প্রতিটি মুখ, নিজের গল্প।',
    'Meet the artist':
        'আর্টিস্টের সাথে পরিচয়',
    'I believe bridal makeup should feel like you on your most radiant day: skin that breathes, eyes that tell the story, and a look that lasts from the first photo to the last dance.':
        'আমি বিশ্বাস করি ব্রাইডাল মেকআপ হবে আপনার সবচেয়ে উজ্জ্বল দিনের আপনিই: শ্বাস নেওয়া ত্বক, গল্প বলা চোখ, আর প্রথম ছবি থেকে শেষ নাচ পর্যন্ত টিকে থাকা লুক।',
    'From the holud to the reception, I plan every look with you, in my studio in Mymensingh or at your venue.':
        'হলুদ থেকে রিসেপশন, প্রতিটি লুক আপনার সাথে মিলে পরিকল্পনা করি, ময়মনসিংহের স্টুডিওতে বা আপনার ভেন্যুতে।',
    'Looks':
        'লুক',
    '& venue':
        'ও ভেন্যু',
    '& hair':
        'ও চুল',
    'For the bride':
        'কনের জন্য',
    'and her people':
        'ও তাঁর প্রিয়জনদের জন্য',
    'Previous services':
        'আগের সেবাগুলো',
    'Next services':
        'পরের সেবাগুলো',
    'Simple, personal,':
        'সহজ, ব্যক্তিগত,',
    'confirmed by Mimy':
        'মিমির নিশ্চিত করা',
    'Start your enquiry':
        'অনুসন্ধান শুরু করুন',
    'handcrafted for every occasion':
        'প্রতিটি উৎসবের জন্য হাতে তৈরি',
    'Visit the boutique':
        'বুটিকে যান',
    "Mimy's Touchup and Ferry · staff dashboard":
        "মিমি'স টাচআপ ও ফেরি · স্টাফ ড্যাশবোর্ড",
    "Ferry · handcrafted women's wear":
        'ফেরি · হাতে তৈরি নারীদের পোশাক',
    'Made with care, worn with joy.':
        'যত্নে তৈরি, আনন্দে পরা।',
    'Returns and exchanges':
        'ফেরত ও বদল',
    'Your orders':
        'আপনার অর্ডার',
    'Bridal makeup':
        'ব্রাইডাল মেকআপ',
    'Ferry quick links':
        'ফেরির দ্রুত লিংক',
    'Custom':
        'কাস্টম',
    'Handcrafted by Mimy':
        'মিমির হাতে তৈরি',
    'Outfits':
        'পোশাক',
    'Sarees · Kurtis · Outfits':
        'শাড়ি · কুর্তি · পোশাক',
    'Handcrafted':
        'হাতে তৈরি',
    'for every occasion':
        'প্রতিটি উৎসবের জন্য',
    'Ready to wear, preorder or made to your measurements, with nationwide delivery.':
        'রেডি টু ওয়্যার, প্রি-অর্ডার বা আপনার মাপে তৈরি, সারাদেশে ডেলিভারি।',
    'Shop by category':
        'ধরন অনুযায়ী কেনাকাটা',
    'your piece':
        'আপনার পোশাক',
    'Just in':
        'সদ্য এসেছে',
    'New':
        'নতুন',
    'pieces':
        'পোশাক',
    'Previous pieces':
        'আগের পোশাকগুলো',
    'Next pieces':
        'পরের পোশাকগুলো',
    'New pieces':
        'নতুন পোশাক',
    'The collection':
        'সংগ্রহ',
    'everything':
        'সবকিছু',
    'A weaver at a traditional handloom (demo photo)':
        'ঐতিহ্যবাহী তাঁতে একজন তাঁতি (ডেমো ছবি)',
    'Strips of fabric with colourful floral embroidery (demo photo)':
        'রঙিন ফুলেল সূচিকর্মের কাপড়ের ফালি (ডেমো ছবি)',
    'Stitched':
        'সেলাই',
    'to your measure':
        'আপনার মাপে',
    'Share your idea':
        'আপনার ভাবনা জানান',
    'Add a piece to your cart and ask for a quote with your measurements and reference photos.':
        'কার্টে পোশাক যোগ করে আপনার মাপ ও রেফারেন্স ছবিসহ কোটেশন চান।',
    'Agree the details':
        'খুঁটিনাটি ঠিক করুন',
    'Ferry confirms fabric, fit, lead time and the final price in a quote before anything starts.':
        'কাজ শুরুর আগে ফেরি কোটেশনে কাপড়, ফিট, সময় ও চূড়ান্ত দাম নিশ্চিত করে।',
    'Handmade and delivered':
        'হাতে তৈরি, তারপর ডেলিভারি',
    'Your piece is made once the advance is checked, then delivered anywhere in Bangladesh.':
        'অগ্রিম যাচাই হলে পোশাক তৈরি হয়, তারপর বাংলাদেশের যেকোনো জায়গায় পৌঁছে যায়।',
    'See custom pieces':
        'কাস্টম পোশাক দেখুন',
    'Photos':
        'ছবি',
    'Previous photo':
        'আগের ছবি',
    'Next photo':
        'পরের ছবি',
    'You may':
        'আপনার হয়তো',
    'also like':
        'এগুলোও ভালো লাগবে',
    'Bridal artistry · Mymensingh':
        'ব্রাইডাল শিল্প · ময়মনসিংহ',
    "Let's make your day look like you.":
        'চলুন আপনার দিনটিকে আপনার মতো করে সাজাই।',
    'About Mimy':
        'মিমির কথা',
    'Mymensingh':
        'ময়মনসিংহ',
    'Ferry policies':
        'ফেরির নীতিমালা',
    'Bridal artistry':
        'ব্রাইডাল শিল্প',
    'boutique':
        'বুটিক',
    'Kind':
        'ভালোবাসার',
    'words':
        'কথা',
    'Previous review':
        'আগের রিভিউ',
    'Next review':
        'পরের রিভিউ',
    'No two brides':
        'কোনো দুই কনে',
    'look alike':
        'একরকম দেখায় না',
    'Every look is planned around the bride: her skin, her outfit and the light of her day.':
        'প্রতিটি লুক কনেকে ঘিরে পরিকল্পনা করা: তাঁর ত্বক, তাঁর পোশাক আর তাঁর দিনের আলো।',
    'Featured pieces':
        'বাছাই করা পোশাক',
    'Next':
        'পরেরটি',
    'Next piece':
        'পরের পোশাক',
    'Previous piece':
        'আগের পোশাক',
    'Why brides book Mimy':
        'কনেরা কেন মিমিকে বুক করেন',
    'Confirmed by Mimy herself':
        'মিমি নিজে নিশ্চিত করেন',
    'Every quote and date is checked personally.':
        'প্রতিটি কোটেশন ও তারিখ তিনি নিজে দেখে নেন।',
    'No deposit needed':
        'কোনো অগ্রিম লাগে না',
    'Accept your quote and Mimy confirms the booking.':
        'কোটেশন গ্রহণ করুন, মিমি বুকিং নিশ্চিত করবেন।',
    'Quick links':
        'দ্রুত লিংক',
    'Dates':
        'তারিখ',
    'Book':
        'বুক করুন',
    'Every look for your wedding week':
        'আপনার বিয়ের প্রতিটি দিনের লুক',
    "From the holud to the bou-bhat, Mimy plans each day's makeup with you, in her Mymensingh studio or at your venue.":
        'হলুদ থেকে বৌভাত, প্রতিটি দিনের মেকআপ মিমি আপনার সাথে মিলে পরিকল্পনা করেন, ময়মনসিংহের স্টুডিওতে বা আপনার ভেন্যুতে।',
    'Check your date':
        'আপনার তারিখ দেখুন',
    'See prices':
        'দাম দেখুন',
    'Your wedding week':
        'আপনার বিয়ের দিনগুলো',
    'Day %(n)s':
        'দিন %(n)s',
    "Handcrafted women's wear from Ferry":
        'ফেরির হাতে তৈরি নারীদের পোশাক',
    'Bridal makeup in Mymensingh':
        'ময়মনসিংহে ব্রাইডাল মেকআপ',
    'Enquire':
        'জানতে চান',
    'Gaye holud':
        'গায়ে হলুদ',
    'Biye':
        'বিয়ে',
    'Bou-bhat':
        'বৌভাত',
    'Fresh, glowing skin and a look bright enough for marigolds.':
        'সতেজ, উজ্জ্বল ত্বক আর গাঁদা ফুলের মতো ঝলমলে লুক।',
    'Bridal henna on both hands, the night before.':
        'আগের রাতে দুই হাতে ব্রাইডাল মেহেদি।',
    'The wedding look: long-wearing, made for daylight and flash.':
        'বিয়ের লুক: দীর্ঘস্থায়ী, দিনের আলো আর ফ্ল্যাশের জন্য তৈরি।',
    'An evening look for the reception.':
        'রিসেপশনের জন্য সন্ধ্যার লুক।',
    "We couldn't reach the website. Check your internet connection and try again.":
        'ওয়েবসাইটে পৌঁছানো যায়নি। আপনার ইন্টারনেট সংযোগ দেখে আবার চেষ্টা করুন।',
    "That didn't work. Please try again.":
        'কাজটি হয়নি। অনুগ্রহ করে আবার চেষ্টা করুন।',
    'Try again':
        'আবার চেষ্টা করুন',
    'Dismiss':
        'বন্ধ করুন',
    "To send it you'll need a free account, so your quote and chat stay private. Fill this in first; we'll keep everything while you sign in or sign up.":
        'পাঠাতে একটি ফ্রি অ্যাকাউন্ট লাগবে, যাতে আপনার কোটেশন ও চ্যাট গোপন থাকে। আগে এটি পূরণ করুন; সাইন ইন বা সাইন আপ করার সময় আমরা সব রেখে দেব।',
    'View cart':
        'কার্ট দেখুন',
    "Back to Mimy's Touchup":
        "মিমি'স টাচআপে ফিরে যান",
    'Sending…':
        'পাঠানো হচ্ছে…',
    'Please tick this box to continue.':
        'এগোতে এই বক্সে টিক দিন।',
    'Please choose one.':
        'একটি বেছে নিন।',
    'Please pick a date.':
        'একটি তারিখ বেছে নিন।',
    'Please pick a time.':
        'একটি সময় বেছে নিন।',
    'Please add a file.':
        'একটি ফাইল যোগ করুন।',
    'Please fill this in.':
        'এটি পূরণ করুন।',
    'Before and after':
        'আগে ও পরে',
    'Drag the line, or use the arrow keys, to compare.':
        'তুলনা করতে লাইনটি টানুন, অথবা তীর-চিহ্নের কী ব্যবহার করুন।',
    'Before':
        'আগে',
    'After':
        'পরে',
    'Compare before and after: %(look)s':
        'আগে ও পরে তুলনা করুন: %(look)s',
    'In the details':
        'খুঁটিনাটিতে',
    'Eyes that hold the photo':
        'ছবিতে নজর কাড়া চোখ',
    'Soft shimmer on the lid, a lifted liner and lashes that read in every picture, from the nikah to the stage.':
        'চোখের পাতায় কোমল ঝিলিক, উঁচু করে টানা লাইনার আর এমন পাপড়ি যা প্রতিটি ছবিতে ফুটে ওঠে, নিকাহ থেকে মঞ্চ পর্যন্ত।',
    'Lips that last the day':
        'সারাদিন টেকে এমন ঠোঁট',
    'A layered, long-wear colour matched to the outfit, so it survives the food, the photos and the goodbyes.':
        'পোশাকের সাথে মিলিয়ে স্তরে স্তরে দেওয়া দীর্ঘস্থায়ী রং, যা খাওয়া-দাওয়া, ছবি আর বিদায় পর্যন্ত টিকে থাকে।',
    'Skin first, always':
        'সবসময় আগে ত্বক',
    'Prep and a base that still looks like skin in daylight and under flash.':
        'এমন প্রস্তুতি ও বেস যা দিনের আলো আর ফ্ল্যাশেও ত্বকের মতোই দেখায়।',
    'Zoom':
        'বড় করে দেখুন',
    'photo %(n)s':
        'ছবি %(n)s',
    'Staff dashboard':
        'স্টাফ ড্যাশবোর্ড',
    'Staff sign-in':
        'স্টাফ সাইন ইন',
    'A makeup brush scattering powder on a dark background (demo photo)':
        'গাঢ় পটভূমিতে পাউডার ছড়াচ্ছে একটি মেকআপ ব্রাশ (ডেমো ছবি)',
}


def lookup(msgid):
    if msgid in T:
        return T[msgid]
    if isinstance(msgid, str):
        for key, value in T.items():
            if isinstance(key, str) and key.endswith("…") and msgid.startswith(key[:-1]):
                return value
    return None


def main():
    with PO.open("rb") as fh:
        catalog = read_po(fh, locale="bn")
    catalog.plural_forms  # noqa: B018 (bn: nplurals=2; plural=(n != 1))
    filled = 0
    for message in catalog:
        if not message.id:
            continue
        current = message.string
        empty = not current or (isinstance(current, tuple) and not all(current))
        if empty or message.fuzzy:
            value = T.get((message.context, message.id)) if message.context else lookup(message.id)
            if value is not None:
                message.string = value
                message.flags.discard("fuzzy")
                filled += 1
    with PO.open("wb") as fh:
        write_po(fh, catalog, width=100, ignore_obsolete=True, include_previous=False)
    print(f"Filled {filled} translations")


if __name__ == "__main__":
    main()
