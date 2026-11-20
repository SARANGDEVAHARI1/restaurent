"""
URL configuration for restaurent project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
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
from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static


from home.views import *

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', loginfn),
    path('login/', loginfn),
    path('logout/', logoutfn),
    path('register/', registerfn),
    path('admindash/', adminfn),
    path('bill/<int:id>/', billfn),
    path('crudfood/', crudfoodfn),
    path('editfood/<int:id>/', editfoodfn),
    path('deletefood/<int:id>/', deletefoodfn),
    path('crudtable/', crudtablefn),
    path('toggletable/<int:id>/', toggletablefn),
    path('deletetable/<int:id>/', deletetablefn),
    path('menu/', menufn),
    path('chat/', chatfn),
    path('addtocart/<int:id>/', addtocartfn),
    path('cart/', cartfn),
    path('cartpage/', cartfn),
    path('updatecart/<int:id>/', updatecartfn),
    path('placeorder/', placeorderfn),
    path('kitchendash/', kitchenfn),
    path('updateorderstatus/<int:id>/', updateorderstatusfn),
    

]+static(settings.MEDIA_URL,document_root=settings.MEDIA_ROOT)
