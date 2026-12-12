from django import forms
from .models import Product, Expense, Customer, BusinessProfile

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ["name", "category", "description", "price", "stock", "min_stock"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}

class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ["date", "category", "description", "amount"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}

class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ["name", "phone", "email"]

class BusinessForm(forms.ModelForm):
    class Meta:
        model = BusinessProfile
        fields = ["business_name", "tagline", "phone", "address"]

class TransactionForm(forms.Form):
    customer = forms.ModelChoiceField(queryset=Customer.objects.none(), required=False, label="Pelanggan", empty_label="Pelanggan umum")
    payment_method = forms.ChoiceField(choices=[("cash", "Tunai"), ("transfer", "Transfer"), ("qris", "QRIS")], label="Metode pembayaran")
    note = forms.CharField(required=False, max_length=200, label="Catatan", widget=forms.TextInput(attrs={"placeholder": "Opsional"}))

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields["customer"].queryset = Customer.objects.filter(owner=user).order_by("name")
