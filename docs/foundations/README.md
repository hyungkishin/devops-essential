# DevOps 기초

서비스 변경을 코드에서 사용자 요청까지 연결하고, 실패했을 때 복구할 수 있도록 준비하는 과정을 배운다. Linux와 Kubernetes 명령을 배우기 전에 각 도구가 맡는 역할을 정리한다.

| 문서 | 배울 내용 | 확인 과제 |
| --- | --- | --- |
| [운영 흐름](operating-model.md) | 변경, 검증, 배포, 관측, 복구 | 배포 완료의 증거를 정한다 |
| [Git와 CI/CD](git-and-delivery.md) | diff, 아티팩트, 자동화, rollback | 실패가 다음 단계로 넘어가지 않게 설계한다 |
| [컨테이너](containers.md) | 이미지, 프로세스, 격리, 파일·포트 | 이미지와 실행 상태를 구분한다 |
| [인프라와 보안](infrastructure-and-security.md) | IaC, state, IAM, secrets, 패치 | 권한과 변경 범위를 좁힌다 |
| [관측과 복구](observability-and-recovery.md) | 지표, 로그, trace, SLO, 백업 | 장애 탐지와 복원 검증 기준을 정한다 |

용어는 [용어집](../glossary.md)에서 확인한다. 배포 도구 설치를 먼저 시작하기보다, 가상의 HTTP 서비스 하나가 빌드되고 실행되는 흐름을 그려 본다.
