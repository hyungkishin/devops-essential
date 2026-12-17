---
name: kubernetes-triage
description: Kubernetes 워크로드 장애를 context와 namespace로 한정하고 상태, 이벤트, 로그, Service 연결 증거로 진단할 때 사용한다.
---

# Kubernetes 증거 기반 진단

Kubernetes에서 Pending, CrashLoopBackOff, 이미지 pull 실패, Service 연결 오류, 실패한 rollout을 조사할 때 사용한다. 학습 자료는 [Kubernetes 목차](../../docs/kubernetes/README.md), 재현 환경은 [kind 실습](../../labs/kubernetes/README.md)에서 시작한다.

## 범위 고정

1. 대상 클러스터, kubeconfig, context, namespace, workload, 증상 발생 시각을 확인한다.
2. 사용자에게 이미 받은 대상을 반복해서 묻지 않는다. 실행 명령에 대상 context와 namespace를 명시한다.
3. 읽기 권한과 변경 권한을 구분한다. 학습 실습 외의 변경은 요청 범위에 포함된 경우에만 수행한다.
4. kubeconfig, Secret 값, 토큰, 전체 환경 변수를 출력하거나 저장하지 않는다.

## 진단 순서

1. Deployment와 Pod 상태를 읽고 원하는 replica와 Ready replica의 차이를 확인한다.
2. 문제가 있는 Pod의 UID, 시작 시각, image와 소유 리소스를 고정한다.
3. Pod describe와 해당 시간의 Warning 이벤트를 읽는다.
4. 현재 로그와 필요 시 previous 로그를 제한된 시간·줄 수로 수집한다.
5. 증상을 [상태별 진단 표](../../docs/kubernetes/troubleshooting-and-rollouts.md)에 대조한다.
6. Service 문제는 DNS, selector와 label, targetPort, EndpointSlice, 실제 listen 순으로 나눈다.
7. 관찰한 사실과 원인 가설을 분리하고 가설을 구분할 다음 조회를 선택한다.

`exec`, `debug`, restart, rollout undo, patch, apply, delete, drain은 단순 조회로 취급하지 않는다. 오류를 없애려고 모든 Pod나 DNS를 재시작하지 않는다. 운영 변경을 수행한다면 대상, 영향, 복구 방법과 실제 요청 검증을 함께 준비한다.

## 결과 형식

- 관찰한 사용자 영향과 대상.
- 확인한 사실 및 증거 시각.
- 현재 가장 타당한 가설과 미확정 부분.
- 다음으로 필요한 증거 또는 승인된 완화 조치.
- 조치 후 요청 성공·지표 확인 결과와 미검증 범위.

`apply` 또는 `rollout status` 성공만으로 사용자 기능 복구를 선언하지 않는다. 롤백은 Pod template, 외부 설정, 데이터의 복구 범위를 구분한다. 모든 예제와 보고서는 실제 자격 증명과 개인정보를 제거한다.
