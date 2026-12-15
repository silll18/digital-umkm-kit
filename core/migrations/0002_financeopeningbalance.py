from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [("auth", "0012_alter_user_first_name_max_length"), ("core", "0001_initial")]
    operations = [migrations.CreateModel(name="FinanceOpeningBalance", fields=[
        ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
        ("as_of_date", models.DateField()),
        ("cash", models.DecimalField(decimal_places=2, default=0, max_digits=16, verbose_name="Kas dan bank")),
        ("receivables", models.DecimalField(decimal_places=2, default=0, max_digits=16, verbose_name="Piutang usaha")),
        ("inventory", models.DecimalField(decimal_places=2, default=0, max_digits=16, verbose_name="Persediaan (nilai modal/HPP)")),
        ("fixed_assets", models.DecimalField(decimal_places=2, default=0, max_digits=16, verbose_name="Aset tetap bersih")),
        ("other_assets", models.DecimalField(decimal_places=2, default=0, max_digits=16, verbose_name="Aset lainnya")),
        ("payables", models.DecimalField(decimal_places=2, default=0, max_digits=16, verbose_name="Utang usaha")),
        ("loans", models.DecimalField(decimal_places=2, default=0, max_digits=16, verbose_name="Pinjaman")),
        ("owner_capital", models.DecimalField(decimal_places=2, default=0, max_digits=16, verbose_name="Modal pemilik")),
        ("retained_earnings", models.DecimalField(decimal_places=2, default=0, max_digits=16, verbose_name="Saldo laba awal")),
        ("drawings", models.DecimalField(decimal_places=2, default=0, max_digits=16, verbose_name="Prive/penarikan pemilik")),
        ("notes", models.TextField(blank=True, verbose_name="Catatan saldo awal")),
        ("owner", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="finance_opening_balance", to="auth.user")),
    ])]
