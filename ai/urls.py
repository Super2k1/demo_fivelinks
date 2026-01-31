from django.urls import path
from . import views

urlpatterns = [
    # Workflow endpoints
    path('workflow/initiate/', views.WorkflowInitiationView.as_view(), name='workflow-initiate'),
    path('workflow/status/<int:document_id>/', views.WorkflowStatusView.as_view(), name='workflow-status'),
    
    # OCR endpoints
    path('ocr/<int:document_id>/', views.OCRDataView.as_view(), name='ocr-data'),
    
    # Testing endpoints
    path('test-workflow/', views.TestWorkflowView.as_view(), name='test-workflow'),
    path('test-data/', views.TestDataListView.as_view(), name='test-data-list'),
    path('available-tests/', views.AvailableTestsView.as_view(), name='available-tests'),
    
    # Configuration endpoints
    path('agent-prompts/', views.AgentPromptView.as_view(), name='agent-prompts'),
]
