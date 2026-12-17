# 컨테이너의 실행과 격리

컨테이너는 이미지에서 시작한 프로세스다. Linux 컨테이너는 호스트의 Linux 커널을 공유하면서 namespace로 자원에 대한 보기를 나누고 cgroup으로 사용량을 제어한다. macOS에서 Linux 컨테이너를 실행할 때는 Linux VM이 그 커널을 제공한다.

이미지는 파일시스템과 실행 메타데이터를 담는 읽기 전용 계층 묶음이다. 실행 중인 컨테이너에는 별도의 쓰기 계층이 생긴다. 이미지를 내려받았다는 사실과 프로세스가 실행 중이라는 사실은 다르다. 기본 개념은 [Docker 컨테이너 설명](https://docs.docker.com/learn/content/what-is-a-container/)을 참고한다.

## 매일 확인하는 실행 상태

| 명령 | 확인할 것 | 주의 |
| --- | --- | --- |
| `docker image ls` | 이미지와 태그 | 태그는 다시 지정될 수 있다 |
| `docker ps` | 실행 중인 컨테이너 | 종료된 컨테이너는 제외된다 |
| `docker ps -a` | 종료 상태까지 포함 | 종료 코드가 원인을 단독 확정하지 않는다 |
| `docker logs --tail 100 CONTAINER` | 표준 출력·오류 | 애플리케이션이 파일에만 쓴 로그는 보이지 않을 수 있다 |
| `docker inspect --format '{{.State.Status}}' CONTAINER` | 특정 상태 필드 | 전체 inspect에는 환경변수 등 민감 값이 있을 수 있다 |
| `docker stats --no-stream CONTAINER` | 리소스 사용량 | limit과 호스트 압력을 함께 본다 |
| `docker port CONTAINER` | 게시된 포트 | 컨테이너 내부 listen 상태와 별개다 |

`CONTAINER`는 직접 만든 실습 컨테이너 이름으로 바꾼다. `docker exec`는 새 프로세스를 실행하는 변경 작업이다. 최소 이미지에는 shell이나 진단 도구가 없을 수 있다.

## 포트와 파일

컨테이너 내부 `127.0.0.1`은 해당 network namespace를 가리킨다. 호스트의 loopback과 같지 않다. 앱이 컨테이너의 loopback에만 listen하면 포트 게시만으로 외부 요청이 연결되지 않을 수 있다.

Dockerfile의 `EXPOSE`는 포트 설명 메타데이터이며 호스트 포트를 열지 않는다. `-p 127.0.0.1:8080:8080`처럼 주소를 지정하면 그 호스트 주소에 포트를 게시한다. 기본 네트워크의 포트 게시 동작은 [Docker 공식 문서](https://docs.docker.com/engine/network/port-publishing/)에서 확인한다.

컨테이너 쓰기 계층에 저장한 파일은 해당 컨테이너 삭제 시 사라진다. Volume이나 bind mount의 수명은 컨테이너와 다를 수 있다. bind mount로 호스트 경로를 노출하면 컨테이너가 그 파일에 접근할 수 있으므로 실습에는 필요한 범위만 연결한다. [Docker storage 문서](https://docs.docker.com/engine/storage/)가 저장 방식별 차이를 설명한다.

## 운영 이미지의 기준

신뢰할 수 있는 기반 이미지를 고르고 사용 버전이나 digest를 기록한다. 불필요한 빌드 도구와 캐시를 실행 이미지에서 제외한다. 이미지 크기와 패치 유지 비용을 함께 고려한다. 최소 이미지는 공격 표면을 줄이지만 장애 시 내부 진단 도구가 부족할 수 있다.

프로세스는 필요한 최소 권한으로 실행하고, 애플리케이션이 SIGTERM을 받아 종료할 시간을 확보한다. shell로 앱을 감싼 경우 신호가 실제 앱까지 전달되는지 확인한다. 데이터 쓰기를 마치기 전에 강제 종료하면 요청이나 작업이 중단될 수 있다.

태그만 고정해도 같은 태그가 다른 이미지로 바뀔 수 있다. digest 고정은 재현성을 높이지만 보안 업데이트를 자동으로 받아들이지 않으므로 갱신과 재검증 절차가 필요하다. [Docker build 권장 사항](https://docs.docker.com/build/building/best-practices/)에서 이미지 선택과 갱신을 확인한다.

연습: `docker ps`에서 실행 중이고 포트도 게시됐는데 요청이 실패한다. 앱의 listen 주소, 포트 매핑, HTTP 경로를 어떤 순서로 확인할지 적는다.
