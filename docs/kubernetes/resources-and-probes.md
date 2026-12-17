# 리소스 예산과 헬스체크

requests는 스케줄링에 필요한 자원 요구량을 표현하고 limits는 실행 중 자원 사용을 제한한다. CPU 제한과 메모리 제한은 실패 양상이 다르므로 같은 방식으로 해석하지 않는다.

## requests와 limits

| 항목 | 읽는 법 | 운영 판단 |
|---|---|---|
| `cpu: 250m` | CPU 0.25개에 해당하는 양 | CPU 점유 시간과 지연을 함께 관찰 |
| `memory: 256Mi` | 256 × 2²⁰ bytes | 프로세스 전체 메모리, 런타임·버퍼 포함 |
| CPU request | 노드 배치 판단과 CPU 자원 배분에 사용 | 너무 크면 배치 밀도 감소, 너무 작으면 경쟁 시 불리 |
| CPU limit | CPU 사용 시간 제한 | throttling으로 응답 지연 가능 |
| Memory request | 스케줄링 자원 계산에 사용 | 실제 사용량과 차이가 크면 노드 압박 가능 |
| Memory limit | 메모리 사용 한도 | OOM 종료 가능, 단순 CPU throttling과 다름 |

노드 CPU가 남아 보여도 Pod의 CPU limit 때문에 지연될 수 있다. 반대로 Pending이라고 CPU가 항상 부족한 것은 아니다. 메모리, taint, affinity, PVC topology 등의 조건이 배치를 막을 수 있다. [리소스 관리](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/) 참고.

값은 부하 조건을 정해 측정한 뒤 결정한다. 정상·최대 예상 요청량, 요청 크기, 동시 요청, 처리 지연, CPU throttling, 메모리 최고점, 재시작을 함께 기록한다. 예제 YAML의 수치는 작은 정적 HTTP 응답 실습을 위한 설정이며 운영 권장값이 아니다.

## QoS와 노드 압박

Pod는 자원 설정에 따라 Guaranteed, Burstable, BestEffort 등의 QoS class를 갖는다. 이 분류는 노드 압박 시 퇴거 판단 등에 사용되지만 어떤 Pod도 장애로부터 면제하지 않는다. QoS만 보고 생존 순서를 단정하지 말고 priority, request 초과 사용, 압박 자원과 이벤트를 함께 읽는다. [Pod QoS](https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/) 참고.

메모리 종료를 조사할 때는 컨테이너의 `lastState.terminated.reason`, 종료 코드, 노드 이벤트, 같은 시점의 메모리를 확인한다. exit code 137만으로 메모리 limit 초과라고 단정하지 않는다. SIGKILL을 받은 다른 상황도 있을 수 있다.

## probe의 책임

| Probe | 답하려는 질문 | 반복 실패 시 영향 | 설계 주의 |
|---|---|---|---|
| startup | 초기화를 끝냈는가 | 재시작 정책에 따른 재시작 | 가장 느린 정상 기동을 수용하는 시간 예산 |
| readiness | 지금 요청을 받을 수 있는가 | 일반 Service 트래픽의 준비된 backend에서 제외 | 짧은 외부 장애에 모든 Pod가 동시에 빠질 위험 |
| liveness | 재시작으로 회복할 수 있는 상태인가 | 컨테이너 재시작 | DB 장애를 모두 liveness 실패로 만들면 재시작 폭증 |

startup probe가 성공하기 전에는 liveness와 readiness probe가 실행되지 않는다. 실패 횟수, 주기, timeout을 함께 읽어 실제 탐지 시간을 판단한다. readiness 실패는 컨테이너를 직접 재시작하는 신호가 아니다. [Probe 정의](https://kubernetes.io/docs/concepts/workloads/pods/probes/) 참고.

가상 사례로, 애플리케이션 초기화가 40초 걸리고 liveness가 너무 일찍 실패하면 시작 도중 계속 재시작할 수 있다. 먼저 기동 로그로 초기화 시간을 확인하고 startup probe의 예산을 정한다. 지연만 늘려 영구적인 설정 오류까지 숨기지 않는다.

## HPA와 용량

HPA는 관측한 지표를 이용해 replica 수를 조정한다. CPU 사용률 목표는 request를 기준으로 계산하므로 request가 바뀌면 같은 CPU 사용량에서도 판단이 달라진다. resource metrics 경로에는 보통 Metrics Server가 필요하며, custom/external metrics에는 해당 adapter가 필요하다. `kubectl top` 실패를 애플리케이션 CPU 0으로 해석하지 않는다. [HPA](https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/) 참고.

HPA가 Pod 수를 늘려도 노드에 자리가 없으면 Pending이 된다. 노드 자동 확장, 스케줄링 제약, 서비스의 DB 커넥션 상한을 함께 검토한다. 무제한 replica 증가는 하위 시스템을 과부하에 빠뜨릴 수 있다.

실습에는 Metrics Server와 HPA를 설치하지 않는다. replica 변경과 실제 autoscaling은 구분해서 학습한다.

## 가용성 예산

PDB는 Eviction API를 존중하는 작업에서 자발적 중단을 제한한다. 노드 고장 같은 비자발적 장애를 막지는 못하며, 직접 Pod나 Deployment를 삭제하는 작업도 막지 못한다. Deployment rollout의 가용성은 `maxUnavailable`, `maxSurge` 등 별도 설정을 함께 본다. [Disruptions와 PDB](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/) 참고.

노드 하나에 replica가 몰려 있으면 replica 수만 늘려도 노드 장애를 견디기 어렵다. topology spread와 anti-affinity를 고려하되, 엄격한 제약 때문에 가용 노드에 배치하지 못하는 비용도 확인한다.

## 확인 명령과 문제

```bash
source labs/kubernetes/common.sh
require_lab
k get pods -l app=demo-api -o jsonpath='{range .items[*]}{.metadata.name}{" "}{.status.qosClass}{"\n"}{end}'
k get deployment demo-api -o yaml
k explain deployment.spec.template.spec.containers.resources
k get events --field-selector type=Warning --sort-by=.metadata.creationTimestamp
```

1. 메모리 limit을 두 배로 올리기 전에 어떤 근거가 필요한가? 종료 원인, 사용 추세, 누수 가능성, 노드 여유와 목표 부하가 필요하다.
2. readiness가 실패하고 restart count가 그대로면 모순인가? 아니다. readiness는 요청 수신 가능성을 알리는 신호다.
3. HPA가 replica를 늘렸지만 Pending이면 다음으로 무엇을 보는가? Pod 스케줄링 이벤트와 노드의 allocatable·requests, 배치 제약을 확인한다.
