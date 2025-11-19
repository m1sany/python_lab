from fastapi import FastAPI, HTTPException, Form, UploadFile, File, Request, Depends, status, Response
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from datetime import timedelta, datetime
import uuid
import uvicorn
import os
import shutil
from typing import Optional

from config import ACCESS_TOKEN_EXPIRE_MINUTES
from models import UserLogin, Token, MovieCreate, Movietop, valid_users, movies_list
from auth import verify_password, create_access_token, get_current_active_user

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")

movies_data = [Movietop(**movie) for movie in movies_list]
new_movies = []

study_info = {
    "name": "Брянский государственный инженерно-технологический университет",
    "faculty": "Факультет компьютерных наук",
    "specialization": "Программная инженерия",
    "photo_url": "https://lh3.googleusercontent.com/gps-cs-s/AG0ilSxjV48NFCL8bmi5XTwDT6vcUnjlaMbP_CZByY-_aE_Yyt7_ZlwPV6pHhnzOk1eUyNW7wJYpJCHC_hNhstrerP96qBhRAVmAlSKswYJNTOvjMYoFtOC4h1IgoAQJaCT1qmoPZNCq=s1360-w1360-h1020-rw"
}


@app.get("/film-description/{film_id}")
async def get_film_description(film_id: int):
    film = None

    for m in new_movies:
        if m['id'] == film_id:
            film = m
            break

    if not film or not film.get('description_filename'):
        raise HTTPException(status_code=404, detail="Файл описания не найден")

    file_path = f"static/descriptions/{film['description_filename']}"

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Файл не найден на сервере")

    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()

        return {
            "film_name": film['name'],
            "filename": film['description_filename'],
            "content": content
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка чтения файла: {str(e)}")


@app.get("/film/{film_id}")
async def get_film_with_poster(film_id: int):
    all_movies = [movie.dict() for movie in movies_data] + new_movies

    film = None
    for m in all_movies:
        if m['id'] == film_id:
            film = m
            break

    if not film:
        raise HTTPException(status_code=404, detail="Фильм не найден")

    poster_url = film.get('poster_url') or "/static/images/default_poster.jpg"

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>{film['name']}</title>
    </head>
    <body>
        <div class="container">
            <h1>🎬 {film['name']}</h1>

            <div class="film-header">
                <div class="film-poster">
                    <img src="{poster_url}" alt="{film['name']}" 
                         onerror="this.src='/static/images/default_poster.jpg'">
                </div>
                <div class="film-info">
                    <p><strong>Режиссер:</strong> {film['director']}</p>
                    <p><strong>Год выпуска:</strong> {film['year']}</p>
                    <p><strong>Лауреат Оскара:</strong> {'🏆 Да' if film.get('is_oscar_winner') else '❌ Нет'}</p>
                    <p><strong>Добавлено:</strong> {film.get('added_by', 'Система')}</p>

                    {f'<p><strong>Файл описания:</strong> <a href="/film-description/{film["id"]}" target="_blank">Просмотреть описание</a></p>' if film.get('description_filename') else ''}
                </div>
            </div>

            <div class="nav-links">
                <a href="/movies" class="nav-link">📋 Все фильмы</a>
                <a href="/add-film-form" class="nav-link">➕ Добавить фильм</a>
                <a href="/study" class="nav-link">🎓 Учебное заведение</a>
            </div>
        </div>
    </body>
    </html>
    """

    return HTMLResponse(content=html_content)


@app.post("/login", response_model=Token)
async def login_for_access_token(user_data: UserLogin):
    if not verify_password(user_data.username, user_data.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user_data.username}, expires_delta=access_token_expires
    )

    return {"access_token": access_token, "token_type": "bearer"}


@app.post("/add-film")
async def add_film_protected(
        name: str = Form(...),
        director: str = Form(...),
        year: int = Form(...),
        is_oscar_winner: bool = Form(False),
        poster: Optional[UploadFile] = File(None),
        description_file: Optional[UploadFile] = File(None),
        current_user=Depends(get_current_active_user)
):
    poster_filename = None
    description_filename = None
    description_content = None

    if poster:
        if not poster.content_type.startswith('image/'):
            raise HTTPException(status_code=400, detail="Файл обложки должен быть изображением")

        poster_filename = f"poster_{len(new_movies) + 1}_{poster.filename}"
        poster_path = f"static/images/{poster_filename}"

        with open(poster_path, "wb") as buffer:
            shutil.copyfileobj(poster.file, buffer)

    if description_file:
        description_filename = f"desc_{len(new_movies) + 1}_{description_file.filename}"
        description_path = f"static/descriptions/{description_filename}"

        with open(description_path, "wb") as buffer:
            shutil.copyfileobj(description_file.file, buffer)

        try:
            description_file.file.seek(0)
            content = await description_file.read()
            description_content = content.decode('utf-8')
        except:
            description_content = "Не удалось прочитать содержимое файла"

    movie_data = {
        "id": len(new_movies) + 11,
        "name": name,
        "director": director,
        "year": year,
        "is_oscar_winner": is_oscar_winner,
        "poster_filename": poster_filename,
        "poster_url": f"/static/images/{poster_filename}" if poster_filename else None,
        "description_filename": description_filename,
        "description_file_url": f"/static/descriptions/{description_filename}" if description_filename else None,
        "description_content": description_content,
        "added_by": current_user.username
    }

    new_movies.append(movie_data)

    return {
        "message": "Film added successfully",
        "film": movie_data
    }


@app.get("/login-page", response_class=HTMLResponse)
async def login_page():
    html_content = os.path.join("static", "templates", "auth.html")
    return FileResponse(html_content)


@app.get("/add-film-form", response_class=HTMLResponse)
async def add_film_form():
    html_content = os.path.join("static", "templates", "add_film_form.html")
    return FileResponse(html_content)


@app.get("/", response_class=HTMLResponse)
async def root():
    html_content = """
    <html>
    <body>
        <a href="/cookie-login-page">Cookie Login</a><br>
        <a href="/login-page">JWT Login</a><br>
        <a href="/user-cookie-page">User Cookie Page</a><br>
        <a href="/movies">Все фильмы</a><br>
        <a href="/movietop/">API фильмов</a><br>
        <a href="/add-film-form">Добавить фильм JWT</a><br>
        <a href="/add-film-cookie-form">Добавить фильм cookie</a><br>
        <a href="/study">Учебное заведение</a><br>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.get("/study", response_class=HTMLResponse)
async def get_study_info():
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Учебное заведение</title>
    </head>
    <body>
        <div class="container">
            <h1>🎓 Информация об учебном заведении</h1>
            <div class="info">
                <h2>{study_info['name']}</h2>
                <p><strong>Кафедра:</strong> {study_info['faculty']}</p>
                <p><strong>Специальность:</strong> {study_info['specialization']}</p>
                <img src="{study_info['photo_url']}" alt="Фото учебного заведения" class="photo" width="600">
            </div>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.get("/movies", response_class=HTMLResponse)
async def get_all_movies_page():
    all_movies = [movie.dict() for movie in movies_data] + new_movies

    movies_html = ""
    for movie in all_movies:
        poster_url = f"/static/images/{movie.get('poster_filename')}" if movie.get(
            'poster_filename') else "/static/images/default_poster.jpg"

        movies_html += f"""
        <div class="movie-card">
            <div class="movie-poster">
                <img src="{poster_url}" alt="{movie['name']}" onerror="this.src='/static/images/default_poster.jpg'">
            </div>
            <div class="movie-info">
                <h3>{movie['name']}</h3>
                <p><strong>Режиссер:</strong> {movie['director']}</p>
                <p><strong>Год:</strong> {movie.get('year', 'Не указан')}</p>
                <p><strong>Бюджет:</strong> {movie.get('cost', 'Не указан')}</p>
                <p><strong>Оскар:</strong> {'🏆 Да' if movie.get('is_oscar_winner') else '❌ Нет'}</p>
                {f'<p><strong>Описание:</strong> {movie.get("description", "Нет описания")}</p>' if movie.get("description") else ''}
                {f'<p><strong>Добавлено:</strong> {movie.get("added_by", "Система")}</p>' if movie.get("added_by") else ''}
            </div>
        </div>
        """

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Все фильмы</title>
    </head>
    <body>
        <div class="container">
            <h1>Все фильмы ({len(all_movies)})</h1>
            <div class="movies-grid">
                {movies_html}
            </div>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.get("/movietop/{movie_name}")
async def get_movie_info(movie_name: str):
    for movie in movies_data:
        if movie.name.lower() == movie_name.lower():
            return movie

    for movie in new_movies:
        if movie['name'].lower() == movie_name.lower():
            return movie

    raise HTTPException(status_code=404, detail=f"Фильм '{movie_name}' не найден")


@app.get("/movietop/")
async def get_all_movies_api():
    all_movies = [movie.dict() for movie in movies_data] + new_movies
    return {"movies": all_movies}


session_store = {}
SESSION_EXPIRE_MINUTES = 2

session_history = {}

valid_users_cookie = {
    "admin": "admin123",
    "user": "user123",
    "test": "test123"
}


def verify_password_cookie(username: str, password: str) -> bool:
    return username in valid_users_cookie and valid_users_cookie[username] == password


def end_all_user_sessions(username: str):
    current_time = datetime.now()

    sessions_to_remove = []
    for session_token, session_data in session_store.items():
        if session_data["username"] == username:
            sessions_to_remove.append(session_token)

    for session_token in sessions_to_remove:
        del session_store[session_token]

    if username in session_history:
        for session in session_history[username]:
            if session["status"] == "active" and session["logout_time"] is None:
                session["logout_time"] = current_time
                session["status"] = "replaced"


def cleanup_expired_sessions():
    current_time = datetime.now()
    expired_sessions = []

    for session_token, session_data in session_store.items():
        if current_time > session_data["expires_at"]:
            expired_sessions.append(session_token)

    for session_token in expired_sessions:
        username = session_store[session_token]["username"]
        # Обновляем историю
        if username in session_history:
            for session in session_history[username]:
                if session["session_token"] == session_token and session["status"] == "active":
                    session["logout_time"] = current_time
                    session["status"] = "expired"
                    break
        del session_store[session_token]


def create_session_token(username: str) -> str:

    end_all_user_sessions(username)

    session_token = str(uuid.uuid4())
    expires_at = datetime.now() + timedelta(minutes=SESSION_EXPIRE_MINUTES)

    session_store[session_token] = {
        "username": username,
        "created_at": datetime.now(),
        "expires_at": expires_at,
        "last_activity": datetime.now()
    }

    if username not in session_history:
        session_history[username] = []

    session_history[username].append({
        "session_token": session_token,
        "login_time": datetime.now(),
        "logout_time": None,
        "status": "active"
    })

    return session_token


def get_session_data(session_token: str) -> Optional[dict]:

    cleanup_expired_sessions()

    if session_token not in session_store:
        return None

    session_data = session_store[session_token]

    if datetime.now() > session_data["expires_at"]:
        username = session_data["username"]
        if username in session_history:
            for session in session_history[username]:
                if session["session_token"] == session_token and session["status"] == "active":
                    session["logout_time"] = datetime.now()
                    session["status"] = "expired"
                    break
        del session_store[session_token]
        return None

    session_data["last_activity"] = datetime.now()
    return session_data


def update_session_expiry(session_token: str):
    if session_token in session_store:
        session_store[session_token]["expires_at"] = datetime.now() + timedelta(minutes=SESSION_EXPIRE_MINUTES)
        session_store[session_token]["last_activity"] = datetime.now()


def safe_datetime_format(dt):
    if isinstance(dt, datetime):
        return dt.strftime('%Y-%m-%d %H:%M:%S')
    return "Unknown"


def get_current_user_from_cookie(request: Request) -> Optional[dict]:
    session_token = request.cookies.get("session_token")

    if not session_token:
        return None

    session_data = get_session_data(session_token)
    if not session_data:
        return None

    update_session_expiry(session_token)

    return {
        "username": session_data["username"],
        "login_time": session_data["created_at"],
        "session_token": session_token
    }


async def require_auth_cookie(request: Request):
    user = get_current_user_from_cookie(request)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )
    return user


