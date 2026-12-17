# DNS, TCP, TLS, HTTP

이름 조회 성공, TCP 연결 성공, TLS 검증 성공, HTTP 성공은 각각 다른 사건이다. 다음 단계가 실패해도 앞 단계의 결과는 유효한 증거로 남는다.

## DNS 응답과 캐시

클라이언트는 보통 재귀 리졸버에 질의한다. 리졸버는 캐시를 사용하거나 권한 있는 서버를 찾아 응답을 구한다. A는 IPv4, AAAA는 IPv6, CNAME은 별칭, TXT는 텍스트 레코드다. TTL은 캐시 유지와 관계가 있으므로 DNS 변경이 모든 클라이언트에 동시에 보인다고 가정하지 않는다. [DNS 개념](https://www.rfc-editor.org/rfc/rfc1034.html)

```bash
dig example.com A +time=2 +tries=1
dig example.com AAAA +time=2 +tries=1
dig example.com A +tcp +time=2 +tries=1
getent ahosts example.com
```

`dig`에서 `status`, `ANSWER`, `SERVER`, `Query time`, TTL을 함께 읽는다. `getent`는 Linux의 시스템 이름 해석 설정을 사용하므로 DNS만 직접 조회하는 `dig`와 결과가 다를 수 있다. `/etc/hosts`, NSS, 컨테이너의 DNS 설정, 애플리케이션 자체 캐시가 차이의 후보가 된다. [getent](https://man7.org/linux/man-pages/man1/getent.1.html)

| 결과 | 확인된 사실 | 다음 확인 |
|---|---|---|
| `NOERROR`와 A 응답 | 해당 리졸버가 주소를 반환했다 | 실제 애플리케이션이 같은 주소를 쓰는지 |
| `NOERROR`, ANSWER 0 | 요청한 타입의 답이 없을 수 있다 | CNAME 체인, 권한 응답, 질의 타입 |
| `NXDOMAIN` | 이름이 없다는 DNS 응답이다 | 오타, 검색 도메인, 존 설정, 부정 캐시 |
| `SERVFAIL` | 리졸버가 처리를 완료하지 못했다 | 상위 질의, DNSSEC, 리졸버 상태 |
| 타임아웃 | 제한 시간 안에 응답을 받지 못했다 | 리졸버 주소, UDP/TCP 경로, 방화벽 |

전통적 DNS는 UDP와 TCP 53을 모두 사용한다. 큰 응답이나 잘린 응답 처리를 위해 TCP가 필요할 수 있다. DoT와 DoH처럼 다른 전송을 쓰는 환경도 있으므로 “DNS는 UDP 53만 허용하면 된다”는 규칙을 만들지 않는다. [DNS over TCP](https://www.rfc-editor.org/rfc/rfc7766.html)

## TCP 연결과 상태

TCP는 신뢰성 있는 바이트 스트림을 제공한다. SYN, SYN-ACK, ACK를 통한 연결 수립과 시퀀스 번호, 확인 응답, 재전송을 이해하면 어느 쪽에서 멈췄는지 판단하는 데 도움이 된다. TCP가 메시지 경계를 보존한다고 가정하면 안 된다. [TCP 사양](https://www.rfc-editor.org/rfc/rfc9293.html)

```bash
ss -lnt
ss -nt state established
ss -nt state syn-sent
ss -nti
```

| 상태 | 해석 | 주의점 |
|---|---|---|
| `LISTEN` | 신규 연결을 받을 소켓이 있다 | 애플리케이션이 요청을 정상 처리한다는 증거는 아니다 |
| `SYN-SENT` | 연결 요청 후 응답을 기다린다 | 패킷 손실, 필터링, 상대 부재 등 여러 후보가 있다 |
| `ESTAB` | 연결이 수립됐다 | 서버 처리 지연과 응답 내용은 별도 확인한다 |
| `CLOSE-WAIT` | 상대의 종료를 받았고 로컬 종료를 기다린다 | 지속 증가하면 애플리케이션의 소켓 해제를 조사한다 |
| `TIME-WAIT` | 종료된 연결의 잔여 패킷을 처리할 기간이다 | 개수만 보고 장애나 튜닝 필요를 단정하지 않는다 |

`ss` 큐의 의미는 LISTEN 소켓과 연결 소켓에서 다르다. LISTEN의 큐 정보와 연결 상태의 미처리 데이터량을 같은 단위의 지표로 비교하지 않는다. `ss -i`의 재전송 정보도 양 끝의 지표와 같은 시간대에 대조한다. [ss 매뉴얼](https://man7.org/linux/man-pages/man8/ss.8.html)

서버는 연결 요청을 대기시키는 큐와 애플리케이션이 받아들인 연결을 처리하는 자원을 사용한다. backlog, 작업자 수, 파일 디스크립터 한도는 서로 다른 제한이다. 큐가 길다는 이유만으로 backlog를 늘리면 대기 시간이 더 길어질 수 있다. [listen](https://man7.org/linux/man-pages/man2/listen.2.html)

## TLS 인증과 SNI

TLS는 통신 내용을 보호하고 인증서를 통해 상대를 검증한다. 인증서의 유효기간, 신뢰 체인, 접속 이름과 SAN의 일치를 각각 확인한다. 서버 인증이 성공해도 사용자 권한 검사가 성공한 것은 아니다. [TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446.html), [서비스 신원 검증](https://www.rfc-editor.org/rfc/rfc9525.html)

SNI는 클라이언트가 TLS 연결 때 요청한 서버 이름을 전달하는 기능이다. 하나의 주소에서 여러 인증서를 서비스할 때 서버 선택에 사용될 수 있다. IP로 직접 접속하면 이름 기반 접속과 다른 인증서나 라우팅 결과를 볼 수 있다. [SNI](https://www.rfc-editor.org/rfc/rfc6066.html)

```bash
openssl s_client -connect example.com:443 -servername example.com \
  -verify_hostname example.com -verify_return_error -brief </dev/null
```

연결이 멈추면 Ctrl-C로 종료한다. 이 명령은 운영체제에 따라 별도 실행 시간 제한 도구와 함께 사용한다. 신뢰 저장소와 옵션 지원은 설치된 OpenSSL을 확인한다. `-verify_return_error` 없이 화면에 인증서가 나왔다는 사실만으로 검증 성공을 보고하지 않는다. [OpenSSL s_client](https://docs.openssl.org/3.0/man1/openssl-s_client/)

인증서 오류를 `curl -k`로 숨기면 원래 검증해야 할 조건이 사라진다. 원인을 조사할 때 신뢰할 CA 설정, 체인, 이름, 시간을 고친다. [curl 인증서 검증](https://curl.se/docs/sslcerts.html)

## HTTP 응답과 프록시

HTTP 상태 코드는 응답을 생성한 서버나 중간 프록시의 처리 결과다. 401은 인증, 403은 접근 거부, 404는 대상 없음, 429는 요청 제한을 조사하는 출발점이다. 502와 504는 게이트웨이의 상위 연결이나 응답을, 503은 일시적 처리 불가를 조사한다. 실제 의미는 해당 서비스의 계약과 응답 주체까지 확인한다. [HTTP 의미](https://www.rfc-editor.org/rfc/rfc9110.html), [429](https://www.rfc-editor.org/rfc/rfc6585.html)

```bash
curl --connect-timeout 2 --max-time 5 -sS -o /dev/null \
  -w 'status=%{http_code} dns=%{time_namelookup} connect=%{time_connect} tls=%{time_appconnect} first_byte=%{time_starttransfer} total=%{time_total}\n' \
  https://example.com/
```

시간 값은 요청 시작점부터 잰 누적값이다. 예를 들어 TLS 시간과 TCP 연결 시간의 차이는 TLS 구간을 살펴보는 단서다. 재사용 연결, 리다이렉트, 프록시, 병렬 연결 시도는 해석에 영향을 준다. 단 한 번의 요청으로 p95나 p99를 알 수 없다. [curl 시간 변수](https://curl.se/docs/manpage.html)

HTTP keep-alive는 연결 재사용과 관련되고 TCP keepalive는 유휴 연결의 생존 확인과 관련된다. 둘 다 애플리케이션 요청의 전체 마감시간을 대신하지 않는다. idle timeout은 데이터가 없는 시간을, 전체 deadline은 작업에 허용한 총 시간을 제한한다. 사용하는 클라이언트와 프록시의 정의를 확인해야 한다.

## 확인문제

1. `dig`는 성공하지만 애플리케이션은 이름을 찾지 못한다. 비교할 설정을 세 가지 적어 보자.
2. TCP 연결은 성공했는데 인증서 이름이 일치하지 않는다. 방화벽을 열면 해결되는가?
3. HTTP 503을 받았다. 서버까지 연결되지 않았다고 말할 수 있는가?

<details>
<summary>답안 기준</summary>

1. 같은 네임스페이스의 리졸버와 검색 도메인, NSS 또는 hosts, 애플리케이션 DNS 캐시와 질의 타입을 비교한다.
2. 인증서와 요청 이름 또는 TLS 종단 구성을 조사한다. TCP 경로 개방은 이름 불일치를 해결하지 않는다.
3. 응답을 만든 HTTP 주체까지 통신했다. 프록시가 응답했는지 애플리케이션이 응답했는지는 로그와 헤더로 더 확인한다.

</details>
