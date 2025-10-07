from django.urls import path

from apps.billing.views import invoice

urlpatterns = [
    path('invoice/', invoice.InvoiceView.as_view(), name='InvoiceView'),
    path('invoiceforecast/', invoice.InvoiceForecastView.as_view(), name='InvoiceForecastView'),
    path('userpropertyinvoice/', invoice.UserPropertyInvoiceView.as_view(), name='UserPropertyInvoiceView'),
    path('expensecategorydata/', invoice.ExpenseCategoryDataView.as_view(), name='ExpenseCategoryDataView'),
    path('countrypropertyunit/', invoice.CountryPropertyUnitView.as_view(), name='CountryPropertyUnitView'),
    path('propertyexpense/', invoice.PropertyExpenseView.as_view(), name='propertyexpense'),
    path('income/', invoice.IncomeView.as_view(), name='income'),
    path('getincome/', invoice.GetIncome.as_view(), name='getincome'),
    path('propertyuserincome/', invoice.PropertyUserIncomeView.as_view(), name='propertyuser'),
    path('incomeforecast/', invoice.IncomeForecastView.as_view(), name='incomeforecast'),
    path('propertyincome/', invoice.PropertyIncomeView.as_view(), name='propertyincome'),

    path('userreconciliationgraphview/', invoice.UserReconciliationGraphView.as_view(), name='userreconciliationgraphview'),
    path('userreconciliationview/', invoice.UserReconciliationView.as_view(), name='userreconciliationview'),
    path('reconciliationpropertyamountstatus/', invoice.ReconciliationPropertyAmountStatusView.as_view(), name='reconciliationpropertyamountstatus'),
    path('reconciliation/', invoice.ReConciliationView.as_view()),
    path('invoicepdf/', invoice.InvoicePDFView.as_view()),
    path('getallinvoice/', invoice.GetAllInvoiceView.as_view()),


]

