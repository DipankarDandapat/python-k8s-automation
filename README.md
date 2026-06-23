# Python Kubernetes Automation Project

A complete end-to-end framework for running **Selenium tests in parallel** on a **Selenium Grid deployed on Kubernetes**, with Jenkins CI/CD integration. This project demonstrates how to scale browser nodes, distribute test execution, and achieve faster feedback loops.

---

## Architecture Overview

```
┌────────────────────────────────────────────────────────────────────┐
│                     Kubernetes Cluster                             │
│                                                                    │
│  ┌──────────────────────────────────────────────────────────┐      │
│  │              Selenium Hub (Port 4444)                    │      │
│  │     - Receives test requests                             │      │
│  │     - Distributes sessions to available nodes            │      │
│  │     - Manages node registration via EventBus (4442/4443) │      │
│  └──────────────────┬───────────────────────────────────────┘      │
│                     │                                              │
│         ┌───────────┼───────────┐                                  │
│         │           │           │                                  │
│  ┌──────▼──┐ ┌──────▼──┐ ┌──────▼──┐                               │
│  │ Chrome  │ │ Chrome  │ │ Chrome  │  ← 3 replicas (scalable)      │
│  │ Node 1  │ │ Node 2  │ │ Node 3  │                               │
│  └─────────┘ └─────────┘ └─────────┘                               │
│                                                                    │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐                            │
│  │ Firefox  │ │ Firefox  │ │ Firefox  │  ← 3 replicas (scalable)   │
│  │ Node 1   │ │ Node 2   │ │ Node 3   │                            │
│  └──────────┘ └──────────┘ └──────────┘                            │
│                                                                    │
│  ┌──────────────────────────────────────────────────────────┐      │
│  │          Test Runner (Kubernetes Job)                    │      │
│  │     - Runs pytest with pytest-xdist (-n 3)               │      │
│  │     - Connects to Hub via internal DNS                   │      │
│  └──────────────────────────────────────────────────────────┘      │
└────────────────────────────────────────────────────────────────────┘
```

---

## Project Structure

```
python-k8s-automation/
├── tests/
│   ├── conftest.py          # Pytest fixtures - WebDriver setup with Chrome/Firefox parametrization
│   └── test_example.py      # 8 test cases × 2 browsers = 16 test executions
├── k8s/
│   ├── selenium-hub.yaml    # Deployment + Service for Selenium Hub
│   ├── selenium-nodes.yaml  # Deployments for Chrome (3 replicas) & Firefox (3 replicas)
│   └── test-runner-job.yaml # Kubernetes Job to execute tests inside the cluster
├── Dockerfile               # Python test runner container image
├── Jenkinsfile              # Jenkins CI/CD pipeline
├── requirements.txt         # pytest, selenium, pytest-xdist, pytest-html
└── README.md
```

---

## Prerequisites

- **Docker Desktop** with Kubernetes enabled
- **kubectl** CLI tool
- **Python 3.9+** and `pip`
- **Jenkins** (optional, for CI/CD)

---

## Understanding Selenium Grid on Kubernetes

### What is Selenium Grid?

Selenium Grid allows you to run tests on multiple machines/browsers simultaneously. It consists of:

| Component | Role |
|-----------|------|
| **Hub** | Central point that receives test requests and routes them to available nodes |
| **Node** | A machine/container with a browser that executes the actual test |

### Why Kubernetes?

- **Scale nodes instantly** — need 5 Chrome browsers? Just set `replicas: 5`
- **Self-healing** — if a node crashes, Kubernetes restarts it automatically
- **Resource management** — CPU/memory limits per node prevent resource starvation
- **Internal networking** — test runner talks to hub via Kubernetes DNS (no port-forwarding needed)

---

## Kubernetes Manifests Explained

### 1. Selenium Hub — Deployment & Service

**File:** `k8s/selenium-hub.yaml`

