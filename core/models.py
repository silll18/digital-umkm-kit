from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify
from decimal import Decimal

class BusinessProfile(models.Model):
    owner = models.OneToOneField(User, on_delete=models.CASCADE)
    business_name = models.CharField(max_length=120, default="UMKM Saya")
    tagline = models.CharField(max_length=180, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    address = models.TextField(blank=True)
    slug = models.SlugField(unique=True, blank=True)
    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.business_name) or "umkm"
            self.slug = f"{base}-{self.owner_id}"
        super().save(*args, **kwargs)
    def __str__(self): return self.business_name

class Product(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=120)
    category = models.CharField(max_length=80, blank=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    stock = models.IntegerField(default=0)
    min_stock = models.IntegerField(default=5)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.name

class Customer(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.name

class Transaction(models.Model):
    PAYMENT_CHOICES = [("cash","Tunai"),("transfer","Transfer"),("qris","QRIS")]
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    customer = models.ForeignKey(Customer, null=True, blank=True, on_delete=models.SET_NULL)
    date = models.DateTimeField(auto_now_add=True)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default="cash")
    total = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    note = models.CharField(max_length=200, blank=True)
    def __str__(self): return f"Transaksi #{self.pk}"

class TransactionItem(models.Model):
    transaction = models.ForeignKey(Transaction, related_name="items", on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=14, decimal_places=2)
    @property
    def subtotal(self): return self.quantity * self.price

class Expense(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    date = models.DateField()
    category = models.CharField(max_length=80, default="Operasional")
    description = models.CharField(max_length=180)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    def __str__(self): return self.description

class StockMovement(models.Model):
    TYPES = [("in","Stok masuk"),("out","Stok keluar"),("adjust","Penyesuaian")]
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    movement_type = models.CharField(max_length=10, choices=TYPES)
    quantity = models.IntegerField()
    note = models.CharField(max_length=180, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class FinanceOpeningBalance(models.Model):
    """Saldo awal manual per pemilik usaha untuk laporan keuangan."""
    owner = models.OneToOneField(User, on_delete=models.CASCADE, related_name="finance_opening_balance")
    as_of_date = models.DateField()
    cash = models.DecimalField(max_digits=16, decimal_places=2, default=0, verbose_name="Kas dan bank")
    receivables = models.DecimalField(max_digits=16, decimal_places=2, default=0, verbose_name="Piutang usaha")
    inventory = models.DecimalField(max_digits=16, decimal_places=2, default=0, verbose_name="Persediaan (nilai modal/HPP)")
    fixed_assets = models.DecimalField(max_digits=16, decimal_places=2, default=0, verbose_name="Aset tetap bersih")
    other_assets = models.DecimalField(max_digits=16, decimal_places=2, default=0, verbose_name="Aset lainnya")
    payables = models.DecimalField(max_digits=16, decimal_places=2, default=0, verbose_name="Utang usaha")
    loans = models.DecimalField(max_digits=16, decimal_places=2, default=0, verbose_name="Pinjaman")
    owner_capital = models.DecimalField(max_digits=16, decimal_places=2, default=0, verbose_name="Modal pemilik")
    retained_earnings = models.DecimalField(max_digits=16, decimal_places=2, default=0, verbose_name="Saldo laba awal")
    drawings = models.DecimalField(max_digits=16, decimal_places=2, default=0, verbose_name="Prive/penarikan pemilik")
    notes = models.TextField(blank=True, verbose_name="Catatan saldo awal")

    def __str__(self):
        return f"Saldo awal {self.owner.username}"
