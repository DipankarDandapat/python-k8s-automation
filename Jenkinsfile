pipeline {
    agent any
    environment {
        SELENIUM_HUB_URL = "http://selenium-hub:4444/wd/hub"
    }
    stages {
        stage("Build Docker Image") {
            steps {
                script {
                    // Build the Docker image for the test runner
                    sh "docker build -t python-k8s-automation:latest ."
                }
            }
        }
        stage("Deploy Selenium Grid on Kubernetes") {
            steps {
                script {
                    // Apply Kubernetes manifests for Selenium Hub and Nodes
                    sh "kubectl apply -f k8s/selenium-hub.yaml"
                    sh "kubectl apply -f k8s/selenium-nodes.yaml"
                    // Wait for Selenium Hub and Nodes to be ready
                    sh "kubectl wait --for=condition=ready pod -l app=selenium-hub --timeout=120s"
                    sh "kubectl wait --for=condition=ready pod -l app=selenium-node-chrome --timeout=120s"
                    sh "kubectl wait --for=condition=ready pod -l app=selenium-node-firefox --timeout=120s"
                }
            }
        }
        stage("Run Tests on Kubernetes") {
            steps {
                script {
                    // Run tests using the Docker image as a Kubernetes Job
                    // Create a temporary YAML for the Job
                    sh """cat <<EOF > k8s/test-job.yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: pytest-runner-\$BUILD_NUMBER
spec:
  template:
    spec:
      containers:
      - name: pytest-runner
        image: python-k8s-automation:latest
        env:
        - name: SELENIUM_HUB_URL
          value: "http://selenium-hub:4444/wd/hub"
        imagePullPolicy: Never # Use local image for demonstration
      restartPolicy: Never
  backoffLimit: 4
EOF"""
                    sh "kubectl apply -f k8s/test-job.yaml"
                    sh "kubectl wait --for=condition=complete job/pytest-runner-\$BUILD_NUMBER --timeout=300s"
                    sh "kubectl logs job/pytest-runner-\$BUILD_NUMBER"
                }
            }
        }
    }
    post {
        always {
            script {
                // Clean up Kubernetes resources
                sh "kubectl delete -f k8s/selenium-hub.yaml --ignore-not-found=true"
                sh "kubectl delete -f k8s/selenium-nodes.yaml --ignore-not-found=true"
                sh "kubectl delete -f k8s/test-job.yaml --ignore-not-found=true"
            }
        }
    }
}
