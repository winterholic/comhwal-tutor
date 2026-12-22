# 실사용 검증 및 배포 증거 기록

2026-12-22 KST. 이 문서는 실행 양식이지 통과 보고서가 아니다. 현재 모든 실환경 항목은 **not-run**이다. 최신 portable CI는 별도 증거다. 진행 단위는 2급 학습 프리뷰 → 1급 실습 → 교육 비교/파일럿으로 나누되, 정식 배포 보류를 해제하지 않는다.

## Portable CI 기준점 (실기기 검증과 별도)

2026-12-22, [99a2598 CI](https://github.com/winterholic/comhwal-tutor/actions/runs/50939752799): Windows/Linux 각 251개 통과, Windows 오프라인 Setup/Check와 모의 launcher 계약 통과. 기존 105e462 CI도 양쪽 통과. 552개 필기 문항, 127개 독립 계산/논리 정답 검증. 실제 모델 호출 0; 아래 A/B/C/D 상태는 이 증거로 갱신하지 않는다.

첫 개발자 실기기 진행 순서는 [preview handoff](preview-handoff.md)를 따른다.

## 공통 기록

개인 문서와 분리된 합성 작업공간을 사용한다. 각 실행은 다음 필드를 로컬 기록으로 남긴다.

| 필드 | 값 |
|---|---|
| checkout SHA / 실행일(KST) | 미기록 |
| Windows 빌드 / 언어 / Python | 미기록 |
| Claude Code 버전 / 모델 / 설정 식별자 | 미기록 |
| Excel/Access 버전·언어·비트수 | 미기록 |
| 테스트용 작업공간 식별자(비식별) | 미기록 |
| CI URL 및 preflight 증거 | 미기록 |

상태는 pass / fail / unavailable / not-run만 사용. pass는 직접 관찰한 결과와 증거 위치가 있을 때만 기록한다. 실제 측정하지 않은 사용량, 시간, 오류 수는 null. 로그·학습 기록·개인 경로·계정·키·정답 파일은 git에 넣지 않는다.

## A. 첫 학습 프리뷰 (개발자 실행)

상세 명령과 안전 경계: [Windows acceptance](windows-acceptance.md), [student start](student-start.md).

| ID | 실행 | 관찰해야 할 결과 | 상태 |
|---|---|---|---|
| A01 | Check → Setup → Check | 고정 런타임 확인, Claude/Office 미실행 | not-run |
| A02 | Start 및 /comhwal-tutor:start | 실제 플러그인 로딩, 올바른 workspace MCP, 한 과제만 제공 | not-run |
| A03 | 2급 필기 정답/오답/힌트 | 정답 노출 방지, 오답 이유 설명, 보조 성공 구분 | not-run |
| A04 | Claude 종료 후 동일 workspace 재시작 | 기존 과제 및 힌트 단계 유지 | not-run |
| A05 | Excel 시연과 별도 연습 파일 | 실제 Excel에서 열고 직접 편집, 저장/닫기 후 제한된 구조 평가 | not-run |
| A06 | 제한 시간 진단 | 진행 중 정답 및 힌트 차단, 종료 후 리뷰 | not-run |
| A07 | 집중 학습 및 복습 | 제약된 학습 계획과 취약점 유지, 완료 과제 불필요 반복 방지 | not-run |

CI의 합성 launcher 계약 테스트는 A02의 실제 Claude 검증을 대체하지 않는다. 학습 재개 및 7일 활동 리포트도 실제 모델이 적절히 설명하는지 A04/A07에서 확인한다.

A01~A07의 실패는 별도 문제로 기록하고 재현한다. 통과해도 공개 출시나 학습 효과를 증명하지 않는다.

## B. 1급·네이티브 검증

[Native Office gate](native-office-gate.md) 및 [provider preflight](office-integration-preflight.md)를 먼저 읽는다. 매크로 활성화, Trust Center 완화, 임의 학습자 ACCDB 자동 열기, upstream 도구 전역 등록은 금지.

| ID | 실행 | 관찰해야 할 결과 | 상태 |
|---|---|---|---|
| B01 | synthetic smoke: Excel | 재계산 및 피벗 기대 결과 확인, 생성물 정리 | not-run |
| B02 | synthetic smoke: Access DAO | 격리 DB 생성, 제한된 SELECT 결과, 종료/정리 | not-run |
| B03 | 1급 일반 SQL 실습 | portable 결과와 native 평가 구분 | not-run |
| B04 | 실제 Access 폼·보고서 가이드 | 학생 확인과 자동 채점 구분, 체크포인트 복구 | not-run |
| B05 | 실제 Excel 파일 portable 비교 | 알려진 맞음/틀림/미확인 파일의 구조 및 실제 결과 비교 | not-run |
| B06 | 네이티브 공급자 격리 설계 및 검증 | 시작 효과, 활성 콘텐츠, 경로, 시간 초과, 프로세스 종료 검증 | not-run |

B01/B02가 통과해도 B05/B06이나 실제 학생 파일 채점 권한을 자동 승인하지 않는다.

## C. 교육 품질

[28개 비교 시나리오](../benchmarks/tutor-eval.md)를 같은 모델·설정·실행 방식에서 raw/plugin 쌍으로 실행. development 16개로 개선하고 holdout 12개는 정책 변경 없이 별도 평가. 핵심 위반은 평균점수와 별개로 실패 처리한다. 실제 토큰/시간 측정값만 기록한다. [학생 파일럿](student-pilot.md)은 사전·사후 점수와 사용량, 실제 시간, 독립 실습 성공을 분리하고 인과적 학습 효과를 단정하지 않는다.

첫 개발자 연습은 A03/A05/B03에서 각각 오답, 추가 힌트, 재시도를 포함한다. 시험 모드와 일반 학습 모드를 혼합하지 않는다.

## D. 배포 전 남은 조건

| 조건 | 현재 |
|---|---|
| 공식 2024–26 및 2027–29 상세 PDF 확보/행 단위 매핑 | 미완료 |
| 실제 설치 및 모델 교육 품질 검증 | not-run |
| 지원한다고 명시한 native 범위의 실제 검증 | not-run |
| 독립 문항 감사 및 학습 파일럿 | 미완료 |
| 배포 아티팩트 출처·취약점·라이선스 검토 | 미완료 |

지원 범위를 줄이는 결정은 명시적으로 문서화하고 검증되지 않은 기능을 지원한다고 표시하지 않는다. 배포 승인 전 증거를 다시 검토한다.

## 결과 레코드 예시 (빈 양식)

```json
{
  "check_id": "A03",
  "status": "not-run",
  "revision": null,
  "evidence": null,
  "expected": "오답 피드백과 힌트 보조 여부가 구분됨",
  "observed": null,
  "duration_seconds": null,
  "input_tokens": null,
  "output_tokens": null,
  "limitations": []
}
```
