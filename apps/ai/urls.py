from django.urls import path

from .views import AnswerView, ImproveView

urlpatterns = [
    path("answers/", AnswerView.as_view(), name="ai-answers"),
    path("improve/", ImproveView.as_view(), name="ai-improve"),
]
