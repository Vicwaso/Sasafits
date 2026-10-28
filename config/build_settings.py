# Only used for collectstatic while building the image. Never use at runtime.
import os
os.environ['DEBUG']='1'
os.environ['PAYMENT_MODE']='test'
os.environ.pop('DATABASE_URL',None)
os.environ.pop('REDIS_URL',None)
from .settings import *
