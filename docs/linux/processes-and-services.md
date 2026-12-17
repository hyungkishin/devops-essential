# 프로세스와 서비스

프로세스 존재, 서비스 관리자 상태, 사용자 요청 성공을 따로 확인한다. PID가 있고 `active`라고 표시되어도 요청을 처리하지 못할 수 있다.

## 프로세스 상태와 부모

프로세스는 실행 중인 프로그램의 주소 공간과 자원을 갖는다. PID는 프로세스 식별자이고 PPID는 부모 식별자다. 스레드는 같은 프로세스의 주소 공간을 공유하며 별도 실행 흐름을 가진다.

```bash
ps -eo pid,ppid,stat,pcpu,pmem,comm --sort=-pcpu
ps -L -p PID -o pid,tid,stat,pcpu,comm
```

`PID`는 먼저 확인한 숫자로 바꾼다. `ps`의 상태 문자는 관찰 시점의 상태다. `R`은 실행 중이거나 실행 가능, `S`는 인터럽트 가능한 대기, `D`는 인터럽트 불가능한 대기, `Z`는 종료 후 부모가 상태를 회수하지 않은 좀비다. `D`는 흔히 I/O와 관련되지만 문자 하나로 원인을 확정하지 않는다. `ps %CPU`는 프로세스 수명 동안의 CPU 시간 비율이므로 짧은 구간 관찰에는 `pidstat`도 쓴다. [ps(1)](https://man7.org/linux/man-pages/man1/ps.1.html)

## TERM으로 종료할 기회 주기

`SIGTERM`은 프로세스가 처리할 수 있는 종료 요청이다. 애플리케이션은 신규 요청 수신을 멈추고 진행 중 작업을 마무리할 수 있다. `SIGKILL`은 처리하거나 무시할 수 없어 정리 코드 실행을 기대할 수 없다. 신호 전달 성공은 정상 종료 완료와 다르다. [signal(7)](https://man7.org/linux/man-pages/man7/signal.7.html)

```bash
ps -p PID -o pid,ppid,lstart,comm
kill -TERM PID
ps -p PID -o pid,stat,comm
```

서비스 관리자가 프로세스를 재시작할 수 있으므로 관리되는 서비스는 정식 stop 절차를 따른다. 여러 이름에 무차별 신호를 보내는 `pkill -f`는 원치 않는 프로세스까지 매칭할 수 있다. 실습에서는 직접 만든 자식 프로세스에만 신호를 보낸다.

## systemd의 서로 다른 상태

unit은 systemd가 관리하는 대상이다. `.service`는 서비스 프로세스, `.timer`는 시간 기반 실행, `.socket`은 소켓 활성화에 쓰인다. unit 파일과 drop-in이 최종 실행 조건에 영향을 준다.

| 확인할 질문 | 조회 명령 | 판단 경계 |
|---|---|---|
| 지금 어떤 상태인가 | `systemctl status demo-api --no-pager` | 애플리케이션 요청 성공은 별도 검사 |
| 기동 실패가 반복되는가 | `systemctl show demo-api -p NRestarts -p ExecMainStatus -p MainPID` | unit 유형·재시작 설정과 함께 해석 |
| 부팅 시 활성화되어 있는가 | `systemctl is-enabled demo-api` | enabled와 active는 다른 상태 |
| 어떤 설정을 읽는가 | `systemctl cat demo-api` | 디스크 설정과 manager가 읽은 설정이 다를 수 있음 |
| 실패한 unit이 있는가 | `systemctl --failed --no-pager` | 의존 관계와 로그도 확인 |

`daemon-reload`는 unit 정의를 다시 읽는다. `reload`는 서비스가 지원하는 설정 재적용 동작이고, `restart`는 중지 후 시작이다. 의미가 다르므로 서로 대체하지 않는다. 설정을 바꾸기 전에 `systemctl cat`과 서비스 문서로 reload 지원 여부를 확인한다. [systemctl 문서](https://www.freedesktop.org/software/systemd/man/latest/systemctl.html)

## 로그를 같은 시간대로 연결

```bash
date -u +%FT%TZ
journalctl -u demo-api --since '-10 min' --utc --no-pager
journalctl -u demo-api -b --no-pager -n 100
journalctl -k -b --no-pager -n 100
```

첫 명령은 관찰 시각, 두 번째는 최근 서비스 로그, 세 번째는 현재 부팅의 서비스 로그, 마지막은 현재 부팅의 커널 로그다. 로그 시각과 실제 장애 시각을 맞춘다. journal 저장 방식과 권한에 따라 이전 부팅 로그가 없거나 일부만 보일 수 있다. [journalctl 문서](https://www.freedesktop.org/software/systemd/man/latest/journalctl.html)

로그 한 줄의 `connection refused`는 해당 시점의 연결 실패 증거다. 이를 곧바로 프로세스 종료로 단정하지 않는다. 같은 시각의 리슨 포트, PID, 재시작 기록을 추가로 비교한다. 복사할 때 인증 헤더, 연결 문자열, 요청 본문을 제거한다.

## 서비스가 기동 직후 종료되는 경우

다음은 교육용 진단 순서다. 실제 서비스에 변경 명령을 자동 적용하지 않는다.

1. `systemctl status`로 종료 코드, 재시작 반복, Main PID를 확인한다.
2. 해당 기동 구간의 journal에서 최초 오류를 읽는다.
3. unit의 `User`, `WorkingDirectory`, `ExecStart`, 환경 파일 경로를 확인한다.
4. 해당 계정의 파일 접근 권한과 작업 디렉터리를 확인한다.
5. `ss -lntp`로 포트 충돌을 확인한다.
6. 설정 검증 기능이 있으면 해당 서비스 문서의 검증 명령을 실행한다.
7. 변경 범위와 원복 방법을 정한 뒤 한 원인 후보만 수정한다.

정상 SSH 셸에서 실행되는 명령도 서비스에서는 실패할 수 있다. 실행 계정, PATH, 환경변수, 작업 디렉터리, 자원 한도가 서로 다르기 때문이다. 서비스를 재시작할 때마다 증상이 사라져도 원인이 확인된 것은 아니다.

## 확인 문제

1. `enabled`, `active`, HTTP 200은 각각 무엇을 증명하는가?
2. 좀비 프로세스에 `kill -9`를 보내면 해결되는가?
3. unit 파일을 수정한 뒤 `daemon-reload`만 하면 새 프로세스가 시작되는가?

<details>
<summary>해설</summary>

1. 활성화 연결 상태, systemd의 unit 실행 상태, 특정 요청에 대한 응답이다. 서로 대체할 수 없다.
2. 이미 종료된 프로세스다. 부모가 종료 상태를 회수하지 않는 원인을 확인한다.
3. 아니다. 정의를 다시 읽는 작업이다. 재시작 필요 여부는 변경 항목과 서비스 동작으로 판단한다.

</details>