```yaml
# DEPLOYMENT — runs the Selenium Hub container
apiVersion: apps/v1
kind: Deployment
metadata:
  name: selenium-hub
spec:
  replicas: 1              # Only 1 hub needed
  selector:
    matchLabels:
      app: selenium-hub
  template:
    spec:
      containers:
      - name: selenium-hub
        image: selenium/hub:4.18.0
        ports:
        - containerPort: 4444   # WebDriver HTTP endpoint
        - containerPort: 4442   # EventBus PUBLISH port (nodes register here)
        - containerPort: 4443   # EventBus SUBSCRIBE port (nodes listen here)
        resources:
          limits:
            cpu: "500m"
            memory: "512Mi"
---
# SERVICE — exposes the Hub to other pods and external access
apiVersion: v1
kind: Service
metadata:
  name: selenium-hub
spec:
  type: NodePort
  ports:
    - port: 4444
      targetPort: 4444
      nodePort: 30001       # Access from outside cluster via localhost:30001
      name: http
    - port: 4442
      targetPort: 4442
      name: publish
    - port: 4443
      targetPort: 4443
      name: subscribe
  selector:
    app: selenium-hub
```

**Key Concepts:**
- **Deployment** ensures the Hub pod is always running (restarts on failure)
- **Service (NodePort)** creates a stable DNS name `selenium-hub` inside the cluster and exposes port 30001 externally
- Nodes find the hub via the service name `selenium-hub` (Kubernetes internal DNS)

---

### 2. Selenium Nodes — Chrome & Firefox Deployments

**File:** `k8s/selenium-nodes.yaml`

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: selenium-node-chrome
spec:
  replicas: 3              # ← 3 Chrome browser instances for parallel testing
  template:
    spec:
      containers:
      - name: selenium-node-chrome
        image: selenium/node-chrome:4.18.0
        env:
        - name: SE_EVENT_BUS_HOST
          value: "selenium-hub"           # Points to Hub service name
        - name: SE_EVENT_BUS_PUBLISH_PORT
          value: "4442"                   # Hub's publish port
        - name: SE_EVENT_BUS_SUBSCRIBE_PORT
          value: "4443"                   # Hub's subscribe port
        resources:
          limits:
            memory: "1Gi"
            cpu: "1000m"
          requests:
            memory: "512Mi"
            cpu: "500m"
```

**How nodes register with the Hub:**
1. Node starts and reads `SE_EVENT_BUS_HOST` → resolves to `selenium-hub` service IP
2. Node connects to port `4442` (publish) and `4443` (subscribe) on the Hub
3. Hub adds the node to its pool of available browsers
4. When a test requests a Chrome session, Hub routes it to an idle Chrome node

---

### 3. Test Runner — Kubernetes Job

**File:** `k8s/test-runner-job.yaml`

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: selenium-test-runner
spec:
  backoffLimit: 0           # Don't retry on failure
  template:
    spec:
      restartPolicy: Never
      containers:
      - name: test-runner
        image: dipankar2025/python-k8s-automation:latest
        env:
        - name: SELENIUM_HUB_URL
          value: "http://selenium-hub:4444/wd/hub"   # Internal cluster URL
        command:
        - sh
        - -c
        - |
          pytest \
            -n 3 \                    # 3 parallel workers
            --dist=load \             # Distribute tests by load balancing
            -v \
            --html=/app/reports/report.html \
            --self-contained-html \
            tests/
```

**Why a Job?**
- A Job runs to completion (unlike Deployments that run forever)
- Perfect for test execution — run tests, collect results, exit

---

## Scaling Chrome/Firefox Nodes

### Scale to 5 Chrome nodes with a single command:

```bash
kubectl scale deployment selenium-node-chrome --replicas=5
```

### Scale to 10 Firefox nodes:

```bash
kubectl scale deployment selenium-node-firefox --replicas=10
```

### Verify running nodes:

```bash
kubectl get pods -l app=selenium-node-chrome
```

