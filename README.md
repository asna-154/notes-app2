# Notes App (CSC418 DevOps Assignment 3 – FA23-BDS-051)

A simple Flask web application that stores users and notes in a **MySQL** database.

- `app.py` – Flask application (register, login, logout, add/delete notes, `/health` check)
- `templates/` – HTML pages
- `Dockerfile` – builds the web app image
- `docker-compose.yml` – runs the web app (port 80) and MySQL together
- `Jenkinsfile` – CI/CD pipeline: deploy → run Selenium tests in Docker → email results to the committer

Test code: https://github.com/asna-154/notes-app2-tests