@app.post("/login-cookie")
async def login_cookie(
        response: Response,
        username: str = Form(...),
        password: str = Form(...)
):
    if not verify_password_cookie(username, password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )

    session_token = create_session_token(username)

    response.set_cookie(
        key="session_token",
        value=session_token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=SESSION_EXPIRE_MINUTES * 60
    )

    return {"message": "Login successful", "username": username}


@app.post("/logout-cookie")
async def logout_cookie(response: Response, current_user: dict = Depends(require_auth_cookie)):
    session_token = current_user["session_token"]
    username = current_user["username"]

    if username in session_history:
        for session in session_history[username]:
            if session["session_token"] == session_token and session["status"] == "active":
                session["logout_time"] = datetime.now()
                session["status"] = "logged_out"
                break

    if session_token in session_store:
        del session_store[session_token]

    response.delete_cookie(key="session_token")
    return {"message": "Logout successful"}


@app.get("/user-cookie")
async def get_user_profile_cookie(current_user: dict = Depends(require_auth_cookie)):

    session_data = get_session_data(current_user["session_token"])

    if not session_data:
        raise HTTPException(status_code=401, detail="Session expired")

    user_info = {
        "profile": {
            "username": current_user["username"],
            "login_time": safe_datetime_format(current_user["login_time"]),
            "current_time": safe_datetime_format(datetime.now()),
            "session_created": safe_datetime_format(session_data["created_at"]),
            "session_expires": safe_datetime_format(session_data["expires_at"]),
            "last_activity": safe_datetime_format(session_data["last_activity"]),
            "session_duration_minutes": SESSION_EXPIRE_MINUTES
        },
        "movies": [movie.dict() for movie in movies_data] + new_movies
    }

    return JSONResponse(content=user_info)


