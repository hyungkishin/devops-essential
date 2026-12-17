# 데이터 수명과 설정 반영

Pod의 교체 수명과 데이터의 보관 수명을 별도로 정한다. 컨테이너를 다시 띄웠다는 사실만으로 데이터가 보존되거나 설정이 올바르게 반영되었다고 판단하지 않는다.

## 저장소의 책임

| 구성 | 무엇을 표현하는가 | 삭제·교체 때 확인할 것 |
|---|---|---|
| 컨테이너 writable layer | 컨테이너의 임시 변경 | 컨테이너 교체 후 지속성을 기대하지 않음 |
| `emptyDir` | Pod 수명 동안 공유할 임시 데이터 | 컨테이너 재시작과 Pod 삭제의 차이 |
| PVC | 필요한 스토리지 크기·접근 방식의 요청 | binding 상태, StorageClass, 실제 소비자 |
| PV | 클러스터가 관리하는 스토리지 자원 | reclaim policy와 실제 backend |
| StorageClass | 프로비저닝 방식과 정책 | CSI 드라이버, topology, binding mode |
| CSI 드라이버 | 스토리지 시스템과의 연동 | attach·mount 지원과 장애 로그 |

`ReadWriteOnce`는 일반적으로 한 노드에서 read-write로 마운트한다는 뜻이며 Pod 하나만 쓰도록 강제한다는 뜻과 다르다. 요구가 Pod 단위 배타성이라면 지원되는 드라이버와 `ReadWriteOncePod` 조건을 확인한다. [PersistentVolume](https://kubernetes.io/docs/concepts/storage/persistent-volumes/) 참고.

PVC가 Pending이면 용량뿐 아니라 StorageClass 이름, 프로비저너, 접근 모드, topology와 `WaitForFirstConsumer`를 확인한다. 후자는 소비할 Pod의 배치 조건과 함께 볼륨을 결정하도록 binding을 지연시킬 수 있다. [StorageClass](https://kubernetes.io/docs/concepts/storage/storage-classes/) 참고.

## 삭제와 백업

reclaim policy가 Delete인 PV는 PVC 해제 이후 실제 스토리지 삭제로 이어질 수 있다. Retain은 수동 회수 절차가 필요하다. namespace 삭제도 안의 PVC를 삭제할 수 있으므로 데이터와 백업을 확인하기 전에는 실행하지 않는다.

백업은 복원으로 확인한다. 목표 복구 시점인 RPO, 복구 시간인 RTO, 암호화 키, 복원 권한, 애플리케이션 일관성을 함께 검증한다. 볼륨 snapshot 하나가 DB의 일관된 복원을 항상 보장하지는 않는다. 제품별 백업 방식과 쓰기 중단 또는 일관성 확보 조건을 확인한다.

실습은 ConfigMap 기반 정적 파일만 사용하며 PVC·CSI·snapshot·복원 동작을 검증하지 않는다. [볼륨 snapshot](https://kubernetes.io/docs/concepts/storage/volume-snapshots/)을 학습한 뒤 별도 폐기 가능한 저장소에서 복원 시험을 수행한다.

## ConfigMap 반영 방식

ConfigMap은 비밀이 아닌 설정에 사용한다. 환경 변수로 받은 값은 이미 실행 중인 프로세스에 자동 반영되지 않는다. 볼륨으로 투영한 값은 갱신이 전파될 수 있지만 애플리케이션이 파일을 다시 읽어야 하며 즉시 반영을 가정하지 않는다. `subPath` 마운트는 자동 갱신에 제약이 있다. [ConfigMap](https://kubernetes.io/docs/concepts/configuration/configmap/) 참고.

운영에서는 설정의 버전과 애플리케이션 버전을 연결한다. 가령 새 Pod가 새 설정을 읽도록 명세에 버전이 붙은 ConfigMap 이름을 사용하면 배포 단위를 구분하기 쉽다. 대신 오래된 설정 객체의 정리 정책이 필요하다. 같은 이름의 ConfigMap을 덮어쓰는 방식은 단순하지만 rollout history만으로 이전 설정 값을 복구할 수 없다.

## Secret 취급

Secret의 `data`가 base64라고 해서 암호화된 것은 아니다. API 접근 권한, 저장 시 암호화 설정, Pod에 제공되는 범위, 회전 절차를 함께 관리한다. `kubectl get secret -o yaml`, 환경 변수 전체 출력, kubeconfig 전체 출력은 문제 해결에 필요하지 않은 비밀까지 노출할 수 있다. [Secret](https://kubernetes.io/docs/concepts/configuration/secret/) 참고.

공개 예제에는 실제 Secret을 넣지 않는다. 저장소에서 지워도 커밋 기록이나 CI 로그에 남을 수 있으므로 노출되면 자격 증명을 폐기·회전하는 절차가 먼저 필요하다. 실습은 Secret 없이 실행된다.

## 읽기와 적용을 분리하기

```bash
source labs/kubernetes/common.sh
require_lab
k get configmap demo-api-content
k describe configmap demo-api-content
k get pvc
k get storageclass
k explain persistentvolume.spec.persistentVolumeReclaimPolicy
```

위의 ConfigMap에는 합성 응답 문자열만 있다. 실제 환경에서 `describe`로 데이터를 표시하기 전에도 민감한 값이 잘못 들어가 있지 않은지 고려한다.

변경 검토에서는 diff와 dry-run을 먼저 활용할 수 있다. 다만 dry-run 성공은 실제 볼륨 연결이나 애플리케이션 기동 성공을 보장하지 않는다. API 검증과 실행 결과는 별도 확인한다.

## 확인 문제

- Pod를 재시작하면 환경 변수로 주입된 ConfigMap 변경을 읽을 수 있지만, 기존 프로세스가 저절로 새 값을 읽는 것은 아니다.
- StatefulSet이라는 이유로 데이터를 백업하지 않아도 되는가? 아니다. 저장소·삭제·애플리케이션 오류에 대비한 복원 검증이 필요하다.
- rollout undo로 같은 이름의 ConfigMap 내용까지 복원되는가? 아니다. 이전 Pod template과 외부 설정·데이터의 복구 범위를 구분한다.
