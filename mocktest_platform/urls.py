"""
URL configuration for mocktest_platform project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from exams.views import upload_questions

urlpatterns = [
    path("admin/upload-questions/", upload_questions, name="upload_questions"),
    path("admin/", admin.site.urls),
    path("accounts/", include("allauth.urls")),
    path("", include("exams.urls")),
    path("quiz/", include("quizzes.urls")),
    path("results/", include("results.urls")),
    path("api/", include("chatbot.urls")),  
    path("typing/", include("typing_app.urls")),
    path("payments/", include("payments.urls")),

]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
