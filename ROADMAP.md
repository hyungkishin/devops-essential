# 학습 일정과 통과 기준

아래 6주 과정은 주당 4회, 회당 45~60분을 가정한 학습 제안이다. 이미 아는 영역은 통과 기준을 수행한 뒤 건너뛴다. 매회 읽기, 실행, 출력 설명을 함께 한다.

| 주차 | 학습 | 실습·산출물 | 통과 기준 |
| --- | --- | --- | --- |
| 1 | [DevOps 기초](docs/foundations/README.md), Git, 컨테이너 | 배포 흐름 그림과 복구 계획 한 장 | 테스트 성공과 사용자 요청 성공의 차이를 설명한다 |
| 2 | [Linux](docs/linux/README.md), 필수 명령 | [Linux 실습](labs/linux/README.md), 증거 기록 | CPU·메모리·디스크·권한·서비스 상태를 구분한다 |
| 3 | [네트워크](docs/networking/README.md) | [로컬 네트워크 실습](labs/networking/README.md) | 연결 거부와 timeout, HTTP 503을 다른 실패로 설명한다 |
| 4 | [Kubernetes](docs/kubernetes/README.md) 객체·네트워크 | [kind 기본 실습](labs/kubernetes/README.md) | Pod → Service의 연결 조건과 readiness를 설명한다 |
| 5 | 리소스·프로브·스토리지·권한·rollout | selector와 이미지 장애 실습 | 증거를 보존하고 실패한 rollout을 되돌린다 |
| 6 | [운영 시나리오](docs/operations/incident-practice.md) | 장애 기록과 [종합 점검](assessments/checkpoints.md) | 관찰·가설·판단·변경·검증을 분리해서 보고한다 |

## 매회 남길 기록

```text
상황: 어떤 요청 또는 프로세스가 실패했는가?
대상: 로컬 실습 / 호스트 / namespace / 리소스
관찰: 시각, 명령, 관련 출력
해석: 출력으로 알 수 있는 것과 아직 알 수 없는 것
다음 확인: 어떤 가설을 구분할 것인가?
변경: 변경 대상과 되돌리는 방법
검증: 원래 실패하던 동작을 같은 조건에서 다시 확인
```

로그 전체를 붙이는 대신 판단에 필요한 범위를 남긴다. 인증 정보와 실제 사용자 데이터가 있는 출력은 학습 기록에 옮기지 않는다.

## 타협불가 역량

아래 항목은 이 과정의 통과 기준이다. 모든 조직의 직무 평가 기준을 뜻하지 않는다.

- 명령 실행 전에 대상 호스트, namespace, context와 조회·변경 여부를 구분한다.
- `grep`, `awk`, `sort`, `uniq`, `jq`로 필요한 로그와 필드를 추출한다.
- `ps`, `top`, `free`, `vmstat`, `df`, `du`, `ss`의 출력으로 다음 조사를 선택한다.
- `systemctl`과 `journalctl`로 서비스 상태와 같은 시점의 로그를 연결한다.
- DNS, TCP 연결, TLS 검증, HTTP 응답을 각각 검사한다.
- Pod phase와 컨테이너 상태, readiness와 liveness, request와 limit를 구분한다.
- 로그·events·메트릭을 수집한 뒤 rollout의 상태와 사용자 요청을 모두 확인한다.
- 재시도와 재시작의 효과·부작용을 설명하고, 복구와 원인 확정을 구분한다.

## 다음 학습의 경계

기본 실습을 마치면 실제 업무에서 사용하는 도구 하나씩을 선택한다. 예를 들어 IaC의 plan 검토와 state 복구, CNI의 정책 동작, CSI의 볼륨 복원, 관측 시스템의 수집 장애를 다룬다. 이 저장소는 특정 클라우드 계정 개설이나 비용이 발생하는 리소스 생성을 요구하지 않는다.
