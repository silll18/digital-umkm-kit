from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction as db_transaction
from django.db.models import Sum, Count, F
from django.db.models.functions import TruncDate
from django.http import HttpResponseBadRequest
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from .models import Product, Transaction, TransactionItem, Expense, Customer, StockMovement, BusinessProfile, FinanceOpeningBalance
from .forms import ProductForm, ExpenseForm, CustomerForm, BusinessForm, TransactionForm


def money(value):
    return f"Rp {value:,.0f}".replace(",", ".")


@login_required
def dashboard(request):
    user = request.user
    today = timezone.localdate()
    current_start = today - timedelta(days=6)
    previous_start = today - timedelta(days=13)
    previous_end = today - timedelta(days=7)
    user_transactions = Transaction.objects.filter(owner=user)
    user_expenses = Expense.objects.filter(owner=user)
    products_qs = Product.objects.filter(owner=user)
    total_sales = user_transactions.aggregate(value=Sum("total"))["value"] or Decimal("0")
    total_expenses = user_expenses.aggregate(value=Sum("amount"))["value"] or Decimal("0")
    current_transactions = user_transactions.filter(date__date__range=(current_start, today))
    previous_transactions = user_transactions.filter(date__date__range=(previous_start, previous_end))
    period_sales = current_transactions.aggregate(value=Sum("total"))["value"] or Decimal("0")
    previous_sales = previous_transactions.aggregate(value=Sum("total"))["value"] or Decimal("0")
    if previous_sales > 0:
        growth_percent = (period_sales - previous_sales) / previous_sales * Decimal("100")
        growth_label, growth_direction = f"{growth_percent:+.1f}%", ("up" if growth_percent >= 0 else "down")
        growth_note = "dibanding 7 hari sebelumnya"
    elif period_sales > 0:
        growth_label, growth_direction, growth_note = "Baru", "up", "belum ada periode pembanding"
    else:
        growth_label, growth_direction, growth_note = "0%", "neutral", "belum ada penjualan"
    daily_rows = current_transactions.annotate(day=TruncDate("date")).values("day").annotate(total=Sum("total")).order_by("day")
    daily_sales = {row["day"]: float(row["total"] or 0) for row in daily_rows}
    day_names = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
    chart_labels, chart_values = [], []
    for offset in range(7):
        day = current_start + timedelta(days=offset)
        chart_labels.append(f"{day_names[day.weekday()]} {day.day}")
        chart_values.append(daily_sales.get(day, 0))
    low_products = products_qs.filter(stock__lte=F("min_stock")).order_by("stock", "name")
    recent_rows = [{"id": t.pk, "date": timezone.localtime(t.date).strftime("%d/%m/%Y %H:%M"),
                    "customer": t.customer.name if t.customer else "Pelanggan umum",
                    "payment": t.get_payment_method_display(), "total": money(t.total)}
                   for t in user_transactions.select_related("customer").order_by("-date")[:6]]
    context = {"sales": money(total_sales), "expenses": money(total_expenses), "profit": money(total_sales-total_expenses),
               "period_sales": money(period_sales), "period_transaction_count": current_transactions.count(),
               "transaction_count": user_transactions.count(), "product_count": products_qs.count(),
               "low_count": low_products.count(), "customer_count": Customer.objects.filter(owner=user).count(),
               "low_products": low_products[:5], "recent_rows": recent_rows, "growth_label": growth_label,
               "growth_direction": growth_direction, "growth_note": growth_note,
               "period_label": f"{current_start.strftime('%d/%m')} – {today.strftime('%d/%m/%Y')}",
               "chart_labels": chart_labels, "chart_values": chart_values}
    return render(request, "core/dashboard.html", context)


@login_required
def transactions(request):
    rows = Transaction.objects.filter(owner=request.user).select_related("customer").prefetch_related("items__product").order_by("-date")
    return render(request, "core/transactions.html", {"transactions": rows})


