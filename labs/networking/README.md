# 로컬 네트워크 실습

HTTP 오류, TCP 연결 거절, 응답 시간 초과, DNS의 NXDOMAIN, TLS 검증 실패를 서로 구분한다. 서버는 `127.0.0.1`의 임시 포트만 사용하며 외부 서버에 요청하지 않는다.

## 준비와 자동 검증

Python 3.9 이상이 필요하다. TLS 검증에는 `openssl` 실행 파일도 필요하다. 추가 Python 패키지는 없다. 저장소 루트에서 실행한다.

```bash
python3 labs/networking/verify.py
```

출력의 각 `ok`는 해당 시나리오의 실제 소켓 통신과 기대 결과 검사가 성공했다는 뜻이다. OpenSSL이 없으면 TLS 시나리오는 `skipped`로 표시된다. 그 상태를 TLS 검증 완료로 기록하지 않는다.

| 시나리오 | 생성하는 상황 | 확인하는 경계 |
|---|---|---|
| HTTP 200 | 정상 본문 반환 | 상태 코드와 본문 수신 |
| HTTP 503 | 서버가 실패 응답 생성 | HTTP 실패와 연결 실패의 차이 |
| 응답 시간 초과 | 연결 뒤 응답을 Event로 대기 | TCP 성공 이후에도 읽기가 실패할 수 있음 |
| 연결 거절 | 임시 소켓을 닫은 직후 같은 포트로 연결 | 연결 수립 이전 실패 |
| DNS NXDOMAIN | 로컬 UDP fixture가 RCODE 3 반환 | DNS 오류 응답과 무응답의 차이 |
| TLS 신뢰 성공 | 임시 인증서를 해당 클라이언트만 신뢰 | 신뢰 체인과 이름이 맞는 연결 |
| TLS 응답 분할 | 상태 줄과 본문을 나누어 전송 | 한 번의 수신을 완전한 HTTP 응답으로 가정하지 않음 |
| TLS 이름 실패 | 신뢰한 인증서에 다른 이름으로 접속 | 체인 신뢰와 이름 검증의 차이 |
| TLS 신뢰 실패 | 빈 신뢰 저장소로 연결 | 신뢰되지 않은 인증서 거절 |

실습은 IPv4 loopback을 사용한다. 실제 DNS 재귀, 캐시, 패킷 손실, NAT, 프록시, 공인 인증서 체인, Kubernetes 네트워크 정책은 검증하지 않는다. DNS fixture는 단일 A 질문에 NXDOMAIN을 돌려주는 교육용 응답기이며 운영 DNS 서버가 아니다.

연결 거절 검사는 닫은 포트를 다른 프로세스가 즉시 재사용하면 실패할 수 있다. 이 경우 실패를 성공으로 취급하지 않고 충돌을 확인한 뒤 다시 실행한다.

## 직접 관찰

첫 터미널에서 서버를 시작한다. 기본 수명은 120초이며 Ctrl-C로 먼저 종료할 수 있다.

```bash
python3 labs/networking/fixture.py --seconds 120
```

출력된 HTTP 포트와 DNS 포트를 아래 변수에 각각 넣는다. 포트 숫자는 매번 달라진다.

```bash
LAB_HTTP_PORT=출력된_HTTP_포트
LAB_DNS_PORT=출력된_DNS_포트
curl --connect-timeout 1 --max-time 2 -i "http://127.0.0.1:${LAB_HTTP_PORT}/ok"
curl --connect-timeout 1 --max-time 2 -i "http://127.0.0.1:${LAB_HTTP_PORT}/unavailable"
curl --connect-timeout 1 --max-time 1 -i "http://127.0.0.1:${LAB_HTTP_PORT}/slow"
dig @127.0.0.1 -p "$LAB_DNS_PORT" missing.lab.invalid A +time=1 +tries=1
```

`/slow`는 최대 3초 뒤에 응답하므로 1초 제한을 둔 클라이언트는 먼저 포기한다. 이 시간은 오류 구분을 위한 실습 설정이며 실제 서비스의 성능 기준이 아니다. `dig`가 없어도 자동 검증은 Python UDP 소켓으로 DNS 응답을 검사한다.

다음으로 `--fail`을 붙여 `/unavailable`을 요청하고 종료 코드를 비교한다.

```bash
curl --fail --connect-timeout 1 --max-time 2 -sS \
  "http://127.0.0.1:${LAB_HTTP_PORT}/unavailable"
printf 'curl exit=%s\n' "$?"
```

서버 종료 후 같은 HTTP 포트로 다시 요청한다. HTTP 상태 코드가 왔는지, 아예 연결이 거절됐는지 비교해 적는다. 다른 프로세스가 포트를 재사용했다면 해당 결과를 이 실습 서버의 응답으로 보지 않는다.

## 정리와 구현

자동 검증은 서버 소켓과 스레드를 종료하고, TLS 키와 인증서를 임시 디렉터리와 함께 지운다. 수동 서버도 수명 종료나 Ctrl-C 이후 정리된다. 강제 종료한 경우 실행 프로세스가 남아 있는지 별도로 확인한다.

구현은 [fixture.py](fixture.py)와 [verify.py](verify.py)에 있다. Python 서버는 학습용이며 공개 서비스로 배포하지 않는다. [Python http.server](https://docs.python.org/3/library/http.server.html), [Python ssl](https://docs.python.org/3/library/ssl.html)
