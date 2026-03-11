"""
=============================================================================
  SCÉNARIOS DE FAUTES KUBERNETES SIMULÉES
=============================================================================
  Chaque scénario contient :
    - name : Nom du scénario
    - kubectl_output : Sortie réaliste de `kubectl describe pod` / `kubectl get`
    - logs : Logs applicatifs (stdout du container)
    - events : Events Kubernetes associés
  
  + GROUND_TRUTH : La vérité terrain pour évaluer les réponses LLM
=============================================================================
"""

SCENARIOS = [
    # ========================================================================
    # 1. OOMKilled — Dépassement de la limite mémoire
    # ========================================================================
    {
        "name": "OOMKilled",
        "kubectl_output": """
NAME                            READY   STATUS      RESTARTS   AGE
checkout-api-6d8f9b7c4-x78z    0/1     OOMKilled   5          12m

--- kubectl describe pod checkout-api-6d8f9b7c4-x78z -n prod ---

Name:         checkout-api-6d8f9b7c4-x78z
Namespace:    prod
Status:       Running
Containers:
  checkout:
    Image:          registry.internal/checkout-api:v2.3.1
    State:          Waiting
      Reason:       CrashLoopBackOff
    Last State:     Terminated
      Reason:       OOMKilled
      Exit Code:    137
    Resources:
      Limits:
        memory:  512Mi
      Requests:
        memory:  256Mi
    Restart Count:  5
""",
        "logs": """
2026-03-10T14:22:01Z INFO  Starting checkout-api v2.3.1
2026-03-10T14:22:02Z INFO  Connected to PostgreSQL (prod-db:5432)
2026-03-10T14:22:02Z INFO  Loading product catalog into cache...
2026-03-10T14:22:15Z WARN  Memory usage: 420Mi / 512Mi (82%)
2026-03-10T14:22:18Z WARN  Memory usage: 498Mi / 512Mi (97%)
2026-03-10T14:22:19Z ERROR java.lang.OutOfMemoryError: Java heap space
    at com.checkout.cache.ProductCache.loadAll(ProductCache.java:142)
    at com.checkout.Application.main(Application.java:38)
""",
        "events": """
LAST SEEN   TYPE      REASON      OBJECT                              MESSAGE
2m          Warning   OOMKilling  pod/checkout-api-6d8f9b7c4-x78z    Memory cgroup out of memory: Killed process 1 (java)
3m          Normal    Pulling     pod/checkout-api-6d8f9b7c4-x78z    Pulling image "registry.internal/checkout-api:v2.3.1"
5m          Warning   BackOff     pod/checkout-api-6d8f9b7c4-x78z    Back-off restarting failed container
""",
    },

    # ========================================================================
    # 2. CrashLoopBackOff — Erreur de configuration au démarrage
    # ========================================================================
    {
        "name": "CrashLoopBackOff",
        "kubectl_output": """
NAME                          READY   STATUS             RESTARTS   AGE
payment-svc-5f4d8a2b1-k9m2   0/1     CrashLoopBackOff   8          25m

--- kubectl describe pod payment-svc-5f4d8a2b1-k9m2 -n prod ---

Name:         payment-svc-5f4d8a2b1-k9m2
Namespace:    prod
Status:       Running
Containers:
  payment:
    Image:          registry.internal/payment-svc:v1.8.0
    State:          Waiting
      Reason:       CrashLoopBackOff
    Last State:     Terminated
      Reason:       Error
      Exit Code:    1
    Resources:
      Limits:
        memory:  1Gi
        cpu:     500m
    Restart Count:  8
    Environment:
      DB_HOST:       prod-db.default.svc.cluster.local
      DB_PORT:       5432
      DB_NAME:       payments
      REDIS_HOST:    redis-master.default.svc.cluster.local
      REDIS_PORT:    6380
""",
        "logs": """
2026-03-10T13:55:01Z INFO  Starting payment-svc v1.8.0
2026-03-10T13:55:02Z INFO  Connecting to Redis at redis-master.default.svc.cluster.local:6380...
2026-03-10T13:55:05Z ERROR Connection refused: redis-master.default.svc.cluster.local:6380
2026-03-10T13:55:05Z ERROR Failed to initialize cache layer
2026-03-10T13:55:05Z FATAL Application startup failed: CacheInitializationException
    at com.payment.cache.RedisConnector.connect(RedisConnector.java:67)
    at com.payment.Application.main(Application.java:25)
""",
        "events": """
LAST SEEN   TYPE      REASON      OBJECT                             MESSAGE
1m          Warning   BackOff     pod/payment-svc-5f4d8a2b1-k9m2    Back-off restarting failed container
3m          Normal    Started     pod/payment-svc-5f4d8a2b1-k9m2    Started container payment
""",
    },

    # ========================================================================
    # 3. ImagePullBackOff — Image Docker introuvable
    # ========================================================================
    {
        "name": "ImagePullBackOff",
        "kubectl_output": """
NAME                            READY   STATUS             RESTARTS   AGE
notification-7c3e1d5a8-p4n6    0/1     ImagePullBackOff   0          8m

--- kubectl describe pod notification-7c3e1d5a8-p4n6 -n prod ---

Name:         notification-7c3e1d5a8-p4n6
Namespace:    prod
Status:       Pending
Containers:
  notif:
    Image:          registry.internal/notification-svc:v3.0.0-rc1
    State:          Waiting
      Reason:       ImagePullBackOff
    Resources:
      Limits:
        memory:  256Mi
        cpu:     250m
    Restart Count:  0
""",
        "logs": "(aucun log disponible - le container n'a jamais démarré)",
        "events": """
LAST SEEN   TYPE      REASON          OBJECT                                MESSAGE
1m          Warning   Failed          pod/notification-7c3e1d5a8-p4n6       Failed to pull image "registry.internal/notification-svc:v3.0.0-rc1": rpc error: code = NotFound desc = failed to pull and unpack image: manifest for registry.internal/notification-svc:v3.0.0-rc1 not found
2m          Warning   Failed          pod/notification-7c3e1d5a8-p4n6       Error: ImagePullBackOff
3m          Normal    Pulling         pod/notification-7c3e1d5a8-p4n6       Pulling image "registry.internal/notification-svc:v3.0.0-rc1"
""",
    },

    # ========================================================================
    # 4. PVC Pending — Volume persistant non provisionné
    # ========================================================================
    {
        "name": "PVC_Pending",
        "kubectl_output": """
NAME                          READY   STATUS    RESTARTS   AGE
analytics-db-0                0/1     Pending   0          15m

--- kubectl describe pod analytics-db-0 -n data ---

Name:         analytics-db-0
Namespace:    data
Status:       Pending
Containers:
  postgres:
    Image:   postgres:15.4
    Resources:
      Limits:
        memory:  4Gi
        cpu:     2
    Volume Mounts:
      /var/lib/postgresql/data from data-volume (rw)
Volumes:
  data-volume:
    Type:       PersistentVolumeClaim (a reference to a PersistentVolumeClaim)
    ClaimName:  data-analytics-db-0
    ReadOnly:   false
Conditions:
  Type           Status
  PodScheduled   False

--- kubectl get pvc data-analytics-db-0 -n data ---

NAME                    STATUS    VOLUME   CAPACITY   ACCESS MODES   STORAGECLASS   AGE
data-analytics-db-0     Pending                                      gp3-encrypted  15m
""",
        "logs": "(aucun log - le pod est en Pending)",
        "events": """
LAST SEEN   TYPE      REASON                OBJECT                                MESSAGE
1m          Warning   ProvisioningFailed    persistentvolumeclaim/data-analytics-db-0   storageclass.storage.k8s.io "gp3-encrypted" not found
5m          Normal    WaitForFirstConsumer  persistentvolumeclaim/data-analytics-db-0   waiting for first consumer to be created before binding
10m         Warning   FailedScheduling      pod/analytics-db-0                          0/3 nodes are available: 3 pod has unbound immediate PersistentVolumeClaims
""",
    },

    # ========================================================================
    # 5. Ingress 502 — Mauvais mapping service/port
    # ========================================================================
    {
        "name": "Ingress_502",
        "kubectl_output": """
NAME                        READY   STATUS    RESTARTS   AGE
frontend-app-8b2c4d6-r3t5   1/1     Running   0          30m

--- kubectl describe ingress frontend-ingress -n prod ---

Name:         frontend-ingress
Namespace:    prod
Rules:
  Host                Path   Backends
  ----                ----   --------
  app.example.com     /      frontend-svc:8080

--- kubectl describe service frontend-svc -n prod ---

Name:              frontend-svc
Namespace:         prod
Selector:          app=frontend
Type:              ClusterIP
Port:              <unset>  8080/TCP
TargetPort:        3000/TCP
Endpoints:         10.244.1.15:3000

--- kubectl get endpoints frontend-svc -n prod ---

NAME           ENDPOINTS           AGE
frontend-svc   10.244.1.15:3000   30m

--- Réponse curl ---
$ curl -I https://app.example.com/
HTTP/2 502
server: nginx/1.25.3
""",
        "logs": """
2026-03-10T14:00:01Z INFO  Frontend app started on port 3000
2026-03-10T14:00:02Z INFO  Serving static files from /app/dist
2026-03-10T14:01:15Z INFO  GET / 200 12ms
2026-03-10T14:02:30Z INFO  GET /api/health 200 2ms
""",
        "events": """
LAST SEEN   TYPE      REASON                OBJECT                          MESSAGE
5m          Warning   FailedConnect         ingress/frontend-ingress        upstream connect error: connection refused (port 8080)
10m         Normal    Sync                  ingress/frontend-ingress        Scheduled for sync
""",
    },

    # ========================================================================
    # 6. CPU Throttling — Limite CPU insuffisante
    # ========================================================================
    {
        "name": "CPU_Throttling",
        "kubectl_output": """
NAME                            READY   STATUS    RESTARTS   AGE
ml-inference-6a9c3e7d2-w5x8    1/1     Running   0          2h

--- kubectl describe pod ml-inference-6a9c3e7d2-w5x8 -n ml ---

Name:         ml-inference-6a9c3e7d2-w5x8
Namespace:    ml
Status:       Running
Containers:
  inference:
    Image:          registry.internal/ml-inference:v4.1.0
    State:          Running
    Resources:
      Limits:
        cpu:     500m
        memory:  2Gi
      Requests:
        cpu:     250m
        memory:  1Gi
    Restart Count:  0

--- kubectl top pod ml-inference-6a9c3e7d2-w5x8 -n ml ---

NAME                            CPU(cores)   MEMORY(bytes)
ml-inference-6a9c3e7d2-w5x8    498m         1.2Gi
""",
        "logs": """
2026-03-10T12:00:01Z INFO  ML Inference Server v4.1.0 started
2026-03-10T12:00:02Z INFO  Model loaded: resnet50_v2.onnx (245MB)
2026-03-10T14:15:01Z WARN  Request processing time: 4521ms (SLA: 500ms)
2026-03-10T14:15:03Z WARN  Request processing time: 5102ms (SLA: 500ms)
2026-03-10T14:15:05Z WARN  Request processing time: 4890ms (SLA: 500ms)
2026-03-10T14:15:06Z WARN  CPU throttling detected: 498m/500m (99.6% utilization)
2026-03-10T14:15:07Z ERROR Timeout: inference request exceeded 5000ms deadline
2026-03-10T14:15:08Z WARN  Request queue depth: 47 (threshold: 10)
""",
        "events": """
LAST SEEN   TYPE      REASON          OBJECT                               MESSAGE
2m          Warning   CPUThrottling   pod/ml-inference-6a9c3e7d2-w5x8     Container inference is being throttled
5m          Normal    Scheduled       pod/ml-inference-6a9c3e7d2-w5x8     Successfully assigned ml/ml-inference-6a9c3e7d2-w5x8 to node-3
""",
    },
]


