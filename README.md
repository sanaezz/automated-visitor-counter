# Automated Visitor Counter Application Using GitHub, Jenkins, and Docker

A beginner-friendly end-to-end DevOps project demonstrating containerization, reverse proxying, persistent storage, and automated CI/CD on Windows using **Python Flask**, **Redis**, **Nginx**, **Docker**, **Docker Compose**, **Jenkins**, and **GitHub**.

---

## Architecture Overview

```text
Browser (http://localhost)
        │
        ▼
  [ Nginx Container ]  (Port 80 -> Reverse Proxy)
        │
        ▼
  [ Flask Container ]  (Port 5000 -> Python App + Gunicorn)
        │
        ▼
  [ Redis Container ]  (Port 6379 -> Visitor Count Storage)

---------------------------------------------------------

Developer Push (git push) ──▶ [ GitHub Repository ]
                                     ▲
                                     │ (Polls every 1 min)
                              [ Jenkins Container ] (Port 8080)
                                     │
                                     ▼
                         Build -> Test -> Deploy -> Health Check
```

All 4 containers run inside a shared Docker bridge network named `visitor-network`:
1. `visitor-nginx` (`nginx:alpine`) — Public entry point on port `80`
2. `visitor-flask` (`visitor-flask:latest`) — Python Flask web application on internal port `5000`
3. `visitor-redis` (`redis:7-alpine`) — In-memory database with persistent volume `redis-data`
4. `visitor-jenkins` (`visitor-jenkins:latest`) — Jenkins CI/CD server on port `8080`

---

## Folder Structure

```text
Automated Visitor Counter Application/
├── app/
│   ├── app.py              # Flask web app with /, /api/count, and /health endpoints
│   ├── Dockerfile          # Container image definition for Flask + Gunicorn
│   └── requirements.txt    # Python dependencies (Flask, redis, gunicorn)
├── jenkins/
│   └── Dockerfile          # Custom Jenkins image with Docker CLI & Compose v2 installed
├── nginx/
│   ├── default.conf        # Nginx reverse proxy rules forwarding port 80 -> flask-app:5000
│   └── Dockerfile          # Self-contained Nginx image (bakes in default.conf)
├── .gitignore              # Prevents cache, secrets, and OS junk files from being committed
├── docker-compose.yml      # Defines all 4 containers, volumes, and network
├── Jenkinsfile             # 6-stage CI/CD pipeline definition
└── README.md               # Complete documentation and setup instructions
```

---

## Prerequisites (Windows)

1. **Docker Desktop for Windows** (with WSL 2 backend enabled and running)
2. **Git for Windows**
3. **A free GitHub account**

---

## Quick Start (PowerShell)

Open PowerShell in the project folder and start all 4 containers:

```powershell
docker compose up -d --build
```

Check running containers:

```powershell
docker compose ps
```

Verify the Visitor Counter web app:
- Open `http://localhost` in your browser (each refresh increments the visitor count).
- Check health endpoint: `http://localhost/health`

Access Jenkins:
- Open `http://localhost:8080`
- Get the initial Jenkins admin password:
  ```powershell
  docker exec visitor-jenkins cat /var/jenkins_home/secrets/initialAdminPassword
  ```

---

## Jenkins & GitHub Setup Summary

1. Push this project to a GitHub repository.
2. Open Jenkins (`http://localhost:8080`), unlock it, and install **Suggested Plugins**.
3. Create a **New Item** -> select **Pipeline** -> name it `visitor-counter-pipeline`.
4. Under **Build Triggers**, check **Poll SCM** and enter `* * * * *` (this checks GitHub every minute without exposing your PC to the internet).
5. Under **Pipeline**:
   - **Definition**: `Pipeline script from SCM`
   - **SCM**: `Git`
   - **Repository URL**: Your GitHub repository URL (`https://github.com/<username>/<repo>.git`)
   - *(If your repository is private, add a GitHub Personal Access Token inside Jenkins Credentials — never hardcode tokens in files.)*
   - **Branch Specifier**: `*/main`
   - **Script Path**: `Jenkinsfile`
6. Click **Save** and run **Build Now** once so Jenkins registers the pipeline and trigger.
7. From now on, every `git push` to `main` automatically triggers all 6 CI/CD stages!

---

## CI/CD Pipeline Stages

1. **Stage 1: Checkout Code from GitHub** — Clones the latest commit from GitHub.
2. **Stage 2: Build Docker Images** — Runs `docker compose build flask-app nginx`.
3. **Stage 3: Test the Application** — Runs Python `unittest` checks inside the newly built Docker image.
4. **Stage 4: Deploy Application with Docker Compose** — Runs `docker compose up -d --no-recreate redis`, then `docker compose up -d --no-deps flask-app nginx`, so Redis data and Jenkins are never restarted.
5. **Stage 5: Verify Application Health** — Calls `http://nginx/health` and `http://nginx/api/count` through the Docker network.
6. **Stage 6: Display Pipeline Status** — Reports `SUCCESS` or `FAILURE` in Jenkins logs.

---

## Common Troubleshooting

- **`docker` not recognized in PowerShell:** Install Docker Desktop for Windows, restart PowerShell, and ensure Docker Desktop is running.
- **Port 80 already in use:** Stop IIS (`iisreset /stop` as Administrator) or change `"80:80"` in `docker-compose.yml` to `"8081:80"` and update `http://localhost:8081`.
- **Jenkins permission denied on `/var/run/docker.sock`:** Ensure `user: root` is present under `jenkins` in `docker-compose.yml` and Docker Desktop is running.
- **Pipeline doesn't trigger after `git push`:** Run **Build Now** once manually first so Jenkins reads the `triggers { pollSCM('* * * * *') }` block from `Jenkinsfile`, and wait up to 60 seconds.
