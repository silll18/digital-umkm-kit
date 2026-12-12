from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("transaksi/", views.transactions, name="transactions"),
    path("transaksi/tambah/", views.transaction_add, name="transaction_add"),
    path("transaksi/<int:pk>/", views.transaction_detail, name="transaction_detail"),
    path("produk/", views.products, name="products"),
    path("produk/tambah/", views.product_add, name="product_add"),
    path("produk/<int:pk>/edit/", views.product_edit, name="product_edit"),
    path("produk/<int:pk>/hapus/", views.product_delete, name="product_delete"),
    path("stok/", views.stock, name="stock"),
    path("keuangan/", views.finance, name="finance"),
    path("keuangan/pengeluaran/tambah/", views.expense_add, name="expense_add"),
    path("pelanggan/", views.customers, name="customers"),
    path("pelanggan/tambah/", views.customer_add, name="customer_add"),
    path("marketing/", views.marketing, name="marketing"),
    path("pengaturan/", views.settings_page, name="settings"),
    path("katalog/<slug:slug>/", views.public_catalog, name="public_catalog"),
]