@login_required
def transaction_add(request):
    form = TransactionForm(request.POST or None, user=request.user)
    products = Product.objects.filter(owner=request.user).order_by("name")
    item_errors = []
    if request.method == "POST" and form.is_valid():
        item_count = min(int(request.POST.get("item_count", "0") or 0), 50)
        requested = []
        for index in range(item_count):
            product_id = request.POST.get(f"product_{index}")
            raw_qty = request.POST.get(f"quantity_{index}", "")
            try:
                quantity = int(raw_qty)
                product = products.get(pk=product_id)
                if quantity < 1:
                    raise ValueError
                requested.append((product, quantity))
            except (Product.DoesNotExist, ValueError, TypeError):
                item_errors.append(f"Baris {index + 1}: pilih produk dan jumlah minimal 1.")
        if not requested:
            item_errors.append("Tambahkan minimal satu produk ke transaksi.")
        # Gabungkan baris produk yang sama agar stok dan struk tetap akurat.
        combined = {}
        for product, quantity in requested:
            combined[product.pk] = (product, combined.get(product.pk, (product, 0))[1] + quantity)
        try:
            if not item_errors:
                with db_transaction.atomic():
                    locked_items = []
                    total = Decimal("0")
                    for product, quantity in combined.values():
                        locked = Product.objects.select_for_update().get(pk=product.pk, owner=request.user)
                        if locked.stock < quantity:
                            item_errors.append(f"Stok {locked.name} tidak cukup. Tersedia {locked.stock}, diminta {quantity}.")
                        locked_items.append((locked, quantity, locked.price))
                        total += locked.price * quantity
                    if item_errors:
                        raise ValueError("stock")
                    sale = Transaction.objects.create(owner=request.user, customer=form.cleaned_data["customer"],
                        payment_method=form.cleaned_data["payment_method"], total=total, note=form.cleaned_data["note"])
                    for product, quantity, unit_price in locked_items:
                        TransactionItem.objects.create(transaction=sale, product=product, quantity=quantity, price=unit_price)
                        product.stock -= quantity
                        product.save(update_fields=["stock"])
                        StockMovement.objects.create(owner=request.user, product=product, movement_type="out",
                            quantity=quantity, note=f"Penjualan #{sale.pk}")
        except ValueError as exc:
            if str(exc) != "stock":
                raise
        else:
            messages.success(request, f"Transaksi #{sale.pk} berhasil disimpan. Total {money(total)}.")
            return redirect("transaction_detail", pk=sale.pk)
    return render(request, "core/transaction_form.html", {"form": form, "products": products,
        "item_errors": item_errors, "heading": "Tambah Transaksi Penjualan"})


@login_required
def transaction_detail(request, pk):
    sale = get_object_or_404(Transaction.objects.select_related("customer").prefetch_related("items__product"), pk=pk, owner=request.user)
    profile = BusinessProfile.objects.filter(owner=request.user).first()
    return render(request, "core/transaction_detail.html", {"sale": sale, "total_label": money(sale.total), "profile": profile})


@login_required
def products(request):
    return render(request, "core/products.html", {"products": Product.objects.filter(owner=request.user).order_by("-created_at")})

@login_required
def product_add(request):
    form = ProductForm(request.POST or None)
    if form.is_valid():
        obj = form.save(commit=False); obj.owner = request.user; obj.save()
        messages.success(request, "Produk berhasil ditambahkan."); return redirect("products")
    return render(request, "core/form.html", {"form": form, "heading": "Tambah Produk"})

@login_required
def product_edit(request, pk):
    obj = get_object_or_404(Product, pk=pk, owner=request.user)
    form = ProductForm(request.POST or None, instance=obj)
    if form.is_valid():
        form.save(); messages.success(request, "Produk diperbarui."); return redirect("products")
    return render(request, "core/form.html", {"form": form, "heading": "Edit Produk"})

@login_required
def product_delete(request, pk):
    obj = get_object_or_404(Product, pk=pk, owner=request.user)
    if request.method == "POST": obj.delete(); messages.success(request, "Produk dihapus.")
    return redirect("products")

@login_required
def stock(request):
    return render(request, "core/stock.html", {"products": Product.objects.filter(owner=request.user).order_by("stock")})

@login_required
def finance(request):
    user = request.user
    sales = Transaction.objects.filter(owner=user).aggregate(v=Sum("total"))["v"] or Decimal("0")
    expense = Expense.objects.filter(owner=user).aggregate(v=Sum("amount"))["v"] or Decimal("0")
    assets = Product.objects.filter(owner=user).aggregate(v=Sum(F("stock") * F("price")))["v"] or Decimal("0")
    return render(request, "core/finance.html", {"sales": money(sales), "expense": money(expense), "profit": money(sales-expense),
        "assets": money(assets), "expenses": Expense.objects.filter(owner=user).order_by("-date")[:20]})

