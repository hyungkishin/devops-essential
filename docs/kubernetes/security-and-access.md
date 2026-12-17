# 접근 권한과 실행 권한의 경계

클러스터 접근 권한과 컨테이너 내부의 실행 권한을 각각 제한한다. namespace 분리만으로 네트워크, 노드 커널, 자격 증명이 모두 격리되지는 않는다.

## 인증과 인가

인증은 요청자가 누구인지 확인하고, 인가는 그 요청자가 어떤 작업을 수행할 수 있는지 판단한다. RBAC의 Role은 namespace 범위 권한을, ClusterRole은 클러스터 범위 또는 재사용할 권한 규칙을 표현한다. Binding이 주체와 역할을 연결한다. [RBAC](https://kubernetes.io/docs/reference/access-authn-authz/rbac/) 참고.

| 작업 | 필요한 구분 | 흔한 과잉 권한 |
|---|---|---|
| Pod 상태 보기 | `get`, `list`, `watch` | 모든 리소스의 모든 verb 허용 |
| Pod 로그 보기 | `pods/log` 하위 리소스 | 로그 조회를 위해 cluster-admin 부여 |
| 컨테이너 명령 실행 | `pods/exec` | 읽기 전용 진단이라고 오해 |
| Secret 조회 | Secret 데이터 접근 | 업무와 무관한 namespace 전체 조회 |
| Pod 생성 | 컨테이너 실행 권한 | 마운트 가능한 Secret·ServiceAccount 권한 무시 |

Pod를 만들 수 있는 권한은 해당 namespace의 다른 자격 증명 접근으로 이어질 수 있다. 최소 권한 검토에서는 `get secrets` 유무만 확인하지 않는다. RoleBinding 생성, impersonation, privilege escalation에 관련된 권한도 검토한다. [RBAC 권장사항](https://kubernetes.io/docs/concepts/security/rbac-good-practices/) 참고.

## ServiceAccount와 토큰

ServiceAccount는 워크로드가 Kubernetes API를 사용할 때의 신원을 제공한다. API를 호출하지 않는 애플리케이션은 불필요한 토큰 자동 마운트를 끌 수 있다. 실습 Deployment에는 `automountServiceAccountToken: false`가 설정되어 있다.

토큰이 필요한 경우에는 사용 범위와 수명을 줄이고, 토큰을 로그·이미지·ConfigMap에 넣지 않는다. kubeconfig도 접속 정보를 담는 민감한 파일로 취급한다. [ServiceAccount](https://kubernetes.io/docs/concepts/security/service-accounts/) 참고.

## 컨테이너의 권한

실습은 비루트 UID, 권한 상승 금지, capability 제거, 읽기 전용 root filesystem, RuntimeDefault seccomp를 사용한다. 이 설정은 애플리케이션이 요구하는 파일 쓰기 위치와 system call을 먼저 이해해야 적용할 수 있다.

| 설정 | 줄이려는 권한 | 도입 때 확인할 것 |
|---|---|---|
| `runAsNonRoot` | root 사용자 실행 | 이미지 USER와 파일 소유권 |
| `allowPrivilegeEscalation: false` | 실행 중 추가 권한 획득 | setuid 등에 의존하는 도구 |
| `capabilities.drop: [ALL]` | Linux capability | 앱에 정말 필요한 capability |
| `readOnlyRootFilesystem` | 이미지 filesystem 변경 | 임시 파일·캐시·로그 쓰기 경로 |
| `seccompProfile: RuntimeDefault` | runtime 기본 syscall 필터 | 앱 동작과 runtime 정책 |

`privileged`, hostPath, hostNetwork, Docker socket 마운트는 노드와의 경계를 약하게 만들 수 있다. 기본 해결책처럼 추가하지 않는다. Pod Security Admission 등으로 정책을 집행하더라도 애플리케이션 동작 검증이 필요하다. [SecurityContext](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/), [Pod security standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/) 참고.

## 진단 시 비밀 노출 줄이기

문제와 관련된 리소스, 시간 구간, 필드만 수집한다. 로그에는 토큰, 요청 본문, 사용자 식별자가 들어갈 수 있다. 화면이나 첨부 파일을 공유하기 전에 민감한 값을 제거하고, 삭제한 자리에는 값의 종류만 남긴다.

전체 kubeconfig 출력 대신 현재 context와 대상 서버를 확인한다. 전체 환경 변수 출력 대신 애플리케이션이 요구하는 키의 존재 여부만 확인한다. 인가를 확인할 때는 대상 작업을 직접 지정한다.

```bash
source labs/kubernetes/common.sh
require_lab
k auth can-i get pods
k auth can-i get pods/log
k auth can-i create pods/exec
k get deployment demo-api -o jsonpath='{.spec.template.spec.automountServiceAccountToken}{"\n"}'
k get deployment demo-api -o jsonpath='{.spec.template.spec.containers[0].securityContext}{"\n"}'
```

`can-i`가 yes여도 그 작업이 현재 업무에 필요하다는 뜻은 아니다. 실습 kubeconfig는 로컬 클러스터 관리자 자격 증명을 갖기 때문에 결과가 운영 최소 권한 검증을 대신하지 않는다.

## 확인 문제

읽기 전용 모니터링 도구에 `pods/exec`가 필요한가? 보통 상태와 로그 수집에는 별도의 exec 권한이 필요하지 않다. 도구가 실제로 실행하려는 API를 확인한 뒤 필요한 verb와 하위 리소스만 부여한다.
