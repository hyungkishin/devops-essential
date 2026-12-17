# 격리된 Kubernetes 장애 실습

이 실습은 로컬 kind 클러스터에 정적 HTTP 서비스를 띄우고 두 종류의 장애를 재현한다. Service selector 불일치와 없는 이미지 tag를 사용한 배포 실패를 관찰한 뒤 원래 상태로 복구한다.

## 준비 조건

Docker의 Linux 컨테이너 실행 환경, kind, kubectl, Bash, Python 3가 필요하다. 도구 설치는 자동 수행하지 않는다. [kind 설치 안내](https://kind.sigs.k8s.io/docs/user/quick-start/)와 [kubectl 설치 안내](https://kubernetes.io/docs/tasks/tools/)에서 운영체제에 맞는 바이너리와 checksum을 확인한다.

노드 이미지는 `create.sh`에 Kubernetes v1.36.4 tag와 digest로 고정되어 있다. kind v0.33.0의 [공식 release](https://github.com/kubernetes-sigs/kind/releases/tag/v0.33.0)에 기재된 이미지다. kubectl은 API server와의 [버전 호환 정책](https://kubernetes.io/releases/version-skew-policy/#kubectl)을 확인해 준비한다. 앱 이미지 `busybox:1.37.0`은 태그로 고정했으며 registry가 같은 태그를 교체할 가능성은 남아 있다.

이미지 다운로드에는 인터넷이 필요하다. Docker에 클러스터를 시작할 자원이 부족하거나 registry에 접근하지 못하면 생성이 실패할 수 있다. 이미 `devops-lab`이라는 kind 클러스터가 있으면 생성 스크립트는 중단한다.

## 격리 경계

| 항목 | 실습 설정 | 의미 |
|---|---|---|
| 클러스터 이름 | `devops-lab` | 다른 이름의 kind 클러스터를 대상으로 삼지 않음 |
| context | `kind-devops-lab` | 매 명령에서 명시 |
| namespace | `devops-lab` | 앱 리소스의 범위 |
| kubeconfig | 이 디렉터리의 `.lab/kubeconfig` | 기본 kubeconfig와 분리 |
| API endpoint | loopback | 외부 API 서버 거부 |
| 소유 확인 | `.lab/owner`의 node container ID | 같은 이름으로 교체된 컨테이너에 대한 조작 거부 |

`.lab`에는 자격 증명이 있으므로 Git에 추가하지 않는다. 생성된 클러스터의 관리자 권한은 이 로컬 실습 범위에만 사용한다. Docker 자체의 권한과 자원 사용은 호스트에 영향을 주므로 폐기 가능한 로컬 개발 환경에서 실행한다.

`common.sh`의 `require_lab`은 context, API 주소, node container ID와 kind label을 확인한다. `k` 함수는 모든 kubectl 호출에 전용 kubeconfig, context, namespace, 요청 제한 시간을 붙인다. 셸 세션의 기본 context를 바꾸지 않는다.

## 정상 상태 확인

저장소 루트에서 순서대로 실행한다. 동시에 둘 이상의 장애 스크립트를 실행하지 않는다.

```bash
bash labs/kubernetes/create.sh
bash labs/kubernetes/verify.sh
```

성공 기준은 Deployment rollout 완료, EndpointSlice backend 주소 존재, 클러스터 내부 Service 이름을 이용한 HTTP 응답 `devops-lab-ok`다. `verify.sh`의 PASS는 이 조건을 뜻하며 외부 LoadBalancer나 Ingress의 정상 여부는 포함하지 않는다.

명세를 읽으면서 다음 연결을 찾는다.

- [Deployment](manifests/deployment.yaml)의 Pod label과 [Service](manifests/service.yaml)의 selector.
- Service의 `targetPort: http`와 컨테이너 포트 이름 `http`.
- [ConfigMap](manifests/configmap.yaml)의 응답 파일과 `/www` 마운트.
- requests·limits, startup·readiness·liveness probe, 비루트 securityContext.

## Service selector 장애

실행 전 예상할 결과를 적는다. Pod의 Ready 상태, Service DNS 조회, EndpointSlice 주소가 각각 어떻게 될지 구분한다.

```bash
bash labs/kubernetes/drill-selector.sh
```

스크립트는 정상 응답을 확인한 뒤 Service selector를 존재하지 않는 label로 바꾼다. backend 주소가 사라진 상태와 제한 시간 내 HTTP 요청 실패를 확인하고 Pod label과 Service 정보를 출력한다. 이후 저장소의 Service 명세를 다시 적용하고 HTTP 응답을 검증한다.

이 실습에서 관찰할 사실은 “Ready Pod가 있어도 Service에 연결된 backend가 없을 수 있다”이다. 실패 상태를 직접 더 오래 살펴보려면 스크립트의 명령을 읽고 전용 클러스터에서 순서대로 실행한다. 실습 후에는 반드시 Service 명세를 복구한다.

## 이미지 배포 실패와 롤백

```bash
bash labs/kubernetes/drill-rollout.sh
```

스크립트는 정상 revision을 기록하고 존재하지 않는 이미지 tag를 설정한다. `ErrImagePull` 또는 `ImagePullBackOff`와 제한 시간 내 rollout 실패를 확인한다. 그런 다음 기록한 revision으로 `rollout undo`를 실행하고 정상 HTTP 응답을 재확인한다.

잘못된 이미지 pull에 대한 이벤트를 읽어 registry 접근 실패와 tag 부재를 구분한다. 오류 메시지는 환경에 따라 다를 수 있다. 실습은 image pull 오류라는 상태를 검사하며, 운영의 모든 registry 장애 원인을 재현하지 않는다.

두 장애 스크립트는 일반 종료·오류 시 복구를 시도한다. 강제 종료, 호스트 중단, API 서버 장애에서는 복구가 끝나지 않을 수 있다. 그런 경우 아래 명령으로 저장소의 정상 명세를 다시 적용한다.

```bash
source labs/kubernetes/common.sh
require_lab
k apply -f labs/kubernetes/manifests/configmap.yaml \
  -f labs/kubernetes/manifests/deployment.yaml \
  -f labs/kubernetes/manifests/service.yaml
bash labs/kubernetes/verify.sh
```

## 정리와 실패 시 처리

```bash
bash labs/kubernetes/cleanup.sh
```

정리 스크립트는 소유가 확인된 `devops-lab` 클러스터를 삭제하고 해당 kubeconfig와 owner 파일만 제거한다. 다른 Docker 컨테이너나 이미지를 일괄 삭제하지 않는다.

클러스터 생성 도중 실패하여 owner 파일이 없다면 정리 스크립트도 대상을 추측하지 않고 중단한다. `kind get clusters`와 Docker의 `devops-lab-control-plane` 컨테이너 정보를 읽어 이번 생성의 잔여물인지 확인한다. 확인한 전용 클러스터만 명시적으로 삭제하고 `.lab/kubeconfig`를 정리한 뒤 다시 생성한다. 소유를 확인할 수 없으면 삭제하지 않는다.

Docker의 기본 주소 풀이 소진되어 생성이 실패하면 기존 네트워크를 일괄 삭제하지 않는다. 기존 Docker 네트워크, 호스트·VPN 경로, Pod·Service CIDR과 겹치지 않는 대역을 확인한다. 이 저장소의 [검증 기록](../../VALIDATION.md)에서는 실습 전용 bridge와 `KIND_EXPERIMENTAL_DOCKER_NETWORK`로 우회했다. 이 변수는 kind의 실험적 기능으로 지원 안정성이 보장되지 않으며, 일반 실습의 필수 설정은 아니다. 근거는 [kind 알려진 문제](https://kind.sigs.k8s.io/docs/user/known-issues/)와 [v0.33.0 Docker provider 구현](https://github.com/kubernetes-sigs/kind/blob/v0.33.0/pkg/cluster/internal/providers/docker/provider.go)에 있다. 별도로 만든 네트워크는 cluster 정리 후 연결된 컨테이너가 없는지 확인하고 해당 네트워크만 정리한다.

## 검증 경계와 후속 과제

이 실습은 단일 노드에서 동작한다. NetworkPolicy 집행, HPA, CSI/PVC 복원, 외부 Ingress·Gateway, 멀티 노드 장애, 운영 부하와 데이터 복구는 검증하지 않는다. 각 항목은 구현체와 환경 조건을 정한 별도 실습이 필요하다.

완료 후 다음 내용을 기록한다.

1. 정상 상태에서 Ready replica 수와 HTTP 응답.
2. selector 장애 때 Pod와 EndpointSlice가 어떻게 달랐는지.
3. 이미지 오류의 reason과 rollout의 실패 결과.
4. 롤백 후 image와 응답이 정상으로 돌아온 증거.
5. 클러스터 정리 결과와 남은 자원.