@app.get("/cookie-login-page", response_class=HTMLResponse)
async def cookie_login_page():
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Cookie Authentication Login</title>
    </head>
    <body>
        <h2>Cookie Authentication Login</h2>
        <form action="/login-cookie" method="post">
            <div>
                <label for="username">Username:</label>
                <input type="text" id="username" name="username" required>
            </div>
            <div>
                <label for="password">Password:</label>
                <input type="password" id="password" name="password" required>
            </div>
            <button type="submit">Login</button>
        </form>

        <div>
            <p><strong>Test Credentials:</strong></p>
            <p>admin / admin123</p>
            <p>user / user123</p>
            <p>test / test123</p>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.get("/user-cookie-page", response_class=HTMLResponse)
async def cookie_user_page(request: Request):
    try:
        current_user = get_current_user_from_cookie(request)

        if not current_user:
            return HTMLResponse(content="""
            <!DOCTYPE html>
            <html>
            <head>
                <title>Unauthorized</title>
            </head>
            <body>
                <h1>Unauthorized</h1>
                <p>You need to login first to access this page.</p>
                <a href="/cookie-login-page">Login</a>
                <a href="/movies">Movies</a>
                <a href="/">Home</a>
            </body>
            </html>
            """, status_code=401)

        update_session_expiry(current_user["session_token"])
        session_data = get_session_data(current_user["session_token"])

        if not session_data:
            return HTMLResponse(content="""
            <!DOCTYPE html>
            <html>
            <head>
                <title>Session Expired</title>
            </head>
            <body>
                <h1>Session Expired</h1>
                <p>Your session has expired. Please login again.</p>
            </body>
            </html>
            """, status_code=401)

        username = current_user["username"]
        all_movies = [movie.dict() for movie in movies_data] + new_movies

        user_session_history = session_history.get(username, [])

        session_history_html = ""
        if user_session_history:
            for i, session in enumerate(reversed(user_session_history), 1):
                login_time = safe_datetime_format(session["login_time"])
                logout_time = safe_datetime_format(session["logout_time"]) if session["logout_time"] else "Still active"
                status = session["status"]

                session_history_html += f"""
                <div style="border: 1px solid #ccc; padding: 10px; margin: 5px 0;">
                    <p><strong>Session #{i}</strong></p>
                    <p><strong>Login Time:</strong> {login_time}</p>
                    <p><strong>Logout Time:</strong> {logout_time}</p>
                    <p><strong>Status:</strong> {status}</p>
                </div>
                """
        else:
            session_history_html = "<p>No session history found</p>"

        movies_html = ""
        for movie in all_movies:
            movie_name = movie.get('name', 'Unknown Movie')
            director = movie.get('director', 'Unknown Director')
            year = movie.get('year', 'Unknown Year')
            oscar_status = 'Yes' if movie.get('is_oscar_winner') else 'No'
            added_by = movie.get('added_by', 'System')

            movies_html += f"""
            <div style="border: 1px solid #ccc; padding: 10px; margin: 10px 0;">
                <h3>{movie_name}</h3>
                <p><strong>Director:</strong> {director}</p>
                <p><strong>Year:</strong> {year}</p>
                <p><strong>Oscar Winner:</strong> {oscar_status}</p>
                <p><strong>Added by:</strong> {added_by}</p>
            </div>
            """

        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>User Profile - Cookie Auth</title>
        </head>
        <body>
            <h1>User Profile: {username}</h1>

            <h2>Current Session Info</h2>
            <div style="border: 1px solid #ccc; padding: 15px;">
                <p><strong>Login Time:</strong> {safe_datetime_format(current_user['login_time'])}</p>
                <p><strong>Current Time:</strong> {safe_datetime_format(datetime.now())}</p>
                <p><strong>Session Created:</strong> {safe_datetime_format(session_data['created_at'])}</p>
                <p><strong>Session Expires:</strong> {safe_datetime_format(session_data['expires_at'])}</p>
                <p><strong>Last Activity:</strong> {safe_datetime_format(session_data['last_activity'])}</p>
                <p><strong>Session Duration:</strong> {SESSION_EXPIRE_MINUTES} minutes</p>
            </div>

            <h2>Session History</h2>
            <div>
                {session_history_html}
            </div>

            <h2>Movies</h2>
            <div>
                {movies_html}
            </div>

            <br>
            <a href="/add-film-cookie-form">Add New Film</a> | 
            <a href="/logout-cookie">Logout</a>
        </body>
        </html>
        """

        return HTMLResponse(content=html_content)

    except Exception as e:
        error_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Error</title>
        </head>
        <body>
            <h1>Internal Server Error</h1>
            <p><strong>Error:</strong> {str(e)}</p>
            <br>
        </body>
        </html>
        """
        return HTMLResponse(content=error_html, status_code=500)


