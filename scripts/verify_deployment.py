"""Offline deployment checks; needs PyYAML in the verification environment only."""
import os,subprocess,sys,tempfile,hashlib,json
from pathlib import Path
import yaml
from init_host import initialize

root=Path(__file__).resolve().parent.parent
compose=yaml.safe_load((root/'compose.yaml').read_text())
assert set(compose['services'])=={'web','db','cache','worker','migrate','proxy','backup'}
for name in ['web','worker','migrate']:
    service=compose['services'][name]
    assert service['environment']['DATABASE_URL'].startswith('postgresql://')
    assert service['environment']['REDIS_URL']=='redis://cache:6379/0'
    assert service['environment']['DEBUG']=='0'
assert 'ports' not in compose['services']['db']
assert 'ports' not in compose['services']['cache']
assert compose['services']['web']['depends_on']['migrate']['condition']=='service_completed_successfully'
assert compose['services']['db']['volumes']==['pgdata:/var/lib/postgresql/data']
assert 'pgdata' in compose['volumes']
assert (root/'shop/migrations/0001_initial.py').is_file()
assert (root/'scripts/backup-loop.sh').read_bytes().find(b'\r\n')==-1

temporary=root/'tests-output'
temporary.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir=temporary) as name:
    directory=Path(name).resolve()
    assert directory.parent==temporary.resolve()
    (directory/'.env.production.example').write_bytes((root/'.env.production.example').read_bytes())
    initialize('test-owned-domain.co.ke',directory)
    contents=(directory/'.env').read_text()
    assert 'CHECKOUT_ENABLED=0' in contents
    assert 'test-owned-domain.co.ke' in contents
    assert 'DJANGO_SECRET_KEY=\n' not in contents
    before=hashlib.sha256((directory/'.env').read_bytes()).hexdigest()
    try:initialize('different-test.co.ke',directory)
    except FileExistsError:pass
    else:raise AssertionError('Initializer overwrote existing secrets')
    assert hashlib.sha256((directory/'.env').read_bytes()).hexdigest()==before
    for domain in ['https://bad.example.com/path','$(unsafe)', 'shop.example.com']:
        try:initialize(domain,directory)
        except ValueError:pass
        else:raise AssertionError('Invalid domain accepted')

def settings_check(database):
    env=os.environ.copy()
    env.update(DEBUG='0',DJANGO_SECRET_KEY='unit-test-secret-'+('abcd1234'*10),PAYMENT_MODE='sandbox')
    if database:env['DATABASE_URL']=database
    else:env.pop('DATABASE_URL',None)
    return subprocess.run([sys.executable,'-c','import config.settings; print("configured")'],cwd=root,env=env,text=True,capture_output=True)
assert settings_check('').returncode!=0,'Production must reject missing database URL'
assert settings_check('sqlite:///not-production.sqlite3').returncode!=0,'Production must reject SQLite'
assert settings_check('postgresql://test:test@localhost/test').returncode==0
print(json.dumps({'compose_structure':True,'persistent_database':True,'database_private':True,'migration_order':True,'environment_initialization':True,'secrets_not_overwritten':True,'production_rejects_sqlite':True,'production_accepts_postgresql_configuration':True}))
