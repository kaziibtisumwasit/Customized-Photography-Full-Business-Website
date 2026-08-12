from apps.core.models import SitePage
from django.shortcuts import get_object_or_404, render
from .models import PortfolioItem, Story
def portfolio_list(request): return render(request,'portfolio/list.html',{'items':PortfolioItem.objects.filter(active=True),'page_content':SitePage.objects.filter(page_key='PORTFOLIO',active=True).first()})
def portfolio_detail(request,slug): return render(request,'portfolio/detail.html',{'item':get_object_or_404(PortfolioItem.objects.prefetch_related('images'),slug=slug,active=True)})
def film_list(request): return render(request,'portfolio/films.html',{'items':PortfolioItem.objects.filter(active=True).exclude(video_url=''),'page_content':SitePage.objects.filter(page_key='FILMS',active=True).first()})
def story_list(request): return render(request,'portfolio/stories.html',{'stories':Story.objects.filter(active=True)})
def story_detail(request,slug): return render(request,'portfolio/story_detail.html',{'story':get_object_or_404(Story,slug=slug,active=True)})
