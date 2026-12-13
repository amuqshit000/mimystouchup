"""Starting contact details and Ferry policy for a new site, given by the owner (December 2026).

`manage.py setup_site` copies these into fields that are empty or still hold a demo
placeholder. It never overwrites anything Mimy has edited in System admin, so she can change
any of them there later.
"""

PHONE = "+8801972624326"
WHATSAPP = "8801972624326"  # international format without +, as the WhatsApp link needs
EMAIL = "mimystu@gmail.com"

CONTACT = {
    "touchup": {"contact_phone": PHONE, "whatsapp_number": WHATSAPP, "contact_email": EMAIL},
    "ferry": {"contact_phone": PHONE, "whatsapp_number": WHATSAPP, "contact_email": EMAIL},
}

# A simple starting policy. Each blank line starts a new paragraph on the Policies page, which
# already explains bKash and cash-on-delivery payments underneath.
POLICY_EN = """\
Ready-stock items: if something arrives damaged, faulty or not what you ordered, tell us \
within 3 days of delivery and send a photo. We will exchange it or refund you. Please keep \
the item unworn and unwashed, with its tags.

Change of mind: unworn ready-stock items can be exchanged for another size, colour or piece \
within 3 days of delivery. You pay the delivery fee both ways. Blouses stitched to your size \
and items that have been worn or washed can't be exchanged.

Made-to-measure and custom pieces are made just for you, so they can't be returned. If we \
make a mistake against your agreed measurements or design, we will alter or remake it at no \
cost.

Cancellations: you can cancel free of charge before we pack a ready-stock order, or before \
cutting starts on a made-to-measure piece, and we refund any advance in full. After that, the \
advance covers the work already done and is not refunded.

Refunds go back to the bKash number you paid from, within 7 days of us approving them. \
Delivery fees are refunded only when the mistake was ours.

To ask for an exchange, refund or cancellation, message us on WhatsApp, call or email us \
(see the Contact page) with your order number."""

POLICY_BN = """\
রেডি স্টকের পণ্য: পণ্য ক্ষতিগ্রস্ত, ত্রুটিপূর্ণ বা অর্ডারের সাথে না মিললে ডেলিভারির ৩ দিনের \
মধ্যে ছবি সহ আমাদের জানান। আমরা পণ্যটি বদলে দেব বা টাকা ফেরত দেব। পণ্যটি না পরে, না ধুয়ে, \
ট্যাগ সহ রেখে দিন।

মত বদলালে: না পরা রেডি স্টকের পণ্য ডেলিভারির ৩ দিনের মধ্যে অন্য সাইজ, রং বা পণ্যের সাথে \
বদলানো যাবে। দুই দিকের ডেলিভারি চার্জ আপনাকে দিতে হবে। আপনার মাপে সেলাই করা ব্লাউজ এবং \
পরা বা ধোয়া পণ্য বদলানো যাবে না।

মাপ অনুযায়ী ও কাস্টম পোশাক শুধু আপনার জন্য বানানো হয়, তাই ফেরত নেওয়া হয় না। সম্মত মাপ বা \
ডিজাইনে আমাদের ভুল হলে আমরা বিনা খরচে ঠিক করে দেব বা নতুন করে বানিয়ে দেব।

অর্ডার বাতিল: রেডি স্টকের অর্ডার প্যাক করার আগে, আর মাপের পোশাকের কাপড় কাটা শুরুর আগে \
বিনা খরচে বাতিল করা যাবে, এবং অগ্রিমের পুরো টাকা ফেরত দেওয়া হবে। এর পরে বাতিল করলে অগ্রিম \
টাকা হয়ে যাওয়া কাজের খরচ হিসেবে রাখা হবে, ফেরত দেওয়া হবে না।

যে বিকাশ নম্বর থেকে টাকা পাঠিয়েছিলেন, রিফান্ড অনুমোদনের ৭ দিনের মধ্যে সেই নম্বরে টাকা ফেরত \
যাবে। ভুল আমাদের হলেই কেবল ডেলিভারি চার্জ ফেরত দেওয়া হবে।

বদল, রিফান্ড বা বাতিলের জন্য অর্ডার নম্বর সহ হোয়াটসঅ্যাপে মেসেজ দিন, কল করুন বা ইমেইল করুন \
(যোগাযোগ পাতায় দেখুন)।"""

POLICY = {"ferry": {"policies_en": POLICY_EN, "policies_bn": POLICY_BN}}


def is_placeholder(field: str, value: str) -> bool:
    """True when a field is empty or still holds demo text that setup_site may replace."""
    if not value:
        return True
    if field == "contact_email":
        return value.endswith(".test")
    if field.startswith("policies_"):
        return "[demo]" in value or "[ডেমো]" in value
    return False
