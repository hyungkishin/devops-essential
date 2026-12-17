# 증거를 보존하며 장애 진단과 배포 확인

장애를 관찰한 context, namespace, 리소스, 시각을 먼저 고정한다. 같은 이름의 Pod가 교체될 수 있으므로 Pod 이름뿐 아니라 UID와 시작 시각, image도 함께 확인한다.

## 첫 번째 조사

실습 클러스터에서 다음 명령으로 배포 상태와 경고 이벤트를 읽는다.

```bash
source labs/kubernetes/common.sh
require_lab
k get deployment demo-api
k get pods -l app=demo-api -o wide
k get events --field-selector type=Warning --sort-by=.metadata.creationTimestamp
k describe deployment demo-api
k rollout history deployment/demo-api
```

그다음 문제가 있는 Pod 하나를 선택한다. `POD_NAME`은 출력에서 확인한 실제 Pod 이름으로 바꾼다. 예제의 변수명 그대로 실행하면 대상이 없어 실패한다.

```bash
k describe pod POD_NAME
k logs POD_NAME -c web --since=10m --timestamps --tail=200
k logs POD_NAME -c web --previous --timestamps --tail=200
k get pod POD_NAME -o jsonpath='{.metadata.uid}{" "}{.status.startTime}{"\n"}'
```