@login_required
def expense_add(request):
    form = ExpenseForm(request.POST or None)
    if form.is_valid():
        obj = form.save(commit=False); obj.owner = request.user; obj.save()
        messages.success(request, "Pengeluaran dicatat."); return redirect("finance")
    return render(request, "core/form.html", {"form": form, "heading": "Tambah Pengeluaran"})

@login_required
def customers(request):
    return render(request, "core/customers.html", {"customers": Customer.objects.filter(owner=request.user).order_by("-created_at")})

@login_required
def customer_add(request):
    form = CustomerForm(request.POST or None)
    if form.is_valid():
        obj = form.save(commit=False); obj.owner = request.user; obj.save()
        messages.success(request, "Pelanggan ditambahkan."); return redirect("customers")
    return render(request, "core/form.html", {"form": form, "heading": "Tambah Pelanggan"})

@login_required
def marketing(request):
    caption = ""
    if request.method == "POST":
        product = request.POST.get("product", "Produk UMKM").strip()
        caption = f"Lagi cari {product}? Yuk, cobain produk pilihan dari usaha kami! Dibuat dengan sepenuh hati dan siap menemani harimu. Pesan sekarang dan jangan sampai kehabisan! #UMKMLokal #BanggaProdukLokal"
    return render(request, "core/marketing.html", {"caption": caption, "products": Product.objects.filter(owner=request.user)})

@login_required
def settings_page(request):
    profile, created = BusinessProfile.objects.get_or_create(owner=request.user)
    form = BusinessForm(request.POST or None, instance=profile)
    if form.is_valid():
        form.save(); messages.success(request, "Profil bisnis disimpan."); return redirect("settings")
    return render(request, "core/settings.html", {"form": form, "profile": profile})

def public_catalog(request, slug):
    profile = get_object_or_404(BusinessProfile, slug=slug)
    return render(request, "core/public_catalog.html", {"profile": profile, "products": Product.objects.filter(owner=profile.owner)})


# ===== SMART FINANCE: laporan lanjutan =====
from django.utils.dateparse import parse_date
from django import forms

class OpeningBalanceForm(forms.ModelForm):
    class Meta:
        model = FinanceOpeningBalance
        exclude = ["owner"]
        widgets = {"as_of_date": forms.DateInput(attrs={"type": "date"}), "notes": forms.Textarea(attrs={"rows": 3})}

@login_required
def opening_balance(request):
    instance, _ = FinanceOpeningBalance.objects.get_or_create(owner=request.user, defaults={"as_of_date": timezone.localdate()})
    form = OpeningBalanceForm(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False); obj.owner = request.user; obj.save()
        messages.success(request, "Saldo awal berhasil disimpan.")
        return redirect("finance")
    return render(request, "core/opening_balance.html", {"form": form, "heading": "Pengaturan Saldo Awal"})

def _report_period(request):
    today = timezone.localdate()
    start = parse_date(request.GET.get("start", "")) or today.replace(day=1)
    end = parse_date(request.GET.get("end", "")) or today
    if start > end: start, end = end, start
    return start, end

def _opening(user):
    return FinanceOpeningBalance.objects.filter(owner=user).first()

@login_required
def balance_sheet_report(request):
    end = parse_date(request.GET.get("end", "")) or timezone.localdate()
    opening = _opening(request.user)
    opening_date = opening.as_of_date if opening else end
    base = opening or FinanceOpeningBalance(owner=request.user, as_of_date=end)
    sales = Transaction.objects.filter(owner=request.user, date__date__gt=opening_date, date__date__lte=end).aggregate(v=Sum("total"))["v"] or Decimal("0")
    expenses = Expense.objects.filter(owner=request.user, date__gt=opening_date, date__lte=end).aggregate(v=Sum("amount"))["v"] or Decimal("0")
    cash_sales = Transaction.objects.filter(owner=request.user, date__date__gt=opening_date, date__date__lte=end, payment_method__in=["cash", "transfer", "qris"]).aggregate(v=Sum("total"))["v"] or Decimal("0")
    cash = base.cash + cash_sales - expenses
    current_result = sales - expenses
    assets = [("Kas dan bank", cash), ("Piutang usaha", base.receivables), ("Persediaan (saldo awal manual)", base.inventory), ("Aset tetap", base.fixed_assets), ("Aset lainnya", base.other_assets)]
    liabilities = [("Utang usaha", base.payables), ("Pinjaman", base.loans)]
    total_assets = sum((v for _,v in assets), Decimal("0")); total_liabilities = sum((v for _,v in liabilities), Decimal("0"))
    equity_rows = [("Modal pemilik", base.owner_capital), ("Saldo laba awal", base.retained_earnings), ("Surplus/defisit sejak saldo awal", current_result), ("Prive/penarikan pemilik", -base.drawings)]
    total_equity = sum((v for _,v in equity_rows), Decimal("0"))
    context = {"end":end.isoformat(),"assets":[(n,money(v)) for n,v in assets],"liabilities":[(n,money(v)) for n,v in liabilities],"equity_rows":[(n,money(v)) for n,v in equity_rows],"total_assets":money(total_assets),"total_liabilities":money(total_liabilities),"total_equity":money(total_equity),"difference":money(total_assets-total_liabilities-total_equity),"has_opening":bool(opening),"opening_date":opening_date}
    return render(request,"core/balance_sheet.html",context)

