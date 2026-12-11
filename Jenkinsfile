pipeline {
    agent any

    // Automatically check GitHub every minute for new commits (works locally without exposing Jenkins to the internet)
    triggers {
        pollSCM('* * * * *')
    }

    options {
        buildDiscarder(logRotator(numToKeepStr: '10'))
        timestamps()
    }

    environment {
        COMPOSE_PROJECT_NAME = 'visitor-counter'
        FLASK_IMAGE = 'visitor-flask:latest'
        HEALTH_URL = 'http://nginx/health'
        APP_URL = 'http://nginx/'
    }

    stages {
        stage('Stage 1: Checkout Code from GitHub') {
            steps {
                echo 'Fetching latest source code from GitHub...'
                checkout scm
            }
        }

        stage('Stage 2: Build Docker Images') {
            steps {
                echo 'Building the Flask and Nginx Docker images...'
                sh 'docker compose build flask-app nginx'
            }
        }

        stage('Stage 3: Test the Application') {
            steps {
                echo 'Running automated unit tests inside the built Flask Docker image...'
                sh '''
                    docker run --rm ${FLASK_IMAGE} python -c "
import unittest
from unittest.mock import patch
import app

class TestVisitorApp(unittest.TestCase):
    def test_health_ok(self):
        client = app.app.test_client()
        with patch.object(app, 'redis_client') as mock_redis:
            mock_redis.ping.return_value = True
            res = client.get('/health')
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.get_json()['status'], 'healthy')

    def test_home_increments_counter(self):
        client = app.app.test_client()
        with patch.object(app, 'redis_client') as mock_redis:
            mock_redis.incr.return_value = 42
            res = client.get('/')
            self.assertEqual(res.status_code, 200)
            self.assertIn(b'42', res.data)

    def test_api_count(self):
        client = app.app.test_client()
        with patch.object(app, 'redis_client') as mock_redis:
            mock_redis.get.return_value = '7'
            res = client.get('/api/count')
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.get_json()['visitor_count'], 7)

suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestVisitorApp)
result = unittest.TextTestRunner(verbosity=2).run(suite)
if not result.wasSuccessful():
    raise SystemExit(1)
"
                '''
            }
        }

        stage('Stage 4: Deploy Application with Docker Compose') {
            steps {
                echo 'Deploying Redis, Flask, and Nginx containers using Docker Compose...'
                // Keep Redis data container intact and exclude Jenkins so Jenkins never restarts itself
                sh '''
                    docker compose up -d --no-recreate redis
                    docker compose up -d --no-deps flask-app nginx
                '''
            }
        }

        stage('Stage 5: Verify Application Health') {
            steps {
                echo 'Verifying live application health through Nginx reverse proxy...'
                sh '''
                    for i in $(seq 1 15); do
                        if curl -fsS "${HEALTH_URL}" > /tmp/health.json; then
                            echo "Health check passed:"
                            cat /tmp/health.json
                            echo ""
                            echo "Current visitor API response:"
                            curl -fsS "${APP_URL}api/count"
                            echo ""
                            exit 0
                        fi
                        echo "Attempt $i/15: Waiting for Flask and Nginx to become ready..."
                        sleep 2
                    done
                    echo "ERROR: Application health check failed after 30 seconds."
                    docker compose logs --tail=50 flask-app nginx redis
                    exit 1
                '''
            }
        }

        stage('Stage 6: Display Pipeline Status') {
            steps {
                echo 'Pipeline finished all verification steps successfully!'
            }
        }
    }

    post {
        success {
            echo 'SUCCESS: Automated Visitor Counter CI/CD pipeline completed and application is healthy!'
        }
        failure {
            echo 'FAILURE: Automated Visitor Counter CI/CD pipeline failed. Review the console logs above.'
        }
    }
}
