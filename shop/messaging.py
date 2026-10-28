import requests
from django.conf import settings

def configured():
    if settings.SMS_PROVIDER=='africastalking':return bool(settings.AT_USERNAME and settings.AT_API_KEY)
    return bool(settings.SMS_WEBHOOK_URL.startswith('https://') and settings.SMS_WEBHOOK_TOKEN)

def send(notification):
    if settings.SMS_PROVIDER=='africastalking':
        host='https://api.sandbox.africastalking.com' if settings.AT_USERNAME=='sandbox' else 'https://api.africastalking.com'
        payload={'username':settings.AT_USERNAME,'to':'+'+notification.phone,'message':notification.message}
        if settings.AT_SENDER_ID:payload['from']=settings.AT_SENDER_ID
        response=requests.post(host+'/version1/messaging',data=payload,headers={'apiKey':settings.AT_API_KEY,'Accept':'application/json'},timeout=15)
        response.raise_for_status()
        recipients=response.json().get('SMSMessageData',{}).get('Recipients',[])
        if not recipients or any(str(r.get('statusCode'))!='101' for r in recipients):raise requests.RequestException('Provider did not accept the message')
    else:
        response=requests.post(settings.SMS_WEBHOOK_URL,json={'to':notification.phone,'message':notification.message,'idempotency_key':f'sfl-{notification.pk}'},headers={'Authorization':'Bearer '+settings.SMS_WEBHOOK_TOKEN},timeout=15)
        response.raise_for_status()
