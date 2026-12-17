# 타협불가 Linux 명령어

이 목록의 명령은 장애 초기에 읽을 수 있어야 한다. 모든 옵션을 암기할 필요는 없지만, 명령을 선택한 이유와 출력으로 입증할 수 없는 사실을 설명해야 한다. 파일 쓰기, 신호 전송, 서비스 변경은 대상 확인 후 실행한다.

아래 경로와 서비스는 교육용이다. `app.log`, `settings.conf`, `demo-api.service`, `PID`는 실제로 확인한 대상으로 바꾼다. `PID`를 문자 그대로 실행하지 않는다. 예시는 GNU/Linux 기준이며, 패키지 열은 Debian 계열 이름이다. 다른 배포판에서는 패키지 이름을 확인한다.

## 위치, 파일, 권한

| 상황 | 명령 예시 | 읽을 값 | 주의점 | 도구/패키지 |
|---|---|---|---|---|
| 현재 위치 확인 | `pwd` | 절대 경로 | 삭제·복사 전 확인 | Bash/coreutils |
| 작업 위치 변경 | `cd ./work` | 현재 디렉터리 | 실패하면 후속 파일 작업을 중단하고 `pwd`로 재확인 | Bash builtin |
| 파일 속성 확인 | `ls -lah` | 유형, 권한, 소유자, 크기 | 숨김 파일도 표시, 이름에 민감정보 가능 | coreutils |
| 정확한 파일 메타데이터 | `stat settings.conf` | inode, 링크 수, mode, 변경 시각 | 파일 내용 변경과 메타데이터 변경 시각은 다름 | coreutils |
| 파일 유형 확인 | `file app.log` | 텍스트/바이너리, 인코딩 단서 | 확장자가 실제 형식을 보장하지 않음 | file |
| 작은 파일 읽기 | `cat /etc/os-release` | 배포판 식별 | 대용량 파일·비밀 파일 전체 출력 금지 | coreutils |
| 긴 로그 탐색 | `less app.log` | `/pattern`, `n`, `q` | 전체를 터미널에 덤프하지 않음 | less |
| 앞부분 확인 | `head -n 20 app.log` | 첫 20줄 | 시작 시점인지 헤더인지 확인 | coreutils |
| 끝부분 확인 | `tail -n 100 app.log` | 마지막 100줄 | `tail -F`는 파일 교체를 따라가며 계속 실행 | coreutils |
| 파일 찾기 | `find ./logs -type f -name '*.log'` | 범위 내 경로 | 처음부터 `/` 전체 탐색하지 않음 | findutils |
| 문자열 검색 | `grep -nF 'ERROR' app.log` | 일치 줄 번호 | `-F`는 고정 문자열, 종료 1은 미일치 | grep |
| 여러 파일 빠른 검색 | `rg -n 'timeout' ./logs` | 파일과 줄 번호 | 기본 ignore 규칙 때문에 누락 가능 | ripgrep |
| 행에서 필드 선택 | `awk '$3 >= 500 {print $2, $3}' access.log` | 조건을 만족한 필드 | 입력 형식 확인, 공백 포함 필드에 단순 분할 금지 | mawk/gawk |
| 범위 출력 | `sed -n '10,20p' app.log` | 10-20줄 | `-i`는 수정이므로 조회와 구분 | sed |
| 정렬 | `sort -n latency.txt` | 숫자 순서 | 텍스트 정렬과 숫자 정렬 차이 | coreutils |
| 중복 집계 | `sort status.txt \| uniq -c` | 값별 빈도 | `uniq`는 인접한 같은 줄만 묶음 | coreutils |
| 줄 수 계산 | `wc -l app.log` | 줄바꿈 개수 | 요청 수와 반드시 같지 않음 | coreutils |
| JSON 필드 추출 | `jq -r '.status' response.json` | status 필드 | 입력 schema 확인, 비밀 필드 전체 출력 금지 | jq |
| 출력과 파일 저장 | `printf 'ready\n' \| tee result.txt` | 화면 출력과 파일 | 기본은 덮어쓰기, 추가 저장은 `-a` | coreutils |
| 두 파일 비교 | `diff -u old.conf new.conf` | 추가·삭제 줄 | 종료 1은 차이 있음, 2 이상은 오류 | diffutils |
| 복사 | `cp -i settings.conf settings.conf.bak` | 사본 생성 | 기존 목적지 덮어쓰기 확인 | coreutils |
| 이름 변경 | `mv -i new.conf settings.conf` | 경로 변경 | 덮어쓰기와 다른 파일시스템 이동 영향 | coreutils |
| 디렉터리 생성 | `mkdir -p ./work/logs` | 필요한 경로 | 원하는 부모 경로인지 확인 | coreutils |
| 파일 제거 | `rm -i ./work/obsolete.txt` | 지정 파일 제거 | 복구 불가능할 수 있음, 와일드카드·재귀 금지부터 시작 | coreutils |
| 권한 변경 | `chmod 640 settings.conf` | 소유자 rw, 그룹 r | 디렉터리 탐색에는 x가 필요 | coreutils |
| 소유권 확인/변경 | `chown demo:demo settings.conf` | 소유자와 그룹 | 변경 명령, 실제 계정과 필요성 확인 | coreutils |
| 안전한 임시 디렉터리 | `mktemp -d` | 새 임시 경로 | 고정 이름의 임시 파일 경쟁을 피함 | coreutils |
| 아카이브 목록 | `tar -tf backup.tar` | 내부 경로 | 풀기 전 절대경로·상위경로와 크기 검토 | tar |
| 압축 해제 없이 검색 | `zgrep -nF 'ERROR' app.log.gz` | 압축 로그 내 일치 | 큰 파일은 CPU/I/O 사용 | gzip |
| 파일 동일성 확인 | `sha256sum artifact.tar` | SHA-256 값 | 신뢰한 기준 해시와 비교해야 의미 있음 | coreutils |

