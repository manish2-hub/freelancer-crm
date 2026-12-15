from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Sum
from django.core.paginator import Paginator
from .models import Expense
from .forms import ExpenseForm

@login_required
def expense_list(request):
    qs = Expense.objects.all()
    search = request.GET.get('search', '')
    category = request.GET.get('category', '')
    month = request.GET.get('month', '')
    if search:
        qs = qs.filter(Q(title__icontains=search) | Q(vendor__icontains=search))
    if category:
        qs = qs.filter(category=category)
    if month:
        qs = qs.filter(expense_date__month=month)
    total = qs.aggregate(total=Sum('amount'))['total'] or 0
    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'expenses/list.html', {
        'page_title': 'Expenses', 'expenses': page_obj, 'total': total,
        'total_count': qs.count(), 'search': search, 'category': category,
        'category_choices': Expense.CATEGORY_CHOICES,
    })

@login_required
def expense_create(request):
    if request.method == 'POST':
        form = ExpenseForm(request.POST, request.FILES)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.created_by = request.user
            expense.save()
            messages.success(request, f'Expense "{expense.title}" added!')
            return redirect('expenses:list')
    else:
        form = ExpenseForm()
    return render(request, 'expenses/form.html', {'form': form, 'page_title': 'Add Expense'})

@login_required
def expense_edit(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    if request.method == 'POST':
        form = ExpenseForm(request.POST, request.FILES, instance=expense)
        if form.is_valid():
            form.save()
            messages.success(request, 'Expense updated!')
            return redirect('expenses:list')
    else:
        form = ExpenseForm(instance=expense)
    return render(request, 'expenses/form.html', {'form': form, 'expense': expense, 'page_title': 'Edit Expense'})

@login_required
def expense_delete(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    if request.method == 'POST':
        expense.delete()
        messages.success(request, 'Expense deleted!')
        return redirect('expenses:list')
    return render(request, 'expenses/confirm_delete.html', {'expense': expense})
