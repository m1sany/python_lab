from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class UserLogin(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: str = None

class MovieCreate(BaseModel):
    name: str
    director: str
    year: int
    is_oscar_winner: bool
    description: Optional[str] = None

class Movietop(BaseModel):
    name: str
    id: int
    cost: int
    director: str
    poster_filename: str

# Валидные пользователи
valid_users = {
    "admin": "password123",
    "user": "user123",
    "test": "test123"
}

# Исходные данные фильмов
movies_list = [
    {"name": "Зеленая миля", "id": 1, "cost": 60000000, "director": "Фрэнк Дарабонт", 'poster_filename': "film1.jpg"},
    {"name": "Побег из Шоушенка", "id": 2, "cost": 25000000, "director": "Фрэнк Дарабонт", "poster_filename": "film2.jpg"},
    {"name": "Форрест Гамп", "id": 3, "cost": 55000000, "director": "Роберт Земекис", "poster_filename": "film3.jpg"},
    {"name": "Список Шиндлера", "id": 4, "cost": 22000000, "director": "Стивен Спилберг", "poster_filename": "film4.jpg"},
    {"name": "Крестный отец", "id": 5, "cost": 6000000, "director": "Фрэнсис Форд Коппола", "poster_filename": "film5.jpg"},
    {"name": "Начало", "id": 6, "cost": 160000000, "director": "Кристофер Нолан", "poster_filename": "film6.jpg"},
    {"name": "Интерстеллар", "id": 7, "cost": 165000000, "director": "Кристофер Нолан", "poster_filename": "film7.jpg"},
    {"name": "Леон", "id": 8, "cost": 16000000, "director": "Люк Бессон", "poster_filename": "film8.jpg"},
    {"name": "Криминальное чтиво", "id": 9, "cost": 8000000, "director": "Квентин Тарантино", "poster_filename": "film9.jpg"},
    {"name": "Бойцовский клуб", "id": 10, "cost": 63000000, "director": "Дэвид Финчер", "poster_filename": "film10.jpg"}
]