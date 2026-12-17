# DevOps essential

Linux 서버에서 증거를 수집하고, 네트워크 장애의 구간을 좁히고, Kubernetes 배포를 진단하는 한국어 학습 자료다. DevOps를 처음 배우는 개발자와 운영 입문자를 대상으로 한다.

명령어를 실행한 뒤에는 **출력의 의미, 다음 확인, 변경의 영향**을 설명할 수 있어야 한다. 예시는 가상의 `demo-api`와 로컬 실습 환경을 사용한다.

## 학습 경로

| 순서 | 읽을 자료 | 할 수 있어야 하는 일 |
| --- | --- | --- |
| 1 | [DevOps 기초](docs/foundations/README.md) | 변경을 검증하고 배포·관측·복구 계획을 연결한다 |
| 2 | [Linux 필수 지식](docs/linux/README.md) | 파일·권한·프로세스·메모리·디스크 문제를 구분한다 |
| 3 | [타협불가 Linux 명령어](docs/linux/non-negotiable-commands.md) | 증상에 맞는 명령을 고르고 출력에서 증거를 찾는다 |
| 4 | [네트워크](docs/networking/README.md) | DNS → TCP → TLS → HTTP 순서로 실패 구간을 찾는다 |
| 5 | [Kubernetes](docs/kubernetes/README.md) | 원하는 상태와 실제 상태의 차이를 좁히고 복구를 검증한다 |
| 6 | [운영 시나리오](docs/operations/incident-practice.md) | 사용자 영향, 완화, 원인 조사, 재발 방지를 구분한다 |

[학습 일정과 통과 기준](ROADMAP.md), [자기 점검 문제](assessments/checkpoints.md), [해설](assessments/answers.md)을 함께 사용한다. 일정은 권장안이며, 다음 단계로 넘어가는 기준은 설명과 실습 결과다.

## 실습

| 실습 | 실행 환경 | 다루는 내용 |
| --- | --- | --- |
| [Linux](labs/linux/README.md) | Docker의 Linux 컨테이너 | 로그 필터링, 권한, 프로세스 종료와 검증 |
| [네트워크](labs/networking/README.md) | Python 3와 로컬 loopback | HTTP 성공·실패, 연결 거부, 응답 시간 초과 |
| [Kubernetes](labs/kubernetes/README.md) | Docker, kind, kubectl | 배포, Service, selector 장애, 실패한 rollout과 복구 |

각 실습의 README에서 준비물과 정리 방법을 먼저 확인한다. Linux 컨테이너에는 일반 VM의 systemd 부팅 환경이 없으며, 단일 노드 kind는 실제 클라우드의 부하분산기나 스토리지를 검증하지 않는다. 실행으로 확인한 범위는 [검증 기록](VALIDATION.md)에 적는다.

## 지식과 스킬의 구분

`docs/`는 사람이 읽는 지식 자료다. `labs/`는 직접 수행할 과제와 검증 코드다. `skills/`에는 이 자료를 이용하는 [AI 학습·진단 스킬](skills/README.md)이 있다. 스킬은 자료를 찾아 읽는 순서와 증거 수집 방법을 제공하며, 설치나 운영 변경을 자동으로 수행하지 않는다.

## 자료의 기준

Linux 명령 예시는 GNU 도구와 systemd를 사용하는 Linux를 기준으로 한다. macOS의 BSD 도구, BusyBox, distroless 이미지에서는 옵션과 도구 유무가 다를 수 있다. 특정 배포판·CNI·클라우드의 기본값은 실제 환경의 설정과 공식 문서로 확인한다.

각 장은 관련 공식 문서와 매뉴얼을 연결한다. 명시적으로 표시한 수치 예시는 계산 연습용이며 운영 실측이 아니다. 문서 변경은 [기여 안내](CONTRIBUTING.md)에 따라 링크와 실습을 검사한다.
