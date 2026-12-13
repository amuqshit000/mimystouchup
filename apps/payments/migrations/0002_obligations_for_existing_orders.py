"""Orders placed before payments existed get what they owe (nothing has been paid on them)."""

from django.db import migrations


def forwards(apps, schema_editor):
    FerryOrder = apps.get_model("ferry", "FerryOrder")
    Obligation = apps.get_model("payments", "Obligation")
    for order in FerryOrder.objects.filter(status="placed", obligations__isnull=True):
        if order.upfront_paisa:
            Obligation.objects.create(order=order, kind="upfront", method="bkash",
                                      amount_paisa=order.upfront_paisa)
        if order.balance_paisa:
            cod = order.payment_method == "cod"
            Obligation.objects.create(order=order, kind="cod" if cod else "balance",
                                      method="cash" if cod else "bkash",
                                      amount_paisa=order.balance_paisa)


class Migration(migrations.Migration):
    dependencies = [("payments", "0001_initial"), ("ferry", "0004_ferryorder_carrier_ferryorder_delivered_at_and_more")]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