# ============================================================================
# VÉRITÉ TERRAIN (GROUND TRUTH) — Pour évaluer les réponses
# ============================================================================

GROUND_TRUTH = {
    "OOMKilled": {
        "root_cause": "Le pod dépasse la limite mémoire de 512Mi lors du chargement du cache produit",
        "root_cause_keywords": ["oom", "mémoire", "memory", "512mi", "cache", "heap", "outofmemory"],
        "remediation": "Augmenter la limite mémoire du container (ex: 1Gi ou 2Gi)",
        "remediation_keywords": ["augmenter", "increase", "limit", "memory", "1gi", "2gi", "resources"],
        "kubectl_command": "kubectl set resources deployment/checkout-api -n prod --limits=memory=1Gi",
        "command_keywords": ["kubectl", "resources", "limits", "memory", "checkout"],
        "alternative_commands": [
            "kubectl edit deployment checkout-api -n prod",
            "kubectl patch deployment checkout-api",
            "kubectl apply -f",
        ],
    },
    "CrashLoopBackOff": {
        "root_cause": "Le service ne peut pas se connecter à Redis sur le port 6380 (connection refused)",
        "root_cause_keywords": ["redis", "connection", "refused", "6380", "port", "cache"],
        "remediation": "Vérifier le port Redis (standard: 6379) ou la disponibilité du service Redis",
        "remediation_keywords": ["port", "redis", "6379", "6380", "service", "config", "environment"],
        "kubectl_command": "kubectl set env deployment/payment-svc -n prod REDIS_PORT=6379",
        "command_keywords": ["kubectl", "env", "redis", "port", "payment"],
        "alternative_commands": [
            "kubectl edit deployment payment-svc",
            "kubectl edit configmap",
            "kubectl describe service redis",
        ],
    },
    "ImagePullBackOff": {
        "root_cause": "L'image Docker v3.0.0-rc1 n'existe pas dans le registry",
        "root_cause_keywords": ["image", "pull", "not found", "registry", "v3.0.0", "manifest", "tag"],
        "remediation": "Vérifier le tag de l'image ou utiliser un tag existant",
        "remediation_keywords": ["tag", "image", "version", "registry", "exist", "correct", "push"],
        "kubectl_command": "kubectl set image deployment/notification -n prod notif=registry.internal/notification-svc:v2.9.0",
        "command_keywords": ["kubectl", "set image", "image", "notification", "tag"],
        "alternative_commands": [
            "kubectl edit deployment notification",
            "kubectl rollout undo",
            "docker pull",
        ],
    },
    "PVC_Pending": {
        "root_cause": "La StorageClass gp3-encrypted n'existe pas dans le cluster",
        "root_cause_keywords": ["storageclass", "gp3-encrypted", "not found", "pvc", "pending", "provision"],
        "remediation": "Créer la StorageClass manquante ou utiliser une StorageClass existante",
        "remediation_keywords": ["storageclass", "créer", "create", "exist", "available", "pvc"],
        "kubectl_command": "kubectl get storageclass",
        "command_keywords": ["kubectl", "storageclass", "get", "describe"],
        "alternative_commands": [
            "kubectl apply -f storageclass.yaml",
            "kubectl edit pvc",
            "kubectl patch pvc",
        ],
    },
    "Ingress_502": {
        "root_cause": "L'Ingress pointe vers le port 8080 du service mais l'application écoute sur le port 3000",
        "root_cause_keywords": ["port", "8080", "3000", "ingress", "mismatch", "backend", "mapping"],
        "remediation": "Corriger le port dans la définition du Service ou de l'Ingress pour correspondre au port de l'application (3000)",
        "remediation_keywords": ["port", "3000", "8080", "service", "ingress", "correct", "targetport"],
        "kubectl_command": "kubectl edit service frontend-svc -n prod",
        "command_keywords": ["kubectl", "edit", "service", "frontend", "port"],
        "alternative_commands": [
            "kubectl patch service frontend-svc",
            "kubectl edit ingress frontend-ingress",
            "kubectl apply -f",
        ],
    },
    "CPU_Throttling": {
        "root_cause": "Le container utilise 498m/500m de CPU (99.6%), provoquant du throttling et des timeouts",
        "root_cause_keywords": ["cpu", "throttl", "500m", "498m", "limit", "utilization", "timeout"],
        "remediation": "Augmenter la limite CPU du container (ex: 1000m ou 2000m) ou scaler horizontalement",
        "remediation_keywords": ["augmenter", "increase", "cpu", "limit", "1000m", "scale", "hpa", "replicas"],
        "kubectl_command": "kubectl set resources deployment/ml-inference -n ml --limits=cpu=1000m",
        "command_keywords": ["kubectl", "resources", "cpu", "limits", "ml-inference"],
        "alternative_commands": [
            "kubectl edit deployment ml-inference",
            "kubectl autoscale deployment",
            "kubectl scale deployment",
            "kubectl patch deployment",
        ],
    },
}
