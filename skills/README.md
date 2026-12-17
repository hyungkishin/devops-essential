# 학습·진단용 스킬

스킬은 이 저장소의 지식을 읽고 질문하거나 진단 순서를 정하는 AI용 지침이다. 학습 자료를 통째로 복사하지 않고 필요한 장으로 연결한다.

| 스킬 | 사용하는 상황 | 읽을 자료 |
| --- | --- | --- |
| [devops-tutor](devops-tutor/SKILL.md) | Linux·네트워크·Kubernetes를 단계적으로 학습 | 학습 일정과 점검 문제 |
| [linux-triage](linux-triage/SKILL.md) | Linux 서비스·권한·자원 문제의 초기 진단 | Linux 명령과 해석 |
| [network-diagnosis](network-diagnosis/SKILL.md) | 연결·이름 조회·TLS·HTTP 실패 구간 분석 | 네트워크 지식과 실습 |
| [kubernetes-triage](kubernetes-triage/SKILL.md) | Pod·Service·rollout 문제의 증거 수집 | Kubernetes 지식과 실습 |

## 사용 방법

저장소 전체를 clone한 위치에서 AI 도구에 해당 `SKILL.md`를 읽고 작업하도록 요청한다. 예를 들어 `skills/devops-tutor/SKILL.md를 읽고 Linux 프로세스부터 한 문제씩 학습해 줘`라고 요청할 수 있다.

스킬의 상대 링크가 `docs/`, `labs/`, `assessments/`를 참조하므로 폴더 하나만 떼어 복사하면 자료 연결이 끊긴다. 도구의 전역 설치 방식은 도구마다 다르다. 이 저장소는 전역 설정을 자동으로 변경하지 않는다.

진단 스킬을 불렀다는 사실만으로 운영 변경이 승인되는 것은 아니다. 사용자가 지정한 대상과 범위 안에서 조회하고, 변경이 필요하면 구체적인 영향과 복구 방법을 함께 제시한다.
