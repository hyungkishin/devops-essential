# 패킷의 이동

목적지 이름을 찾은 뒤에도 요청은 라우팅, 전송 연결, 암호화, 애플리케이션 처리를 통과해야 한다. 어느 단계까지 성공했는지 확인하면 조사 범위를 줄일 수 있다.

아래 경로는 HTTP/1.1 또는 HTTP/2를 TLS 위에서 사용하는 학습 모델이다. HTTP/3는 QUIC과 UDP를 사용하므로 TCP 상태로 진단하지 않는다. 프록시가 연결을 종료하는 위치에 따라 연결이 여러 개 생긴다. [HTTP 구조](https://www.rfc-editor.org/rfc/rfc9110.html), [HTTP/3](https://www.rfc-editor.org/rfc/rfc9114.html)

```mermaid
flowchart LR
    Client[클라이언트] --> Resolver[이름 조회]
    Resolver --> Route[라우트 선택]
    Route --> TCP[TCP 연결]
    TCP --> TLS[TLS 인증과 암호화]
    TLS --> Proxy[프록시 또는 로드밸런서]
    Proxy --> App[애플리케이션]
    App --> Dependency[하위 서비스]
```

## 계층별로 보는 대상

| 계층 | 데이터와 역할 | 관찰 도구 | 성공해도 아직 모르는 것 |
|---|---|---|---|
| 링크 | 같은 링크에서 프레임 전달, MAC 주소 | `ip link`, `ip neigh` | 다른 네트워크까지 도달하는지 |
| 인터넷 | IP 주소, 라우팅, ICMP 오류 | `ip address`, `ip route` | 서비스가 포트를 열었는지 |
| 전송 | TCP 연결 또는 UDP 데이터그램 | `ss`, `nc` | TLS 인증이나 HTTP 요청이 성공하는지 |
| 애플리케이션 | DNS, TLS, HTTP 등 프로토콜 | `dig`, `openssl`, `curl` | 사용자의 전체 업무가 완료됐는지 |

ARP는 IPv4의 같은 링크 이웃을 찾고 IPv6는 Neighbor Discovery를 사용한다. 원격 서버의 MAC 주소를 모든 라우터 너머로 전달하는 구조가 아니다. 각 홉에서 링크 헤더가 바뀐다. [ARP](https://www.rfc-editor.org/rfc/rfc826.html), [IPv6 Neighbor Discovery](https://www.rfc-editor.org/rfc/rfc4861.html)

## CIDR와 서브넷

CIDR의 `/24`는 앞의 24비트가 네트워크 접두사라는 뜻이다. IPv4 `192.0.2.0/24`에는 256개 주소가 들어간다. 그중 호스트에 할당할 수 있는 수는 네트워크 유형과 플랫폼 예약 정책을 따르므로 항상 254개라고 가정하지 않는다. 이 문서의 주소는 문서용 범위다. [CIDR](https://www.rfc-editor.org/rfc/rfc4632.html), [문서용 IPv4](https://www.rfc-editor.org/rfc/rfc5737.html)

종이에 계산한 뒤 Python 표준 라이브러리로 비교할 수 있다.

```bash
python3 - <<'PY'
import ipaddress
network = ipaddress.ip_network('192.0.2.0/24')
print(network.num_addresses)
print(ipaddress.ip_address('192.0.2.42') in network)
print(ipaddress.ip_address('198.51.100.42') in network)
PY
```

예상 출력은 `256`, `True`, `False`다. 주소가 같은 서브넷에 속한다는 계산만으로 연결을 보장할 수는 없다. 실제 인터페이스 설정, 경로, 방화벽도 확인한다.

## 라우트와 응답 경로

라우팅은 가장 구체적으로 일치하는 접두사를 우선한다. 정책 라우팅이 있으면 출발지, 마크, 별도 테이블 등이 선택에 관여한다. `ip route get`은 커널의 경로 선택 결과를 읽고 패킷을 직접 보내지는 않는다. [ip-route 매뉴얼](https://man7.org/linux/man-pages/man8/ip-route.8.html)

```bash
ip -brief address
ip route show
ip rule show
ip route get 192.0.2.42
```

출력의 `via`, `dev`, `src`를 읽는다. `via`는 다음 홉, `dev`는 인터페이스, `src`는 선택된 출발지 주소다. 연결이 나가는 경로와 응답이 돌아오는 경로가 다르면 상태 추적 장비나 방화벽에서 문제가 생길 수 있다. 양쪽 끝에서 같은 연결을 관찰해야 방향을 구분할 수 있다.

`127.0.0.1`은 현재 네트워크 네임스페이스의 loopback이다. 컨테이너 안의 `127.0.0.1`로 호스트의 모든 서비스를 볼 수 없다. `0.0.0.0` 바인딩은 그 네임스페이스의 모든 IPv4 인터페이스에서 듣겠다는 의미다. 공개 범위는 포트 게시, 라우팅, 방화벽까지 함께 결정한다. [network namespaces](https://man7.org/linux/man-pages/man7/network_namespaces.7.html), [ip(7)](https://man7.org/linux/man-pages/man7/ip.7.html)

## NAT와 상태 추적

NAT는 패킷의 주소를 바꾸며 NAPT는 포트도 변환한다. SNAT는 출발지, DNAT는 목적지를 바꾸는 경우를 말한다. 여러 내부 연결이 하나의 외부 주소를 공유할 때 장비가 변환 상태를 유지한다. [전통적 NAT](https://www.rfc-editor.org/rfc/rfc3022.html)

예를 들어 내부 클라이언트의 연결과 외부 서버가 보는 연결은 출발지 주소나 포트가 다를 수 있다. 이때 서버 로그의 주소 하나로 원래 클라이언트를 단정하지 않는다. 프록시를 거친 HTTP 헤더도 신뢰할 프록시 경계가 설정돼 있어야 해석할 수 있다.

상태 기반 방화벽은 연결 상태와 정책을 함께 사용한다. “외부로 나갈 수 있다”는 사실로 모든 응답과 다른 방향의 신규 연결이 허용된다고 단정하지 않는다. 제품별 상태 처리, 만료, 규칙 우선순위를 확인한다.

## MTU와 크기에 따른 실패

MTU는 링크에서 전달 가능한 패킷 크기의 한계다. 터널 헤더가 추가되면 내부 패킷에 사용할 수 있는 크기가 줄 수 있다. 작은 요청은 성공하고 큰 응답은 멈추는 현상은 MTU 또는 Path MTU Discovery 문제의 단서다. 애플리케이션 버퍼와 프록시 제한도 같은 증상을 만들 수 있다. [IPv6 Path MTU Discovery](https://www.rfc-editor.org/rfc/rfc8201.html)

```bash
ip link show
tracepath -n 192.0.2.42
```

문서용 주소에는 실제 서비스가 없으므로 두 번째 명령은 허가된 실습 목적지로 바꿔 사용한다. ICMP가 차단되거나 경로 장비가 응답하지 않으면 경로 도구의 출력이 비어 있을 수 있다. 빈 출력만으로 해당 홉을 장애 원인으로 확정하지 않는다.

## 확인문제

1. `/24`에 주소가 256개 있다는 사실과 호스트에 256개를 할당할 수 있다는 주장은 왜 다른가?
2. 컨테이너에서 `127.0.0.1:8080` 접속이 실패했다. 호스트 서비스 장애라고 결론 내리기 전에 무엇을 확인해야 하는가?
3. 작은 응답은 성공하고 큰 응답은 실패한다. MTU 가설을 다른 가설과 구분할 증거를 두 가지 적어 보자.

<details>
<summary>답안 기준</summary>

1. 주소 집합 크기는 산술 결과이고 할당 가능 수는 프로토콜과 플랫폼 예약 정책의 영향을 받는다.
2. 현재 네트워크 네임스페이스, 서비스 바인딩 주소, 포트 게시, 실제 목적지를 확인한다.
3. 크기를 바꾼 재현 결과와 경로 MTU 관찰을 모은다. TCP 재전송과 ICMP 오류, 프록시 응답 코드 및 제한 설정도 대조한다.

</details>