`\|`는 표에서 파이프를 표시하기 위한 이스케이프다. 복사할 때는 다음처럼 실행한다.

```bash
sort status.txt | uniq -c
```

## 프로세스, 서비스, 자원

| 상황 | 명령 예시 | 읽을 값 | 주의점 | 도구/패키지 |
|---|---|---|---|---|
| 사용자와 그룹 확인 | `id` | UID, GID, 보조 그룹 | root 여부만으로 전체 보안 정책을 설명할 수 없음 | coreutils |
| 프로세스 목록 | `ps -eo pid,ppid,stat,pcpu,pmem,comm --sort=-pcpu` | 부모, 상태, CPU | 순간 상태와 누적 CPU 지표 구분 | procps |
| 이름으로 프로세스 확인 | `pgrep -a -x demo-api` | PID와 인수 | 프로세스 이름 일치 규칙 확인, 인수에 비밀 가능 | procps |
| 실시간 프로세스 관찰 | `top` | CPU, 메모리, 상태 | 컨테이너 제한과 호스트 전체 값 구분 | procps |
| 프로세스 신호 | `kill -TERM PID` | 종료 요청 후 상태 | 소유/권한 확인, 바로 KILL부터 쓰지 않음 | Bash/procps |
| 로드와 가동 시간 | `uptime` | 1·5·15분 load average | CPU 사용률로 읽지 않음 | procps |
| CPU 개수 | `nproc` | 사용 가능한 처리 장치 수 | CPU quota를 완전히 설명하지 못할 수 있음 | coreutils |
| 메모리 | `free -h` | available, swap | free만 보고 부족하다고 판단하지 않음 | procps |
| 짧은 자원 샘플 | `vmstat 1 5` | r, b, si, so, us, sy, wa | 첫 보고와 이후 구간 보고 차이 | procps |
| 장치 I/O | `iostat -xz 1 3` | await, queue, throughput | 한 지표만으로 병목 확정 금지 | sysstat |
| 프로세스별 자원 | `pidstat -u -r -d 1 5` | CPU, RSS, I/O | 다른 PID·시간대와 섞지 않음 | sysstat |
| 파일시스템 공간 | `df -h .` | 사용률, 마운트 지점 | 현재 경로가 속한 파일시스템 확인 | coreutils |
| inode 사용량 | `df -i .` | IUse%, IFree | 용량이 남아도 inode 부족 가능 | coreutils |
| 디렉터리 사용량 | `du -xhd1 ./logs` | 디렉터리별 사용량 | `-x`는 다른 파일시스템 제외, 조회 자체 I/O 발생 | coreutils |
| 블록 장치 | `lsblk -f` | 장치, FSTYPE, 마운트 | 장치와 파일시스템을 구분 | util-linux |
| 마운트 확인 | `findmnt -T .` | SOURCE, TARGET, OPTIONS | overlay와 bind mount 고려 | util-linux |
| 열린 파일 | `lsof -p PID` | FD, 파일, 소켓 | 타 사용자 프로세스는 권한에 따라 누락 | lsof |
| 삭제됐지만 열린 파일 | `lsof +L1` | 링크 수가 1 미만인 열린 파일 | 출력 없음이 전체 부재를 보장하지 않음 | lsof |
| 서비스 상태 | `systemctl status demo-api --no-pager` | Active, Main PID, 최근 로그 | active가 HTTP 성공을 보장하지 않음 | systemd |
| 서비스 설정 | `systemctl cat demo-api` | unit과 drop-in | 비밀 값 포함 가능, 공유 전 제거 | systemd |
| 구간 로그 | `journalctl -u demo-api --since '-10 min' --no-pager` | 오류 시각, 재시작 | 권한·로그 보존 정책에 따라 누락 | systemd |
| 커널 메시지 | `dmesg --level=err,warn` | OOM, 장치 오류 단서 | 권한 제한 가능, 시간축을 확인 | util-linux |
| 열린 파일 한도 | `ulimit -n` | 현재 셸의 FD 한도 | 서비스의 한도와 다를 수 있음 | Bash builtin |
| 시간대 확인 | `date -u +%FT%TZ` | UTC 시각 | 여러 서버 로그를 비교할 때 시간 동기화도 확인 | coreutils |

