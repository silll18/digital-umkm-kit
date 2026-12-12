from django.contrib import admin
from .models import BusinessProfile, Product, Customer, Transaction, TransactionItem, Expense, StockMovement
admin.site.register([BusinessProfile,Product,Customer,Transaction,TransactionItem,Expense,StockMovement])