@app.get("/add-film-cookie-form", response_class=HTMLResponse)
async def add_film_cookie_form(request: Request):
    try:
        current_user = get_current_user_from_cookie(request)

        if not current_user:
            return HTMLResponse(content="""
            <!DOCTYPE html>
            <html>
            <head>
                <title>Unauthorized</title>
            </head>
            <body>
                <h1>Unauthorized</h1>
                <p>You need to login first to access this page.</p>
                <a href="/cookie-login-page">Login with Cookie</a>
            </body>
            </html>
            """, status_code=401)

        html_content = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Add Film - Cookie Auth</title>
        </head>
        <body>
            <h1>Add New Film</h1>
            <form action="/add-film-cookie" method="post" enctype="multipart/form-data">
                <div>
                    <label for="name">Film Name:</label>
                    <input type="text" id="name" name="name" required>
                </div>
                <div>
                    <label for="director">Director:</label>
                    <input type="text" id="director" name="director" required>
                </div>
                <div>
                    <label for="year">Year:</label>
                    <input type="number" id="year" name="year" required>
                </div>
                <div>
                    <label for="is_oscar_winner">Oscar Winner:</label>
                    <input type="checkbox" id="is_oscar_winner" name="is_oscar_winner">
                </div>
                <div>
                    <label for="poster">Poster Image:</label>
                    <input type="file" id="poster" name="poster" accept="image/*">
                </div>
                <div>
                    <label for="description_file">Description File:</label>
                    <input type="file" id="description_file" name="description_file">
                </div>
                <button type="submit">Add Film</button>
            </form>
            <br>
        </body>
        </html>
        """
        return HTMLResponse(content=html_content)

    except Exception as e:
        error_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Error</title>
        </head>
        <body>
            <h1>Error</h1>
            <p>{str(e)}</p>
            <a href="/cookie-login-page">Login</a>
        </body>
        </html>
        """
        return HTMLResponse(content=error_html, status_code=500)