@login_required
def cash_flow_report(request):
    start,end=_report_period(request); user=request.user
    sales_qs=Transaction.objects.filter(owner=user,date__date__range=(start,end))
    cash_in=sales_qs.aggregate(v=Sum("total"))["v"] or Decimal("0")
    expense_qs=Expense.objects.filter(owner=user,date__range=(start,end))
    cash_out=expense_qs.aggregate(v=Sum("amount"))["v"] or Decimal("0")
    by_method=[(label, sales_qs.filter(payment_method=key).aggregate(v=Sum("total"))["v"] or Decimal("0")) for key,label in Transaction.PAYMENT_CHOICES]
    by_category=expense_qs.values("category").annotate(total=Sum("amount")).order_by("-total")
    net=cash_in-cash_out
    return render(request,"core/cash_flow.html",{"start":start.isoformat(),"end":end.isoformat(),"cash_in":money(cash_in),"cash_out":money(cash_out),"net":money(net),"by_method":[(n,money(v)) for n,v in by_method],"by_category":[(r["category"],money(r["total"])) for r in by_category],"transaction_count":sales_qs.count()})

@login_required
def equity_report(request):
    start,end=_report_period(request); user=request.user; opening=_opening(user)
    base=opening or FinanceOpeningBalance(owner=user,as_of_date=start)
    sales=Transaction.objects.filter(owner=user,date__date__range=(start,end)).aggregate(v=Sum("total"))["v"] or Decimal("0")
    expenses=Expense.objects.filter(owner=user,date__range=(start,end)).aggregate(v=Sum("amount"))["v"] or Decimal("0")
    result=sales-expenses
    capital=base.owner_capital; retained=base.retained_earnings; drawings=base.drawings
    closing=capital+retained+result-drawings
    return render(request,"core/equity.html",{"start":start.isoformat(),"end":end.isoformat(),"capital":money(capital),"retained":money(retained),"result":money(result),"drawings":money(drawings),"closing":money(closing),"has_opening":bool(opening)})

@login_required
def notes_report(request):
    opening=_opening(request.user)
    return render(request,"core/notes.html",{"opening":opening,"has_opening":bool(opening),"business":BusinessProfile.objects.filter(owner=request.user).first()})


@login_required
def profit_loss_report(request):
    today = timezone.localdate()
    start = parse_date(request.GET.get("start", "")) or today.replace(day=1)
    end = parse_date(request.GET.get("end", "")) or today
    if start > end: start, end = end, start
    user = request.user
    sales_qs = Transaction.objects.filter(owner=user, date__date__range=(start, end))
    expenses_qs = Expense.objects.filter(owner=user, date__range=(start, end))
    revenue = sales_qs.aggregate(v=Sum("total"))["v"] or Decimal("0")
    expenses_total = expenses_qs.aggregate(v=Sum("amount"))["v"] or Decimal("0")
    net_result = revenue - expenses_total
    expense_rows = expenses_qs.values("category").annotate(total=Sum("amount")).order_by("-total")
    context = {"start": start.isoformat(), "end": end.isoformat(), "revenue": money(revenue),
        "expenses_total": money(expenses_total), "net_result": money(net_result), "is_profit": net_result >= 0,
        "transaction_count": sales_qs.count(),
        "expense_rows": [{"category": row["category"], "total": money(row["total"])} for row in expense_rows],
        "report_note": "Perhitungan sementara: pendapatan penjualan dikurangi pengeluaran yang dicatat. HPP, penyusutan, pajak, dan penyesuaian akuntansi belum dihitung."}
    return render(request, "core/profit_loss.html", context)
