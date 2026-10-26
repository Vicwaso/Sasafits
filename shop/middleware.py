from django.conf import settings
from django.http import HttpResponse
class ControlRoomSecurity:
    def __init__(self,get_response):self.get_response=get_response
    def __call__(self,request):
        if request.path.startswith('/'+settings.ADMIN_PATH+'/'):
            if not settings.DEBUG and not (request.user.is_authenticated and request.user.is_superuser and request.session.get('staff_mfa')):
                return HttpResponse('Sign in through the staff app with your authenticator first.',status=403)
            response=self.get_response(request);response['X-Robots-Tag']='noindex, nofollow';return response
        response=self.get_response(request)
        if request.path.startswith('/api/staff/'):response['X-Robots-Tag']='noindex, nofollow';response['Cache-Control']='no-store'
        if request.path.startswith('/api/orders/'):response['Cache-Control']='no-store'
        return response
