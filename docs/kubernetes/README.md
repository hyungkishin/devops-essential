# Kubernetes 운영 기초

Kubernetes에서는 원하는 상태를 선언하고, 실제 상태가 그 선언으로 수렴하는지 관찰한다. Pod가 `Running`인지 확인한 뒤에는 Ready 상태, 서비스 연결, 사용자 요청 성공까지 확인해야 한다.

이 단원은 Linux 프로세스와 네트워크 요청 흐름을 설명할 수 있는 학습자를 대상으로 한다. 공식 문서에 근거한 개념과 저장소의 로컬 실습을 구분한다. 운영 클러스터의 CNI, CSI, 인증, 클라우드 연동은 환경마다 다르므로 실습 성공을 운영 설정 검증으로 해석하지 않는다.

## 학습 순서

| 순서 | 자료 | 끝나면 설명할 수 있는 것 |
|---|---|---|
| 1 | [아키텍처와 워크로드](architecture-and-workloads.md) | YAML 적용 이후 Pod가 만들어지는 과정과 워크로드 선택 |
| 2 | [네트워크와 서비스 발견](networking-and-discovery.md) | DNS, Service, EndpointSlice, 외부 진입 경로 |
| 3 | [리소스와 헬스체크](resources-and-probes.md) | Pending, CPU throttling, OOM, probe 실패의 차이 |
| 4 | [저장소와 설정](storage-and-configuration.md) | Pod 교체와 데이터 수명, 설정 반영 시점 |
| 5 | [보안과 접근 제어](security-and-access.md) | 인증, RBAC, Secret, 컨테이너 권한의 경계 |
| 6 | [장애 진단과 배포](troubleshooting-and-rollouts.md) | 증거 수집, 실패 배포 확인, 롤백 범위 |
| 7 | [격리된 kind 실습](../../labs/kubernetes/README.md) | 정상 요청 확인, selector 장애, 이미지 배포 실패 재현과 복구 |

## 타협할 수 없는 확인 습관

1. kubeconfig, context, namespace, API 서버를 확인한 뒤 명령을 실행한다.
2. 변경 전 대상 리소스와 현재 image, replicas, revision을 기록한다.
3. `get`의 상태와 `describe`의 Events, 해당 시점의 로그를 연결한다.
4. `apply` 성공 후 rollout과 실제 요청을 별도로 검증한다.
5. 원인이 불명확한 재시작이나 삭제로 증거를 없애지 않는다.
6. 롤백할 때 이미지뿐 아니라 설정 호환성과 데이터 변경도 확인한다.
7. Secret과 kubeconfig를 터미널 기록이나 저장소에 남기지 않는다.

실습 명령은 전용 kubeconfig를 명시하는 `k` 함수로 제공한다. 일반 문서에서도 이 함수를 사용하며, 준비 방법은 [실습 README](../../labs/kubernetes/README.md)에 있다. 이 함수의 `exec` 예시는 실습 서비스에만 실행한다.

## 학습 완료 기준

- YAML의 `spec`과 `status`가 다를 때 어떤 컨트롤러와 이벤트를 볼지 설명한다.
- Pod 정상, Service 실패 상황에서 label, selector, port, EndpointSlice를 대조한다.
- readiness와 liveness를 뒤바꾸면 어떤 장애가 생기는지 설명한다.
- CPU 사용률만 보고 requests와 limits를 정하지 않는다.
- PVC 삭제, namespace 삭제, 노드 drain의 데이터·가용성 영향을 설명한다.
- 이미지 배포 실패를 재현하고, 정상 revision으로 복구한 뒤 HTTP 응답을 확인한다.

기본 구조의 근거는 [Kubernetes components](https://kubernetes.io/docs/concepts/overview/components/)와 [Kubernetes objects](https://kubernetes.io/docs/concepts/overview/working-with-objects/)에서 확인할 수 있다.
