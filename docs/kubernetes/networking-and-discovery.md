# Pod에서 서비스까지 연결 확인

서비스 연결 실패는 DNS, Service 설정, 준비된 backend, 실제 네트워크 경로를 나누어 확인한다. Pod가 Ready여도 Service의 selector가 틀리면 요청이 전달되지 않는다.

## 요청 경로

```mermaid
flowchart LR
  C[호출 Pod] --> D[클러스터 DNS 조회]
  D --> S[Service 이름과 ClusterIP]
  S --> E[준비된 EndpointSlice backend]
  E --> P[대상 Pod의 listen port]
```

EndpointSlice는 Service가 연결할 backend 주소와 상태를 담는 API 객체다. 패킷이 EndpointSlice라는 프로세스를 통과하는 것은 아니다. kube-proxy 또는 대체 데이터 경로 구현이 이 정보를 이용한다. 어떤 구현인지는 클러스터에서 확인해야 한다. [Service](https://kubernetes.io/docs/concepts/services-networking/service/), [EndpointSlice](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/) 참고.

같은 namespace에서는 `demo-api`, 다른 namespace에서는 `demo-api.devops-lab`처럼 조회할 수 있다. 전체 이름은 클러스터 DNS 도메인에 의존한다. 흔히 보는 `cluster.local`을 모든 환경의 고정값으로 가정하지 않는다. Pod의 `/etc/resolv.conf`에서 search와 nameserver를 확인한다. [Pod와 Service의 DNS](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/) 참고.

## 주소와 포트의 구분

| 설정 | 의미 | 흔한 실패 |
|---|---|---|
| `containerPort` | 컨테이너가 사용하는 포트를 명세에 표현 | 선언만 하고 앱은 다른 포트에서 listen |
| Service `port` | 클라이언트가 Service에 연결하는 포트 | 호출 URL에 backend 포트를 잘못 사용 |
| Service `targetPort` | backend Pod로 보낼 포트 또는 포트 이름 | 이름 오타, 실제 listen 포트 불일치 |
| Service `selector` | backend Pod를 찾는 label 조건 | 배포 label과 다름 |
| EndpointSlice 조건 | backend의 준비 상태 등 | Pod Running만 보고 Ready 실패를 놓침 |

`containerPort`를 적는다고 애플리케이션이 포트를 열지는 않는다. 프로세스의 listen 주소가 `127.0.0.1`에만 묶이면 다른 Pod에서 Pod IP로 접근하지 못할 수 있다.

## 외부 진입 경로

ClusterIP는 클러스터 내부 Service 주소다. NodePort는 노드의 포트를 통해 노출하며, LoadBalancer는 해당 환경의 로드밸런서 구현과 연동한다. 로컬 클러스터에서 LoadBalancer 객체만 만들면 외부 주소가 생길 것이라고 기대하지 않는다.

Ingress는 HTTP 계열 라우팅 규칙을 표현하며 실제 처리는 Ingress controller가 한다. Gateway API는 Gateway와 Route 등의 리소스로 인프라 운영자와 애플리케이션 운영자의 역할을 나눌 수 있다. Gateway API도 CRD와 이를 구현하는 controller가 필요하다. 선택할 때 설치된 controller, TLS 종료 위치, 지원 기능, 업그레이드 책임을 먼저 확인한다. [Ingress](https://kubernetes.io/docs/concepts/services-networking/ingress/), [Gateway API](https://kubernetes.io/docs/concepts/services-networking/gateway/) 참고.

`kubectl port-forward`가 성공해도 외부 DNS, LoadBalancer, Ingress, Service 데이터 경로 전체가 검증된 것은 아니다. API를 이용한 터널로 Pod 연결을 확인하는 보조 수단으로 쓴다.

## NetworkPolicy

NetworkPolicy는 선택된 Pod에 대해 허용할 L3/L4 통신을 표현한다. 이를 집행하는 네트워크 플러그인이 필요하며, YAML 생성 성공만으로 차단 여부를 판단할 수 없다. 정책을 적용한 뒤 허용과 차단 양쪽 요청을 실행해야 한다.

여러 정책의 허용 규칙은 합쳐진다. 일반적인 Pod 간 통신에서 송신 측 egress와 수신 측 ingress가 모두 허용되어야 한다. default deny를 도입할 때는 DNS 등 필요한 통신도 명시해야 한다. 정책 변경 전 호출 경로를 정리하지 않으면 정상 업무 통신까지 막을 수 있다. [NetworkPolicy](https://kubernetes.io/docs/concepts/services-networking/network-policies/) 참고.

## 증상을 좁히는 명령

전용 실습 클러스터에서 실행한다. `exec`는 컨테이너 안에서 프로세스를 실행하므로 일반 운영 환경에서는 권한과 영향을 확인한다.

```bash
source labs/kubernetes/common.sh
require_lab
k get pods -l app=demo-api --show-labels
k get service demo-api -o yaml
k get endpointslices -l kubernetes.io/service-name=demo-api -o yaml
k exec deployment/demo-api -c web -- cat /etc/resolv.conf
k exec deployment/demo-api -c web -- nslookup demo-api
k exec deployment/demo-api -c web -- wget -q -T 5 -O - http://demo-api:8080/
```

| 관찰 | 다음 확인 | 아직 단정할 수 없는 것 |
|---|---|---|
| DNS 조회 실패 | 이름·namespace·DNS Pod·DNS 접근 정책 | 애플리케이션 장애 |
| DNS 성공, backend 주소 없음 | selector와 label, Ready 조건 | CNI 고장 |
| backend 존재, 연결 timeout | targetPort, listen, 정책, CNI 경로 | 서버 프로세스 종료 |
| 연결 성공, HTTP 5xx | 응답 주체와 앱·proxy 로그 | 네트워크 전체 정상 |

실습의 [selector 장애](../../labs/kubernetes/README.md)는 Pod 상태를 유지하면서 Service backend만 사라지는 상황을 만든다.

## 확인 문제

Service DNS가 정상이고 Pod도 Ready인데 EndpointSlice에 주소가 없다면 먼저 무엇을 비교할까? selector와 label을 비교하고, Service가 selector 없는 형태로 설계된 것인지 확인한다. 이 단계에서 CoreDNS나 모든 Pod를 재시작할 근거는 없다.