@app.post("/add-film-cookie")
async def add_film_cookie(
        request: Request,
        response: Response,
        name: str = Form(...),
        director: str = Form(...),
        year: int = Form(...),
        is_oscar_winner: bool = Form(False),
        poster: Optional[UploadFile] = File(None),
        description_file: Optional[UploadFile] = File(None)
):
    try:
        current_user = get_current_user_from_cookie(request)
        if not current_user:
            raise HTTPException(status_code=401, detail="Not authenticated")

        update_session_expiry(current_user["session_token"])

        poster_filename = None
        description_filename = None
        description_content = None

        if poster:
            if not poster.content_type.startswith('image/'):
                raise HTTPException(status_code=400, detail="Файл обложки должен быть изображением")

            poster_filename = f"poster_cookie_{len(new_movies) + 1}_{poster.filename}"
            poster_path = f"static/images/{poster_filename}"

            with open(poster_path, "wb") as buffer:
                shutil.copyfileobj(poster.file, buffer)

        if description_file:
            description_filename = f"desc_cookie_{len(new_movies) + 1}_{description_file.filename}"
            description_path = f"static/descriptions/{description_filename}"

            with open(description_path, "wb") as buffer:
                shutil.copyfileobj(description_file.file, buffer)

            try:
                description_file.file.seek(0)
                content = await description_file.read()
                description_content = content.decode('utf-8')
            except:
                description_content = "Не удалось прочитать содержимое файла"

        movie_data = {
            "id": len(new_movies) + 11,
            "name": name,
            "director": director,
            "year": year,
            "is_oscar_winner": is_oscar_winner,
            "poster_filename": poster_filename,
            "poster_url": f"/static/images/{poster_filename}" if poster_filename else None,
            "description_filename": description_filename,
            "description_file_url": f"/static/descriptions/{description_filename}" if description_filename else None,
            "description_content": description_content,
            "added_by": current_user["username"] + " (cookie)"
        }

        new_movies.append(movie_data)

        success_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Film Added</title>
        </head>
        <body>
            <h1>Film Added Successfully!</h1>
            <div style="border: 1px solid #ccc; padding: 15px; margin: 10px 0;">
                <h3>{movie_data['name']}</h3>
                <p><strong>Director:</strong> {movie_data['director']}</p>
                <p><strong>Year:</strong> {movie_data['year']}</p>
                <p><strong>Oscar Winner:</strong> {'Yes' if movie_data['is_oscar_winner'] else 'No'}</p>
                <p><strong>Added by:</strong> {movie_data['added_by']}</p>
            </div>
            <br>
            <a href="/add-film-cookie-form">Add Another Film</a> | 
            <a href="/user-cookie-page">Back to Profile</a> | 
            <a href="/movies">All Movies</a>
        </body>
        </html>
        """

        return HTMLResponse(content=success_html)

    except HTTPException:
        raise
    except Exception as e:
        error_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Error</title>
        </head>
        <body>
            <h1>Error Adding Film</h1>
            <p>{str(e)}</p>
            <a href="/add-film-cookie-form">Try Again</a>
        </body>
        </html>
        """
        return HTMLResponse(content=error_html, status_code=500)


@app.get("/debug-sessions")
async def debug_sessions():
    cleanup_expired_sessions()

    current_sessions = {}
    for token, data in session_store.items():
        current_sessions[token[:8] + "..."] = {
            "username": data["username"],
            "created": safe_datetime_format(data["created_at"]),
            "expires": safe_datetime_format(data["expires_at"]),
            "status": "active"
        }

    return {
        "active_sessions": current_sessions,
        "total_active": len(session_store),
        "session_history": session_history
    }