# 성능과 저장소

사용률, 대기, 오류를 같은 시간 구간에서 관찰한다. CPU가 높다는 사실만으로 장애를 설명할 수 없고 CPU가 낮아도 서비스는 오래 기다릴 수 있다.

## 느린 서버의 첫 관찰

```bash
date -u +%FT%TZ
uptime
nproc
free -h
vmstat 1 5
df -h .
df -i .
```

증상은 “느리다”보다 구체적으로 적는다. 예를 들어 특정 요청의 p95가 증가했는지, 처리량이 줄었는지, 오류가 늘었는지 구분한다. 운영 지표와 위 관찰의 시간대를 맞춘다. 지표 하나를 고치는 것이 목표가 아니라 사용자 요청이 목표 안에 처리되는 것이 목표다.

## CPU와 load average

load average는 실행 가능 태스크와 인터럽트 불가능한 대기 태스크를 반영한다. Linux에서 높은 load는 CPU 경쟁 또는 I/O 대기 등의 단서가 될 수 있다. 코어 수, cgroup 제한, `vmstat`의 `r`과 `b`, CPU 사용 시간을 함께 읽는다. [uptime(1)](https://man7.org/linux/man-pages/man1/uptime.1.html)

가상의 2 CPU 환경에서 load가 8이고 `r`이 지속적으로 크며 CPU idle이 거의 없으면 CPU 경쟁을 의심한다. 같은 load라도 `b`가 크고 I/O 지연이 함께 늘면 다른 가설이 필요하다. 이 수치는 설명용이며 병목을 확정하는 임계값이 아니다.

`vmstat 1 5`의 첫 CPU·I/O 보고는 부팅 후 평균이고 이후 보고는 각 구간 값이다. `r`은 실행 가능 태스크, `b`는 I/O 완료를 기다리는 태스크 수다. `us`, `sy`, `id`, `wa`를 보고 사용자 코드·커널·유휴·I/O 대기 관련 시간을 구분한다. `wa`만으로 어느 장치가 느린지 알 수 없다. [vmstat(8)](https://man7.org/linux/man-pages/man8/vmstat.8.html)

## 메모리와 OOM

`free`의 `available`은 새 애플리케이션을 시작할 때 사용할 수 있는 메모리의 추정치다. 파일 캐시가 있어서 `free` 값이 작아도 즉시 부족한 것은 아니다. swap 사용량만 보지 말고 `vmstat`의 `si`, `so`로 현재 교환이 계속되는지도 본다. [free(1)](https://man7.org/linux/man-pages/man1/free.1.html)

```bash
ps -eo pid,rss,vsz,comm --sort=-rss
journalctl -k -b --no-pager
cat /proc/pressure/memory
```

RSS는 현재 상주 메모리, VSZ는 가상 주소 공간 크기다. 공유 페이지 때문에 여러 프로세스의 RSS를 단순 합산한 값이 고유 사용량은 아니다. 커널 로그의 OOM 기록은 프로세스가 종료된 시각과 맞춰 읽는다. PSI 파일은 해당 리소스 때문에 태스크가 지연된 시간을 보여주지만 커널 지원·설정에 따라 없을 수 있다. [ps(1)](https://man7.org/linux/man-pages/man1/ps.1.html), [PSI 문서](https://www.kernel.org/doc/html/latest/accounting/psi.html)

## 컨테이너와 cgroup

호스트 메모리가 남아 있어도 컨테이너가 자기 한도에 도달할 수 있다. cgroup은 프로세스를 묶어 자원을 분배하고 제한한다. namespace는 프로세스가 보는 자원 영역을 분리한다. 둘은 역할이 다르다.

```bash
cat /proc/self/cgroup
findmnt -t cgroup2
```

cgroup v2 환경에서는 실제 해당 cgroup의 `memory.current`, `memory.max`, `memory.events`, `cpu.max`, `cpu.stat`을 읽는다. 경로는 런타임과 namespace에 따라 달라지므로 `/sys/fs/cgroup` 아래 임의 경로를 고정하지 않는다. `cpu.stat`의 throttling 누적 값은 구간 차이를 비교한다. `memory.events`의 `oom_kill` 증가와 종료 시각이 맞는지 확인한다. [cgroup v2 문서](https://www.kernel.org/doc/html/latest/admin-guide/cgroup-v2.html)

## 디스크 공간, inode, 열린 파일

| 관찰 | 가능한 설명 | 다음 확인 |
|---|---|---|
| `df -h` 사용률 높음 | 파일시스템 공간 부족 | 같은 마운트에서 `du -xhd1` |
| 공간은 남고 `df -i`가 가득 참 | 작은 파일 다수로 inode 소진 | 파일 생성 경로와 수량, 보존 정책 |
| `df`는 높고 `du`는 작음 | 열린 삭제 파일, 숨은 마운트 경로, 권한 누락 등 | `lsof +L1`, `findmnt`, 실행 권한 |
| 파일을 지웠는데 공간이 그대로 | 프로세스가 파일을 계속 보유할 가능성 | 해당 PID와 FD 확인 |
| 쓰기가 `Read-only file system`으로 실패 | 읽기 전용 mount 또는 오류 후 보호 상태 | `findmnt`, 커널 로그 |

`du`는 경로를 순회하고 `df`는 파일시스템 통계를 읽어서 관찰 대상이 다르다. 삭제된 열린 파일이 발견돼도 임의 PID를 종료하지 않는다. 로그 재열기나 회전 기능을 지원하는지 확인하고 영향과 복구를 정한다. [df(1)](https://man7.org/linux/man-pages/man1/df.1.html), [lsof(8)](https://man7.org/linux/man-pages/man8/lsof.8.html)

## I/O 지연과 파일 디스크립터

```bash
iostat -xz 1 3
pidstat -d 1 3
ulimit -n
cat /proc/PID/limits
```

`iostat`의 지연, 큐, 처리량을 애플리케이션 지연과 비교한다. 병렬 장치는 `%util` 하나로 포화도를 단정하기 어렵다. `pidstat`으로 관련 프로세스를 좁히고 스토리지 오류도 확인한다. 설치된 `man iostat`에서 열의 정의를 확인한다. [iostat(1)](https://man7.org/linux/man-pages/man1/iostat.1.html)

`Too many open files`는 FD 한도와 실제 열린 수를 비교해야 한다. 셸의 `ulimit`을 늘려도 이미 실행 중인 서비스에 그대로 적용되지 않는다. `/proc/PID/limits`와 `lsof -p PID`를 사용한다. 한도를 늘리는 것은 누수를 고치는 일과 별개다. [proc_pid_limits(5)](https://man7.org/linux/man-pages/man5/proc_pid_limits.5.html)

## 확인 문제

1. 메모리 free가 100 MiB이고 available이 3 GiB다. 즉시 캐시를 비워야 하는가?
2. CPU가 한가한데 요청 지연이 늘었다. 무엇을 더 보는가?
3. 로그 삭제 후 `df`가 줄지 않는다. 다음 명령은 무엇인가?

<details>
<summary>해설</summary>

1. 아니다. 설명용 수치만으로 메모리 부족을 확정할 수 없다. available 추이, swap 입출력, PSI, cgroup 제한과 OOM 기록을 확인한다.
2. I/O 지연, 네트워크·하위 서비스 대기, 커넥션 풀·락 대기, CPU quota 제한 등을 같은 시점에 조사한다.
3. 같은 마운트인지 `findmnt`로 확인하고 `lsof +L1`로 열린 삭제 파일을 찾는다. 관찰 권한과 `du` 누락도 확인한다.

</details>
