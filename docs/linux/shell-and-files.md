# 셸과 파일

셸은 명령을 실행하기 전에 변수, 와일드카드, 인용, 리다이렉션을 해석한다. 화면에 입력한 문자열과 프로그램이 받은 인수가 다를 수 있다는 점부터 익힌다.

## 파일 이름과 인수

```bash
lab_dir=$(mktemp -d)
printf 'demo\n' > "$lab_dir/file with spaces.txt"
cat "$lab_dir/file with spaces.txt"
find "$lab_dir" -type f -name '*.txt' -print
```

큰따옴표는 변수 값을 확장하면서 공백을 하나의 인수 안에 유지한다. 작은따옴표는 변수와 와일드카드 확장을 막는다. `find`에 전달하는 `'*.txt'`의 작은따옴표를 빼면 셸이 현재 디렉터리에서 먼저 확장할 수 있다.

위 임시 디렉터리는 경로를 확인하고 실습 파일을 개별 삭제한 뒤 `rmdir "$lab_dir"`로 정리한다. 명령에서 여러 파일을 자동 처리할 때 파일 이름의 공백과 줄바꿈을 고려한다. `find ... -print0`와 `xargs -0`는 NUL로 경계를 전달한다. 삭제 대상을 만들기 전에 목록 출력부터 실행한다. [Bash 인용과 확장](https://man7.org/linux/man-pages/man1/bash.1.html)

## stdin, stdout, stderr

프로세스는 표준 입력 0, 표준 출력 1, 표준 오류 2라는 파일 디스크립터를 기본 인터페이스로 사용한다. FD는 프로세스가 열린 파일이나 소켓을 참조하는 번호다.

```bash
printf 'ready\n' > result.txt
printf 'warning\n' >&2
sort status.txt | uniq -c
```

`>`는 목적지 파일을 덮어쓰고 `>>`는 뒤에 붙인다. `|`는 왼쪽 명령의 stdout을 오른쪽 명령의 stdin으로 연결한다. stderr는 별도이므로 `command >out.log 2>err.log`처럼 나눌 수 있다. 오류를 버리면 실패 증거를 잃는다. [리다이렉션 규칙](https://man7.org/linux/man-pages/man1/bash.1.html#REDIRECTION)

## 종료 상태와 자동화

종료 코드 0은 일반적으로 성공이고 0 이외는 명령별 의미를 갖는다. `grep`의 1은 검색 결과 없음이다. 다음처럼 출력과 종료 상태를 함께 다룬다.

```bash
if grep -qF 'ERROR' app.log; then
  printf '오류 행이 있다\n'
else
  result=$?
  if [ "$result" -eq 1 ]; then
    printf '오류 행이 없다\n'
  else
    printf '파일을 검색하지 못했다\n' >&2
    exit "$result"
  fi
fi
```

Bash 파이프는 기본적으로 마지막 명령의 상태를 반환한다. `set -o pipefail`은 앞 단계 실패를 놓치지 않게 도와준다. `set -e`는 조건문과 파이프 등 예외가 있어서 오류 처리를 대신하지 못한다. 스크립트의 예상 실패는 `if`로 명시한다. [Bash 종료 상태](https://man7.org/linux/man-pages/man1/bash.1.html#EXIT_STATUS)

## 파일, inode, 디렉터리

파일 이름은 디렉터리 항목이다. inode에는 파일의 메타데이터가 있고 하드 링크는 같은 inode를 가리킨다. 심볼릭 링크는 다른 경로를 가리키므로 대상이 없어지면 끊어질 수 있다.

`ls -li`로 inode와 링크 수를 확인하고 `readlink`로 심볼릭 링크 대상을 읽는다. 파일 이름을 삭제해도 다른 하드 링크가 있거나 프로세스가 파일을 열고 있으면 데이터 공간이 즉시 반환되지 않을 수 있다. [inode(7)](https://man7.org/linux/man-pages/man7/inode.7.html), [unlink(2)](https://man7.org/linux/man-pages/man2/unlink.2.html)

## 권한을 실제 동작으로 읽기

`-rw-r-----`인 일반 파일은 소유자가 읽고 쓰며 그룹은 읽고 다른 사용자는 접근할 수 없다. 숫자 권한 `640`은 이를 나타낸다. 디렉터리의 `r`은 이름 목록 읽기, `x`는 경로 탐색, `w`는 항목 변경에 관련된다. 파일 내용의 쓰기 권한과 디렉터리 안의 파일 삭제 권한을 혼동하지 않는다.

```bash
id
ls -ld ./work
ls -l ./work/settings.conf
namei -l ./work/settings.conf
```

파일 자체 권한이 맞아도 상위 디렉터리에 탐색 권한이 없으면 접근할 수 없다. ACL, SELinux, AppArmor, 읽기 전용 마운트도 별도 제약이다. 문제를 해결하려고 전체 트리에 `777`을 주면 원인을 숨기고 접근 범위를 넓힌다. [path_resolution(7)](https://man7.org/linux/man-pages/man7/path_resolution.7.html)

## 확인 문제

1. `grep ERROR missing.log | wc -l`이 0을 출력했다. 오류가 없다고 결론 내릴 수 있는가?
2. 설정 파일은 읽기 가능한데 서비스가 `Permission denied`를 낸다. 어디를 더 보는가?
3. 공백이 있는 파일 경로를 변수에 저장한 뒤 사용할 때 어떤 인용을 하는가?

<details>
<summary>해설</summary>

1. 없다. 앞 명령은 파일 읽기에 실패했을 수 있다. stderr와 종료 상태를 확인하고 Bash에서는 `pipefail`을 고려한다.
2. 실행 UID/GID, 상위 디렉터리의 x 권한, ACL과 보안 모듈, 마운트 옵션을 확인한다.
3. `"$file_path"`로 확장한다. 작은따옴표는 변수 확장 자체를 막는다.

</details>
