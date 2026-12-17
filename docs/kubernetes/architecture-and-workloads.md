# 선언한 상태가 실행 중인 Pod가 되기까지

Kubernetes API에 리소스를 저장하는 일과 애플리케이션이 정상 동작하는 일은 서로 다른 단계다. `kubectl apply`가 성공해도 이미지 다운로드, 스케줄링, 초기화, 헬스체크 중 실패할 수 있다.

## 제어 루프

`spec`은 원하는 상태이고 `status`는 관찰한 상태다. 컨트롤러는 둘의 차이를 계속 확인하고 필요한 변경을 수행한다. 이 반복을 reconciliation이라고 한다. 따라서 수동으로 Pod를 지워도 Deployment의 replicas가 그대로면 대체 Pod가 생성된다.

```mermaid
flowchart LR
  A[kubectl apply] --> B[API server]
  B --> C[(etcd)]
  B --> D[Deployment controller]
  D --> E[ReplicaSet controller]
  E --> F[Pod 객체]
  F --> G[Scheduler가 노드 선택]
  G --> H[kubelet]
  H --> I[컨테이너 실행 및 상태 보고]
```

이 그림의 화살표는 논리적 작업 흐름이다. 각 구성요소는 API server를 통해 객체를 읽고 변경하며, 그림 전체가 한 번에 성공하는 트랜잭션은 아니다. [컨트롤러 설명](https://kubernetes.io/docs/concepts/architecture/controller/)을 참고한다.

## 구성요소별 책임

| 구성요소 | 맡는 일 | 장애 시 구분할 증거 |
|---|---|---|
| API server | 인증·인가·검증을 거쳐 API 요청 처리 | API 연결 실패, 인증 오류, admission 거부 |
| etcd | 클러스터 API 데이터 저장 | control plane의 저장 지연, quorum, 백업 상태 |
| Scheduler | 아직 배치되지 않은 Pod의 노드 선택 | `FailedScheduling`, 자원·affinity·taint 조건 |
| Controller manager | 복제 수 등 선언 상태를 맞추는 컨트롤러 실행 | 원하는 수와 실제 수의 차이, ownerReferences |
| kubelet | 노드에서 Pod 명세를 실행하고 상태 보고 | Node 상태, probe, 볼륨·이미지·런타임 오류 |
| Container runtime | CRI를 통해 컨테이너 실행 | 이미지 pull, container create/start 오류 |
| CNI 플러그인 | Pod 네트워크 구성 | 주소 할당, Pod 간 경로, 정책 구현 여부 |
| CSI 드라이버 | 스토리지 연결·마운트 등 연동 | attach/mount 오류, 볼륨 topology |

CRI는 컨테이너 런타임 인터페이스, CNI는 네트워크 구성 인터페이스, CSI는 스토리지 인터페이스다. 구성요소와 실제 설치 제품을 구분해야 로그를 찾을 위치를 정할 수 있다. [구성요소](https://kubernetes.io/docs/concepts/overview/components/), [네트워크 플러그인](https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/network-plugins/), [CSI](https://kubernetes.io/docs/concepts/storage/volumes/#csi) 참고.

## 워크로드 선택

| 리소스 | 사용할 상황 | 따로 해결할 문제 |
|---|---|---|
| Pod | 컨테이너 실행 단위, 짧은 진단 | 직접 만든 Pod의 노드 장애 복구·복제 관리 |
| Deployment | 교체 가능한 API 서버 등의 복제·배포 | 공유 상태, 세션, 외부 저장소 |
| ReplicaSet | 일정 수의 Pod 유지 | 보통 Deployment가 관리하므로 직접 수정하지 않음 |
| StatefulSet | 안정적인 Pod 식별자와 저장소 연결 필요 | DB 복제, quorum, 백업, 장애 조치 |
| DaemonSet | 대상 노드마다 필요한 에이전트 | 노드 선택 조건, 자원 비용 |
| Job | 종료해야 성공하는 배치 | 중복 실행에 대한 멱등성, 실패·기한 정책 |
| CronJob | 일정에 따라 Job 생성 | 시간대, 중복·누락 대응, 실행 겹침 |

StatefulSet의 이름과 PVC 연결이 안정적이어도 데이터베이스 복구가 자동 완성되지는 않는다. 애플리케이션이 요구하는 합의와 복제를 별도로 설계한다. CronJob의 `concurrencyPolicy`도 외부 시스템에서의 정확히 한 번 실행을 보장하지 않으므로 작업 자체를 멱등하게 만든다. [StatefulSet](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/), [CronJob](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/) 참고.

## 객체를 읽는 순서

실습 클러스터를 생성한 뒤 다음 명령을 실행한다.

```bash
source labs/kubernetes/common.sh
require_lab
k get deployment demo-api
k get replicasets -l app=demo-api
k get pods -l app=demo-api -o wide
k get deployment demo-api -o jsonpath='{.spec.replicas}{" desired / "}{.status.readyReplicas}{" ready\n"}'
k explain deployment.spec.strategy
```

Deployment가 2개를 원하고 Ready가 1개라면 차이를 발견한 것이다. 원인은 아직 모른다. Ready가 아닌 Pod의 `describe`, Events, 컨테이너 상태를 확인해야 이미지 오류인지 스케줄링 문제인지 구분할 수 있다.

`kubectl get all`은 모든 종류의 리소스를 보여주지 않는다. ConfigMap, Secret, PVC, NetworkPolicy 등을 확인하려면 종류를 직접 지정한다. `kubectl api-resources`는 서버가 제공하는 종류를 확인하는 명령이다.

## 확인 문제

1. Deployment가 관리하는 Pod 하나를 삭제하면 replicas 설정은 어떻게 되는가?
2. Pending Pod에 노드 이름이 없다. 첫 번째로 어떤 이벤트를 확인하는가?
3. 매일 한 번 실행하는 작업에서 CronJob 설정만으로 중복 지급을 막을 수 있는가?

<details>
<summary>판단 기준</summary>

1. replicas는 그대로이며 ReplicaSet이 부족한 Pod를 생성한다.
2. `FailedScheduling`과 자원·노드 제약을 확인한다. Pending이라는 단어만으로 CPU 부족이라고 결론내리지 않는다.
3. 막을 수 없다. 작업 식별자와 저장소의 원자적 제약 등으로 멱등성을 보장해야 한다.

</details>