`--previous`는 해당 Pod에서 이전에 종료된 컨테이너 인스턴스 로그를 찾는다. 삭제된 다른 Pod의 로그를 복구하는 명령은 아니다. 이벤트와 컨테이너 로그의 보존 기간도 환경마다 다르므로 중앙 로그와 메트릭 보관 정책을 마련한다. [Pod 디버깅](https://kubernetes.io/docs/tasks/debug/debug-application/debug-running-pod/), [로깅 구조](https://kubernetes.io/docs/concepts/cluster-administration/logging/) 참고.

## 상태별 다음 증거

| 증상 | 먼저 읽을 증거 | 가설 | 피할 즉시 조치 |
|---|---|---|---|
| Pending, node 미지정 | `FailedScheduling` 이벤트 | requests, taint, affinity, PVC 조건 | 무조건 replicas 증가 |
| ContainerCreating | Pod 이벤트 | 볼륨, 네트워크 구성, runtime | 증거 없이 노드 재부팅 |
| ErrImagePull / ImagePullBackOff | image와 pull 이벤트 | tag, registry, 권한, DNS, 제한 | pull Secret 내용을 로그로 출력 |
| CrashLoopBackOff | 현재·이전 로그, 종료 reason/code | 설정 오류, 프로세스 종료, OOM, probe | 원인 없이 재시작 반복 |
| Running, Ready 아님 | probe 이벤트와 앱 로그 | 포트·경로 오류, 초기화·의존성 | liveness와 readiness를 모두 제거 |
| OOMKilled | limit, 메모리 추세, 노드 상태 | 메모리 한도·사용량 문제 | 근거 없이 limit 무제한 |
| Service 연결 실패 | selector, port, EndpointSlice | backend 불일치 또는 경로 문제 | 모든 DNS Pod 재시작 |
| Node NotReady | node condition, kubelet·runtime·노드 지표 | 노드/연결/자원 장애 | 곧바로 강제 삭제·drain |

CrashLoopBackOff는 재시도 대기 상태를 보여주며 원인 이름은 아니다. 종료 코드, 마지막 로그, 직전 변경을 연결해서 원인을 좁힌다. 이미지 pull 실패도 tag 오타와 registry 네트워크 장애를 같은 원인으로 취급하지 않는다.

## 배포 성공의 조건

Deployment의 Pod template이 바뀌면 새 ReplicaSet을 이용해 rollout한다. `maxSurge`는 추가로 만들 수 있는 수, `maxUnavailable`은 허용할 unavailable 수를 제어한다. 여유 자원과 정상 기동 시간이 부족하면 rollout이 멈출 수 있다. [Deployment](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) 참고.

이 실습은 replica 2, maxSurge 1, maxUnavailable 0을 사용한다. 잘못된 이미지의 새 Pod가 기동하지 못해도 기존 정상 Pod를 유지하는 상황을 관찰하기 위한 설정이다. 이 값이 모든 앱의 무중단을 보장하지는 않는다. 연결 종료, readiness, 데이터 호환성, 노드 장애가 별도로 영향을 준다.

배포 검증은 다음 순서로 진행한다.

1. 원하는 image와 설정이 API 객체에 반영되었는지 확인한다.
2. 제한 시간을 둔 `rollout status`로 준비 상태 수렴을 확인한다.
3. Service를 거치는 실제 요청의 응답 코드와 내용을 확인한다.
4. 오류율·지연·재시작·하위 의존성의 부하를 관찰한다.

실습의 `verify.sh`는 1개의 HTTP 경로를 확인한다. 전체 사용자 기능, 지속 부하, 인증, 장애 조치 검증은 포함하지 않는다.

## 설정 배포 도구와 원본 관리

Helm의 chart는 템플릿과 기본 설정을 묶은 패키지이며, values는 환경별 입력이다. 렌더링은 둘을 조합해 Kubernetes manifest를 만드는 과정이다. release는 클러스터에 설치한 chart의 인스턴스다. `helm template`로 YAML을 만들었다고 release가 설치되거나 애플리케이션이 검증되는 것은 아니다. chart 재사용은 편리하지만 템플릿 분기와 values 우선순위가 늘면 최종 설정을 읽기 어려워지므로 렌더링 결과를 검토한다. [Helm template guide](https://helm.sh/docs/chart_template_guide/), [release 정의](https://helm.sh/docs/glossary/#release), [helm template](https://helm.sh/docs/helm/helm_template/) 참고.

Kustomize는 공통 manifest인 base에 환경별 overlay와 patch를 조합한다. `kubectl kustomize`는 결과를 렌더링하고, `kubectl apply -k`는 이를 적용한다. 원래 YAML 형태를 유지하면서 차이를 관리할 수 있지만 patch가 겹치면 최종 값을 추적하는 비용이 생긴다. 렌더링 기능 자체가 Helm release 이력이나 지속적인 자동 동기화를 제공하는 것은 아니다. [Kustomize 공식 안내](https://kubernetes.io/docs/tasks/manage-kubernetes-objects/kustomization/)를 참고하고, 동작과 옵션은 설치된 `helm version` 및 `kubectl version --client`의 버전에 맞춰 확인한다.

GitOps에서는 버전 관리된 원본의 원하는 상태와 클러스터 상태를 controller가 계속 대조한다. 자동 복구 정책에 따라 긴급 `kubectl patch`가 다음 reconciliation에서 다시 덮일 수 있다. 변경 전 해당 리소스를 관리하는 원본과 controller를 확인하고, 승인된 긴급 변경 이후에는 원본도 일치시킨다. 원본 추적과 재현성이 좋아지는 대신 수동 조치와 자동 동기화가 충돌하지 않도록 소유권과 복구 절차를 정해야 한다. [OpenGitOps 원칙](https://opengitops.dev/) 참고.

## 롤백 범위

`rollout undo`는 이전 Pod template revision으로 되돌리는 명령이다. 삭제된 데이터, 외부 API 동작, DB 스키마 변경, 같은 이름의 ConfigMap 내용까지 자동 복구하지 않는다. 배포 전에 이전 버전의 설정·데이터 호환성과 복구 기준을 정한다.

실습의 `drill-rollout.sh`는 정상 revision을 기록하고 없는 이미지 tag를 설정한다. 이미지 오류와 rollout 실패를 관찰한 뒤 기록한 revision으로 되돌린다. 마지막으로 Service HTTP 응답을 다시 확인한다. `progressDeadlineSeconds` 초과 자체가 자동 롤백을 수행하는 기능은 아니다.

[Deployment rollback](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#rolling-back-a-deployment)을 읽고, 이미지 배포 외의 상태를 함께 복구해야 하는 경우를 구분한다.

## 노드 유지보수

cordon은 새 Pod의 일반 스케줄링을 막고, drain은 대상 노드의 워크로드를 퇴거시키는 작업을 포함한다. 운영에서 drain 전에 남은 노드 용량, PDB, DaemonSet, local/emptyDir 데이터, 단일 replica, 스토리지 재연결을 확인한다. [안전한 drain](https://kubernetes.io/docs/tasks/administer-cluster/safely-drain-node/) 참고.

PDB 때문에 drain이 지연된다고 즉시 우회 옵션을 추가하지 않는다. 가용성을 유지할 replica와 공간이 있는지 먼저 확인한다. `--force`, `--delete-emptydir-data`, eviction 우회는 보호 조건과 데이터 수명을 바꾸므로 영향 검토가 필요한 명령이다. 단일 노드 실습에서는 drain을 수행하지 않는다.

## 진단 기록 양식

```text
관찰 시각 및 시간대:
대상 context / namespace / workload:
사용자 증상과 영향 범위:
관찰한 사실:
현재 가설:
가설을 구분할 다음 증거:
선택한 완화 조치와 되돌리는 방법:
조치 후 실제 요청 및 지표:
남은 미확인 범위:
```

가상 예: “Pod 2개 Ready, Service selector가 app=missing, EndpointSlice 주소 없음”은 관찰이다. “배포 중 label 변경이 원인”은 변경 이력을 확인하기 전까지 가설이다. selector 복구 후 응답이 돌아온 사실과 잘못된 변경을 만든 근본 원인은 구분해 기록한다.
