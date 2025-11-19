from decouple import config

SECRET_KEY = config('SECRET_KEY', default='your-secret-key-change-in-production')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30