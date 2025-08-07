from django.shortcuts import render
from django.contrib.auth.decorators import login_required
# @login_required
def streamlit_app(request):


    streamlit_url = f"https://streamlit/streamlit/"


    return render(request, 'streamlit/competition_analysis.html', {'streamlit_url': streamlit_url})