## 접속, 네트워크, 예약 작업

| 상황 | 명령 예시 | 읽을 값 | 주의점 | 도구/패키지 |
|---|---|---|---|---|
| NIC와 주소 | `ip -br address` | UP/DOWN, IP | 호스트와 컨테이너 네임스페이스 구분 | iproute2 |
| 경로 선택 | `ip route get 192.0.2.10` | dev, src, via | 예시 문서 IP, 실제 패킷 성공 증명 아님 | iproute2 |
| 리슨 소켓 | `ss -lntp` | 바인딩 주소, 포트, 프로세스 | 프로세스 정보는 권한 필요 가능 | iproute2 |
| DNS 질의 | `dig example.com A` | status, answer, TTL, server | 캐시·리졸버를 함께 확인 | dnsutils |
| HTTP 요청 | `curl --connect-timeout 2 --max-time 5 -i https://example.com` | 상태 코드와 헤더 | 헤더·본문에 민감정보 가능 | curl |
| 도달 가능성 단서 | `ping -c 3 192.0.2.10` | ICMP 응답·손실 | 차단 가능, TCP/HTTP 정상 여부와 별개 | iputils-ping |
| SSH 연결 | `ssh -o ConnectTimeout=5 demo@192.0.2.10` | 호스트 키, 인증 오류 | 문서 IP라 접속되지 않음, 키 검증 생략 금지 | openssh-client |
| 권한 범위 확인 | `sudo -l` | 허용 명령 | 실행 권한과 변경 승인 구분 | sudo |
| 예약 작업 조회 | `crontab -l` | 현재 사용자 스케줄 | 다른 사용자·시스템 cron은 별도 | cron |
| timer 조회 | `systemctl list-timers --all` | 다음/직전 실행, 대상 unit | 비활성 timer 포함해서 확인 | systemd |
| 명령 찾기 | `command -v curl` | 실행할 경로 | PATH와 alias/function 차이를 `type`으로 확인 | Bash builtin |
| 옵션 확인 | `man ss` | 실제 설치 버전 설명 | 온라인 문서와 설치 버전은 다를 수 있음 | man-db |

## 처음 외울 관찰 순서

증상이 느림이면 `date`, `uptime`, `free`, `vmstat`, `df`, `ps`, 서비스 로그를 같은 시간대에 본다. 접속 실패이면 `ss`, `ip`, `dig`, `curl`로 리슨·경로·이름·응답을 나눈다. 각 결과에서 다음 명령이 필요한 이유를 한 문장으로 적는다.

서비스 재시작이나 파일 삭제는 관찰 결과를 없앨 수 있다. 변경 전에 현재 PID, 오류 구간, 디스크 상태를 제한된 범위로 수집한다. 수집 파일에도 보존 기간과 접근 권한을 둔다.

## 근거와 확장

- 셸 인용·파이프·종료 상태: [Bash 매뉴얼](https://man7.org/linux/man-pages/man1/bash.1.html)
- 파일 명령의 설치 버전별 옵션: [GNU coreutils 매뉴얼](https://www.gnu.org/software/coreutils/manual/coreutils.html)
- 프로세스 상태: [ps(1)](https://man7.org/linux/man-pages/man1/ps.1.html)
- 리슨·연결 소켓: [ss(8)](https://man7.org/linux/man-pages/man8/ss.8.html)
- 열린 파일: [lsof(8)](https://man7.org/linux/man-pages/man8/lsof.8.html)
- 서비스 조회: [systemctl](https://www.freedesktop.org/software/systemd/man/latest/systemctl.html)