Output:
```
NAME                                    READY   STATUS    RESTARTS   AGE
selenium-node-chrome-6d4b8c7f9-abc12   1/1     Running   0          2m
selenium-node-chrome-6d4b8c7f9-def34   1/1     Running   0          2m
selenium-node-chrome-6d4b8c7f9-ghi56   1/1     Running   0          2m
selenium-node-chrome-6d4b8c7f9-jkl78   1/1     Running   0          30s
selenium-node-chrome-6d4b8c7f9-mno90   1/1     Running   0          30s
```

### Or edit the YAML directly:

In `k8s/selenium-nodes.yaml`, change:
```yaml
spec:
  replicas: 5    # Change from 3 to 5
```
Then apply:
```bash
kubectl apply -f k8s/selenium-nodes.yaml
```

---

## Parallel Test Execution

### How it works:

```
pytest -n 3 --dist=load tests/
```

| Flag | Meaning |
|------|---------|
| `-n 3` | Spawn 3 parallel worker processes |
| `-n auto` | Spawn workers equal to CPU cores |
| `--dist=load` | Distribute tests to workers as they become free (load balancing) |
| `--dist=each` | Send every test to every worker |

### Execution Flow:

```
pytest-xdist spawns 3 workers
    │
    ├── Worker gw0 → Requests Chrome session → Hub routes to Chrome Node 1
    ├── Worker gw1 → Requests Firefox session → Hub routes to Firefox Node 1
    └── Worker gw2 → Requests Chrome session → Hub routes to Chrome Node 2
    
Each worker runs tests independently and in parallel
```

### Matching workers to nodes:

| Parallel Workers (`-n`) | Chrome Replicas Needed | Firefox Replicas Needed |
|--------------------------|------------------------|-------------------------|
| 3 | 3 | 3 |
| 5 | 5 | 5 |
| 10 | 10 | 10 |

**Rule of thumb:** Number of replicas per browser ≥ number of parallel workers (`-n`)

### Cross-browser parametrization:

The `conftest.py` fixture is parametrized with `["chrome", "firefox"]`, so **each test runs on both browsers**:
- 8 test functions × 2 browsers = **16 total test executions**
- With `-n 3`, these 16 tests are distributed across 3 workers running in parallel

---

## Step-by-Step Setup

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

Dependencies:
- `pytest==8.0.0` — test framework
- `selenium==4.18.0` — browser automation
- `pytest-xdist==3.5.0` — parallel test execution
- `pytest-html==4.1.1` — HTML test reports

### 2. Deploy Selenium Grid

```bash
# Deploy Hub first (nodes need it to register)
kubectl apply -f k8s/selenium-hub.yaml

# Deploy browser nodes
kubectl apply -f k8s/selenium-nodes.yaml

# Wait for everything to be ready
kubectl wait --for=condition=ready pod -l app=selenium-hub --timeout=120s
kubectl wait --for=condition=ready pod -l app=selenium-node-chrome --timeout=120s
kubectl wait --for=condition=ready pod -l app=selenium-node-firefox --timeout=120s
```

### 3. Verify Grid is Running

```bash
kubectl get pods
```

Expected output:
```
NAME                                     READY   STATUS    RESTARTS   AGE
selenium-hub-7b8c6d5f4-x9k2m           1/1     Running   0          60s
selenium-node-chrome-6d4b8c7f9-abc12    1/1     Running   0          45s
selenium-node-chrome-6d4b8c7f9-def34    1/1     Running   0          45s
selenium-node-chrome-6d4b8c7f9-ghi56    1/1     Running   0          45s
selenium-node-firefox-5c3a7b8e2-uvw12   1/1     Running   0          45s
selenium-node-firefox-5c3a7b8e2-xyz34   1/1     Running   0          45s
selenium-node-firefox-5c3a7b8e2-rst56   1/1     Running   0          45s
```

Access Selenium Grid Console: http://localhost:30001/ui

### 4. Run Tests Locally (from your machine)

