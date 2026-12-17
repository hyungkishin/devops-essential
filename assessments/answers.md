# 자기 점검 해설

정답의 표현은 달라도 된다. 아래 판단 근거를 설명하고, 환경에 따라 달라지는 부분을 확인하는지가 기준이다. 문제는 [자기 점검](checkpoints.md)에 있다.

## 기초

1. 실제 배포 버전과 준비 상태, 실패 요청의 상태·본문·시각, 관련 의존성 로그가 필요하다. 빌드 성공은 실행 경로의 성공을 증명하지 않는다.
2. Tag는 이름이며 다른 이미지로 재지정할 수 있다. Digest는 이미지 내용 식별에 사용한다. 고정 후에도 보안 패치를 위해 새 digest로 갱신하고 재검증해야 한다.
3. 복원 가능한 시점, 키와 권한, 데이터 일관성, 대표 요청, 실제 복원 시간을 확인한다. 성공한 백업 작업만으로는 복원을 검증하지 못한다.
4. `500,000 × 0.001 = 500건`이다. 요청 기준이므로 실패 시간으로 바로 환산하지 않는다.
5. 충분하지 않다. 대상 볼륨 데이터, 의존성, snapshot·backup의 복원 가능성과 승인된 변경 범위를 확인한다.
6. Trace는 요청의 구간별 시간을 보여줄 수 있다. 계측·샘플링 누락과 실제 호출 위치를 확인하고 metric·log로 보완한다.

근거와 설명: [DevOps 기초](../docs/foundations/README.md).

## Linux

7. GNU grep은 일치 0, 일치 없음 1, 오류 2를 구분한다. 오류 출력과 종료 상태를 함께 처리한다.
8. Redirection은 왼쪽부터 적용된다. 앞의 것은 stderr도 파일로 향하고, 뒤의 것은 stderr가 기존 stdout을 참조한 뒤 stdout만 파일로 바뀐다.
9. 경로의 각 상위 디렉터리 execute/search 권한, 소유자·그룹·ACL을 확인한다. 파일 mode만으로 접근을 판단하지 않는다.
10. systemd의 restart 설정, supervisor, 컨테이너 restart 정책, Kubernetes controller 같은 관리 주체를 확인한다.
11. CPU 수, runnable task, uninterruptible sleep, I/O wait와 장치 지연을 함께 확인한다. Load는 CPU 사용률이 아니다.
12. available, swap 활동, 메모리 압력, OOM 기록과 컨테이너 limit을 확인한다. Page cache를 고려한다.
13. 같은 filesystem·mount를 보는지 확인한다. 권한으로 누락된 경로, 열린 삭제 파일, filesystem 메타데이터·예약 공간 등을 구분한다.
14. `df -i`, 사용자 quota, 파일시스템 read-only 상태와 권한을 확인한다. 바이트 여유와 inode 여유는 별개다.
15. TERM은 프로그램이 처리해 종료 작업을 수행할 수 있다. KILL은 처리할 수 없으며 정리 작업을 건너뛴다. 대상과 영향, 종료 대기 결과를 확인하고 선택한다.
16. GNU `tail -f`는 기본적으로 descriptor를 따르고, `-F`는 이름을 따라 재열기를 시도한다. Rotate 방식과 도구 구현을 확인한다.

근거와 명령: [Linux](../docs/linux/README.md).

## 네트워크

17. DNS는 이름 조회 단계다. 이후 라우팅·TCP·TLS·HTTP는 각각 실패할 수 있다.
18. Refused는 대개 RST나 명시적 거부를 받은 경우다. Timeout은 제한 시간 내 필요한 응답을 받지 못한 경우다. Listen 주소·port·경로·정책과 패킷을 확인하며 메시지 하나로 특정 장비를 지목하지 않는다.
19. 모순이 아니다. ICMP 처리 정책과 TCP 443 처리 정책이 다를 수 있다.
20. 접속 대상 신원 검증이 약해진다. 정확한 hostname·SNI·인증서 SAN·체인·시계·만료를 확인한다.
21. 응답을 만든 proxy의 로그와 upstream 연결·응답 시각을 확인한다. 상태 코드의 의미와 제품별 발생 조건을 구분한다.
22. 시도 횟수가 늘어나 하위 부하와 지연이 증폭될 수 있다. 한 계층에서 멱등 작업에 제한된 횟수·backoff·jitter를 적용하고 전체 deadline을 지킨다.
23. 경로의 MTU, overlay overhead, MSS, ICMP Packet Too Big 또는 fragmentation-needed 전달, 재전송을 확인한다. 임의로 MTU를 바꾸기 전에 크기별 재현을 비교한다.
24. 다르다. Namespace, resolver, route, proxy, 정책과 신뢰 저장소가 달라질 수 있다. 실패가 일어난 위치에서 확인한다.

근거와 실습: [네트워크](../docs/networking/README.md).

## Kubernetes

25. API server가 요청을 처리하고 상태를 저장한다. 관련 controller가 필요한 객체를 만들고 scheduler가 node를 선택한다. Kubelet이 runtime과 협력해 container를 실행하고 상태를 보고한다.
26. Deployment와 ReplicaSet이 원하는 replica 수를 유지하기 때문이다. 선언된 상태를 바꾸지 않은 Pod 삭제는 일시적 효과다.
27. 아니다. Scheduler events에서 자원 부족, taint, affinity, PVC 등 실제 제약을 확인한다. ResourceQuota 초과는 보통 admission에서 Pod 생성을 거부하므로, Pod 자체가 없다면 workload의 생성 실패 events도 본다. Request를 낮추면 배치 밀도와 자원 경쟁이 달라진다.
28. Readiness 실패는 일반적인 Service 트래픽 대상으로부터 제외하는 데 쓰인다. Liveness 실패는 해당 컨테이너 재시작을 유발할 수 있다. Startup probe는 느린 초기화 동안 다른 probe 시작을 늦출 수 있다.
29. 일반적으로 CPU limit은 throttling으로 집행하고, 메모리 한도 초과에서는 OOM 종료가 발생할 수 있다. Exit 137만으로 원인을 확정하지 말고 상태·events·메트릭을 확인한다.
30. 가능하다. Pod phase와 readiness 조건은 다르다. 컨테이너가 실행 중이어도 요청을 받을 준비가 안 됐을 수 있다.
31. Service selector, Pod labels, EndpointSlice 주소·ready 조건을 연결해 확인한다. Port와 targetPort도 확인한다.
32. 같은 Pod 내 해당 컨테이너의 직전 종료 인스턴스 로그가 필요할 때 쓴다. Pod 삭제·로그 회전·runtime 보존 범위에 따라 조회하지 못할 수 있다.
33. 외부 ConfigMap·Secret 객체의 내용, DB schema·데이터, 외부 API의 부작용은 일반적인 Deployment revision rollback 대상이 아니다.
34. Base64는 되돌릴 수 있는 인코딩이다. 저장 시 암호화, RBAC, API·노드 접근 통제와 별개다.
35. 아니다. 사용하는 네트워크 구현의 정책 지원, selector와 ingress·egress 규칙, 실제 출발지에서의 허용·거부 결과를 검증해야 한다.
36. HPA는 지표와 여유 자원이 있어야 증설할 수 있다. PDB는 모든 장애나 workload rollout을 막지 않는다. 여러 replica도 같은 node나 zone에 몰리면 함께 실패할 수 있다.

근거와 적용 조건: [Kubernetes](../docs/kubernetes/README.md).
