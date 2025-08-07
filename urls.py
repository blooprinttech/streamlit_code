from django.urls import path

from .views import streamlit_app

urlpatterns = [
    path('', streamlit_app, name='streamlit_app'),
]
