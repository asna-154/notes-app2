// Jenkins pipeline for the Notes App (CSC418 DevOps Assignment 3, FA23-BDS-051)
// Triggered by a GitHub push (webhook) -> deploys the app with Docker Compose ->
// runs Selenium tests in a Docker container -> emails results to the person who pushed.

pipeline {
    agent any

    triggers {
        githubPush()   // run when GitHub sends a push webhook
    }

    options {
        disableConcurrentBuilds()   // one build at a time (they share port 80 and the database)
    }

    environment {
        TEST_REPO = 'https://github.com/asna-154/notes-app2-tests.git'
        APP_URL   = 'http://localhost'
    }

    stages {
        stage('Checkout App Code') {
            steps {
                checkout scm
                script {
                    // Read the pusher's details from the latest commit (NOT hard-coded)
                    env.COMMITTER_EMAIL = sh(script: 'git log -1 --pretty=format:%ae', returnStdout: true).trim()
                    env.COMMITTER_NAME  = sh(script: 'git log -1 --pretty=format:%an', returnStdout: true).trim()
                    env.COMMIT_MESSAGE  = sh(script: 'git log -1 --pretty=format:%s', returnStdout: true).trim()
                    echo "Commit by ${env.COMMITTER_NAME} <${env.COMMITTER_EMAIL}>: ${env.COMMIT_MESSAGE}"
                }
            }
        }

        stage('Deploy App (Docker Compose)') {
            steps {
                sh 'docker compose up -d --build'
                sh '''
                    echo "Waiting for the app and database to be ready..."
                    for i in $(seq 1 40); do
                        if curl -sf http://localhost/health; then
                            echo ""
                            echo "Deployment is up and running."
                            exit 0
                        fi
                        sleep 5
                    done
                    echo "App did not become healthy in time."
                    docker compose logs --tail=50
                    exit 1
                '''
            }
        }

        stage('Fetch Test Code') {
            steps {
                dir('tests') {
                    git branch: 'main', url: "${env.TEST_REPO}"
                }
            }
        }

        stage('Run Selenium Tests (Docker)') {
            steps {
                dir('tests') {
                    sh 'docker build -t notes-tests:latest .'
                    script {
                        def status = sh(returnStatus: true, script: '''
                            rm -rf results && mkdir -p results
                            docker run --rm --network host --shm-size=1g \
                                --user "$(id -u):$(id -g)" \
                                -e APP_URL="$APP_URL" \
                                -v "$PWD/results:/tests/results" \
                                notes-tests:latest
                        ''')
                        echo "Test container exit code: ${status}"
                        if (!fileExists('results/results.xml')) {
                            error("Tests did not produce a results file (exit code ${status}).")
                        }
                    }
                }
            }
        }
    }

    post {
        always {
            script {
                def total = 0, passed = 0, failed = 0, skipped = 0
                try {
                    def summary = junit(allowEmptyResults: true, testResults: 'tests/results/*.xml')
                    total   = summary.totalCount
                    failed  = summary.failCount
                    skipped = summary.skipCount
                    passed  = summary.passCount
                } catch (err) {
                    echo "Could not read test results: ${err}"
                }

                def recipient = env.COMMITTER_EMAIL ?: ''
                if (recipient) {
                    emailext(
                        to: recipient,
                        subject: "Test Results: ${currentBuild.currentResult} - ${env.JOB_NAME} #${env.BUILD_NUMBER}",
                        mimeType: 'text/html',
                        attachLog: true,
                        attachmentsPattern: 'tests/results/*.xml',
                        body: """
                            <h2>Notes App - Selenium Test Results</h2>
                            <p>Hello ${env.COMMITTER_NAME},</p>
                            <p>Your push triggered the Jenkins pipeline. Here are the results:</p>
                            <table border="1" cellpadding="6" cellspacing="0">
                                <tr><td><b>Build</b></td><td>#${env.BUILD_NUMBER} - ${currentBuild.currentResult}</td></tr>
                                <tr><td><b>Commit</b></td><td>${env.COMMIT_MESSAGE}</td></tr>
                                <tr><td><b>Pushed by</b></td><td>${env.COMMITTER_NAME} (${recipient})</td></tr>
                                <tr><td><b>Total tests</b></td><td>${total}</td></tr>
                                <tr><td><b>Passed</b></td><td>${passed}</td></tr>
                                <tr><td><b>Failed</b></td><td>${failed}</td></tr>
                                <tr><td><b>Skipped</b></td><td>${skipped}</td></tr>
                            </table>
                            <p>Application URL: <a href="http://52.63.51.172">http://52.63.51.172</a></p>
                            <p>Build details: <a href="${env.BUILD_URL}">${env.BUILD_URL}</a></p>
                            <p>The JUnit XML report and the full console log are attached.</p>
                        """
                    )
                    echo "Test results emailed to ${recipient}"
                } else {
                    echo 'No committer email found, so no email was sent.'
                }
            }
        }
    }
}