```bash
# Port-forward the hub to your local machine
kubectl port-forward service/selenium-hub 4444:4444

# Run tests (in another terminal)
pytest -n 3 --dist=load -v tests/
```

### 5. Run Tests Inside Kubernetes (Recommended)

Build and push the Docker image:
```bash
docker build --no-cache -t dipankar2025/python-k8s-automation:latest .
docker push dipankar2025/python-k8s-automation:latest
```

Run the test job:
```bash
kubectl apply -f k8s/test-runner-job.yaml
```

Watch test output in real-time:
```bash
kubectl logs -f job/selenium-test-runner
```

### 6. Full Rebuild & Run (Single Command)

```bash
docker build --no-cache -t dipankar2025/python-k8s-automation:latest . && \
docker push dipankar2025/python-k8s-automation:latest && \
kubectl delete -f k8s/test-runner-job.yaml --ignore-not-found && \
kubectl apply -f k8s/test-runner-job.yaml && \
kubectl logs -f job/selenium-test-runner
```

### 7. Cleanup

```bash
kubectl delete -f k8s/test-runner-job.yaml
kubectl delete -f k8s/selenium-nodes.yaml
kubectl delete -f k8s/selenium-hub.yaml
```

---

## CI/CD with Jenkins

The `Jenkinsfile` automates the entire workflow:

```
Build Docker Image → Deploy Selenium Grid → Wait for Pods → Run Tests → Cleanup
```

### Pipeline Stages:

1. **Build Docker Image** — builds the test runner container
2. **Deploy Selenium Grid** — applies Hub + Node YAMLs, waits for readiness
3. **Run Tests** — creates a Kubernetes Job, waits for completion, captures logs
4. **Cleanup (always)** — deletes all K8s resources regardless of test outcome

### Jenkins Setup:

1. Install Jenkins with Docker and kubectl access
2. Create a Pipeline job → point to this repo's `Jenkinsfile`
3. Trigger the job — it handles everything automatically

---

## Debugging

### Check pod logs:
```bash
kubectl logs -l app=selenium-hub
kubectl logs -l app=selenium-node-chrome
```

### Check if nodes registered with hub:
```bash
curl http://localhost:30001/status
```

### Enter a running container:
```bash
kubectl exec -it <pod-name> -- /bin/bash
```

### Check test runner job status:
```bash
kubectl get jobs
kubectl describe job selenium-test-runner
```

### Common Issues:

| Issue | Cause | Fix |
|-------|-------|-----|
| Nodes not registering | Hub not ready when nodes started | Delete nodes, wait for hub, reapply nodes |
| Session timeout | Not enough nodes for parallel workers | Scale up replicas: `kubectl scale deployment selenium-node-chrome --replicas=5` |
| ImagePullBackOff | Docker image not pushed | Run `docker push dipankar2025/python-k8s-automation:latest` |
| Job shows `Error` | Tests failed | Check logs: `kubectl logs job/selenium-test-runner` |

---

## Performance Tips

- **Run tests inside the cluster** (as a Job) — eliminates network latency between test runner and browsers
- **Match `-n` workers to node replicas** — prevents session queuing
- **Use `--dist=load`** — balances test distribution based on actual execution time
- **Set resource requests/limits** — prevents nodes from being OOM-killed
- **Scale nodes before running tests** — gives time for nodes to register with hub

---

## Quick Reference Commands

```bash
# Deploy everything
kubectl apply -f k8s/

# Scale Chrome nodes to 5
kubectl scale deployment selenium-node-chrome --replicas=5

# Check grid status
kubectl get pods -l app=selenium-hub
kubectl get pods -l app=selenium-node-chrome
kubectl get pods -l app=selenium-node-firefox

# Run tests in cluster
kubectl apply -f k8s/test-runner-job.yaml

# Watch logs
kubectl logs -f job/selenium-test-runner

# Tear down everything
kubectl delete -f k8s/
```
