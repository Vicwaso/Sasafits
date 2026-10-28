"""Create a private production .env on the destination server. Never overwrites one."""
import argparse,re,secrets
from pathlib import Path

def initialize(domain,directory):
    domain=domain.lower().strip().rstrip('.')
    if len(domain)>253 or not re.fullmatch(r'(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}',domain):
        raise ValueError('Use a bare domain such as shop.yourdomain.co.ke, without https or a path.')
    if domain.endswith(('example.com','example.org','example.net')):
        raise ValueError('Replace the example domain with the domain you own.')
    content=(directory/'.env.production.example').read_text(encoding='utf-8')
    values={'DOMAIN':domain,'SITE_URL':'https://'+domain,'DJANGO_SECRET_KEY':secrets.token_hex(48),'POSTGRES_PASSWORD':secrets.token_hex(32),'ADMIN_PATH':'control-'+secrets.token_hex(12),'ALLOWED_HOSTS':domain+',localhost','CORS_ALLOWED_ORIGINS':'https://'+domain,'MPESA_CALLBACK_BASE':'https://'+domain}
    lines=[]
    for line in content.splitlines():
        key=line.split('=',1)[0]
        lines.append(key+'='+values[key] if key in values else line)
    with (directory/'.env').open('x',encoding='utf-8',newline='\n') as output:output.write('\n'.join(lines)+'\n')
    (directory/'.env').chmod(0o600)
    (directory/'backups').mkdir(mode=0o700,exist_ok=True)
    return domain

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--domain',required=True)
    args=p.parse_args()
    try:initialize(args.domain,Path(__file__).resolve().parent.parent)
    except (ValueError,FileExistsError) as error:p.exit(1,str(error)+'\n')
    print('Production .env created with random secrets. Checkout stays OFF. No secrets printed.')
    print('Run: docker compose up -d --build')
