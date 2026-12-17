# 실습 검증 기록

2026-12-17에 아래 로컬 검증을 수행했다. 이 기록은 저장소의 학습 실습을 대상으로 하며 운영 환경의 검증 결과가 아니다.

## 환경

| 구성 요소 | 실행 환경 |
| --- | --- |
| 호스트 | macOS arm64 |
| Python | 3.9.6 |
| TLS 도구 | LibreSSL 3.3.6 |
| Docker Engine | 29.7.2, Linux arm64 |
| Linux 실습 | Debian bookworm-slim 기반 비루트 컨테이너 |
| kind | v0.33.0, 공식 배포 checksum 확인 |
| Kubernetes server | v1.36.4, `create.sh`의 digest 고정 이미지 |
| kubectl client | v1.36.1 |

이 조합은 실행에 사용한 버전이며 최신 버전이나 모든 환경에서의 호환성을 뜻하지 않는다. Linux 기반 이미지와 BusyBox 앱 이미지의 tag는 변경될 수 있다.

## 확인한 결과

| 대상 | 검증 | 결과 |
| --- | --- | --- |
| 공개 파일 검사기 | `python3 -m unittest discover -s scripts -p 'test_*.py'` | 6개 통과, 누락 링크·민감 패턴·추적된 제외 파일·symlink 거부 확인 |
| 문서 | `python3 scripts/check_repo.py`, 수동 내용 검토 | 내부 링크와 흔한 민감 패턴 검사 통과 |
| 외부 출처 | 공식 문서 링크 GET 확인 | 검사한 링크 HTTP 200, 명령의 실행 성공과는 별개 |
| Bash·YAML | `bash -n`, YAML parser | 실습 스크립트 문법·YAML 구문 확인 |
| Linux | [README의 Docker build/run](labs/linux/README.md) | 로그 추출·집계, mode·인용, pipefail, TERM 종료 확인 |
| 네트워크 | `python3 labs/networking/verify.py` | 9개 통과, HTTP·DNS·TCP·TLS와 분할 응답 회귀 검사 |
| Kubernetes 정상 상태 | `create.sh`, `verify.sh` | replica 2개 Ready, DNS를 통한 Service HTTP 응답 확인 |
| Kubernetes selector 장애 | `drill-selector.sh` | endpoint 부재와 HTTP 연결 실패, 복구 후 응답 확인 |
| Kubernetes 이미지 장애 | `drill-rollout.sh` | 이미지 pull 오류, rollout timeout, revision rollback과 응답 확인 |
| Kubernetes 대상 보호 | 임시 fake CLI를 이용한 `require_lab` 검사 | 상태 없음·잘못된 context·외부 endpoint·owner 불일치·label 불일치에서 변경 호출 0회 |
| 스킬 | YAML frontmatter·이름·상대 링크 검사 | 4개 스킬 형식·참조 확인 |

Kubernetes 장애 스크립트에서 관찰하는 연결 실패와 rollout timeout은 의도한 학습 조건이다. 복구 후 검증이 성공해야 스크립트가 통과한다. 대상 보호 검사의 양성 대조군에서는 fake apply 호출을 확인했다. 실제 운영 API는 사용하지 않았다.

## Docker 주소 풀 우회

최초 kind 생성은 Docker 기본 주소 풀 소진으로 실패했다. 기존 네트워크와 겹치지 않는 별도 실습 bridge를 만들고 `KIND_EXPERIMENTAL_DOCKER_NETWORK`를 지정해 위 검증을 수행했다. 이 변수는 kind의 실험적 기능이다. 기본 네트워크 방식의 생성 성공은 이 환경에서 확인하지 못했다.

검증 후 `cleanup.sh`로 실습 클러스터와 전용 kubeconfig·owner를 제거했다. 별도로 만든 bridge도 연결 컨테이너가 없는 상태에서 정리했다. 내려받은 이미지와 로컬 도구 캐시는 남을 수 있으며, 다른 Docker 리소스의 일괄 정리는 하지 않았다.

## 실행하지 않은 범위

- Linux의 실제 systemd 부팅, SSH 서버 접속, 디스크 포화, 서로 다른 사용자 사이의 파일 접근 차단.
- 실제 인터넷 DNS 재귀·캐시 전파, NAT·패킷 손실·MTU 장애와 운영 proxy 경로.
- Kubernetes NetworkPolicy 집행, HPA, CSI/PVC 복원, 외부 Ingress·Gateway, 다중 노드 장애와 지속 부하.
- 클라우드 리소스 생성, 실제 DB 복원, 운영 배포와 자격 증명 교체.

[CI workflow](.github/workflows/validate.yml)는 공개 파일 검사기, 문서 링크, Bash 문법, Linux·네트워크 실습을 실행한다. Kubernetes 실습과 임시 fake CLI 검사는 이 로컬 기록의 범위이며 CI에 포함하지 않는다. 문서나 실습을 바꾼 뒤에는 영향받은 검증을 다시 수행한다.
