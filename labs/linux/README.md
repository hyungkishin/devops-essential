# Linux 격리 실습

합성 로그를 분석하고 파일 권한, 셸 파이프 실패, 프로세스 종료를 확인한다. 데이터는 컨테이너 안의 임시 디렉터리에 만들고 종료할 때 지운다. 호스트 디렉터리와 Docker 소켓을 마운트하지 않는다.

Docker가 필요하다. 저장소 루트에서 실행한다. 이미지 빌드에는 패키지 다운로드를 위한 네트워크가 필요하고 실습 실행은 네트워크 없이 동작한다.

```bash
docker build -t devops-linux-lab:local labs/linux
docker run --rm --network none --read-only --tmpfs /tmp:rw,nosuid,nodev,size=32m \
  --memory 128m --cpus 1 --pids-limit 64 \
  --cap-drop ALL --security-opt no-new-privileges \
  devops-linux-lab:local
```

실습은 비특권 사용자로 동작한다. 성공하면 마지막에 `All Linux lab checks passed.`를 출력하고 종료 코드 0을 반환한다. [검증 스크립트](verify.sh)는 정확한 요청 수, 상태 코드 빈도, 파일 mode, 파이프 실패, TERM 처리 결과를 확인한다. [실행 스크립트](run.sh)는 전체 실행을 20초로 제한한다.

## 먼저 풀어볼 문제

[verify.sh](verify.sh)의 합성 데이터는 `UTC시각 경로 상태코드 소요시간_ms` 형식이다. 답을 보기 전에 다음 명령을 직접 작성한다.

1. 전체 요청 수와 5xx 요청 수를 계산한다.
2. 상태 코드별 빈도를 정렬해서 출력한다.
3. `/items`의 5xx 응답 소요시간만 출력한다.
4. 공백이 든 설정 파일을 만들고 mode 640을 적용한다.
5. 파이프 앞 단계가 실패했는데 마지막 명령이 성공하는 경우를 만든다.

수동으로 연습하려면 같은 자원·권한 제한을 적용하고 마지막에 `bash`를 추가한다. 이 명령은 `run.sh`를 우회하므로 자동 실습의 20초 실행 제한은 적용되지 않는다. 연습을 마치면 `exit`로 종료한다.

```bash
docker run --rm -it --network none --read-only --tmpfs /tmp:rw,nosuid,nodev,size=32m \
  --memory 128m --cpus 1 --pids-limit 64 \
  --cap-drop ALL --security-opt no-new-privileges \
  devops-linux-lab:local bash
```

컨테이너 안에서는 `cd /tmp`로 이동해서 파일을 만든다. `bash /lab/run.sh`로 자동 검증도 실행할 수 있다. 자동 실습 파일은 실행 종료와 함께 지워지므로 수동 분석 데이터는 별도로 복사한다.

<details>
<summary>핵심 해설</summary>

```bash
wc -l access.log
awk '$3 >= 500 && $3 < 600 {count++} END {print count+0}' access.log
awk '{print $3}' access.log | sort | uniq -c
awk '$2 == "/items" && $3 >= 500 && $3 < 600 {print $4}' access.log
printf 'mode=demo\n' > 'settings with spaces.conf'
chmod 640 'settings with spaces.conf'
stat -c '%a' 'settings with spaces.conf'
bash -c 'false | cat; printf "status=%s\n" "$?"'
bash -c 'set -o pipefail; false | cat; printf "status=%s\n" "$?"'
```

합성 데이터의 요청은 6건, 5xx는 2건이다. 상태별로 200은 3건, 401은 1건, 503은 2건이다. `/items`의 5xx 소요시간은 812와 790이다. 모두 교육용 값이며 실제 성능 측정값이 아니다.

</details>

## 검증 범위

자동 실습은 `worker.sh`가 준비 신호를 보낸 뒤 TERM을 보내므로 고정 sleep 시간에 의존하지 않는다. 자식 프로세스의 종료와 정리 파일을 모두 확인한다. 파일 mode는 확인하지만 서로 다른 사용자 간 접근 차단까지 테스트하지는 않는다.

이 컨테이너는 systemd 서비스, 실제 SSH 접속, 디스크 포화, 호스트 cgroup 변경을 검증하지 않는다. systemd는 별도 Linux VM에서 조회부터 연습한다. 이미지의 `bookworm-slim` 태그와 apt 패키지는 시간이 지나면 내용이 달라질 수 있으므로 결과를 비교할 때 이미지 ID와 설치 버전을 기록한다.

## 정리

실습 컨테이너는 `--rm` 때문에 종료 시 삭제된다. 로컬 이미지가 더 필요 없으면 다음 명령으로 해당 태그만 삭제한다.

```bash
docker image rm devops-linux-lab:local
```
