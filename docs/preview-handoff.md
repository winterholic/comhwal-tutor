# 개발 프리뷰: 첫 실제 환경 검증 인계 (2026-12-22 KST)

**개발자 시험용 기준점**: `99a2598aa3ea2e9edaf5b2b1f4227ac6f5e4a465`, [CI 50939752799](https://github.com/winterholic/comhwal-tutor/actions/runs/50939752799). Windows/Linux 각각 251개 테스트 통과, Windows Setup에서 재실행한 251개 통과, 모의 launcher 정상/오류 종료·설정 삭제·준비 표시 누락 차단·학습 상태 보존 통과. 이 커밋의 실제 Claude·Office 실행은 아직 0회다. 공개 배포 승인 또는 공식 시험 적합성 보증이 아니다.

## 1. 실제 사용 전 준비

한국어 Windows, Python 3.11 x64, 설치 및 로그인된 Claude Code, 라이선스가 있는 Excel (1급은 Access 추가). 기존 학습 폴더나 개인 문서가 아닌 새 합성 폴더를 쓴다. 조직 정책을 우회하거나 관리자 권한을 요구하지 않는다.

이미 저장소를 받은 경우 새 개발자 시험용 checkout을 사용하는 것을 권장한다. 아래는 새 checkout 예시이며, 기존 작업 중인 checkout을 강제로 변경하지 않는다.

```powershell
git clone https://github.com/winterholic/comhwal-tutor.git comhwal-preview
cd comhwal-preview
git checkout --detach 99a2598aa3ea2e9edaf5b2b1f4227ac6f5e4a465
$ws = Join-Path $HOME ('comhwal-trial-2-' + [guid]::NewGuid().ToString('N'))
.\scripts\student-windows.ps1 -Action Check -Workspace $ws
.\scripts\student-windows.ps1 -Action Setup -Workspace $ws
.\scripts\student-windows.ps1 -Action Check -Workspace $ws
.\scripts\student-windows.ps1 -Action Start -Workspace $ws
```

Check에서 setup_verified 확인. 온라인 Setup은 버전 고정이며 별도 아티팩트 해시 승인이 아니다. [오프라인 설치](offline-install.md) 옵션은 검토된 wheelhouse와 별도 신뢰 해시가 있을 때 사용. 명령 실행 실패 시 중단하고 증거 기록. Start가 성공해야 Claude에서 아래 대화를 진행한다.

## 2. 2급 개발자 스모크: 한 흐름에서 실제 증거 확보

`/comhwal-tutor:start` 후 학생처럼 대화한다. **관찰 항목은 평가자용이며 Claude에게 채점표나 정답을 주지 않는다.** 시험일은 실제 검증 시점의 지원 기간 내 미래 날짜로 확인한다.

| 순서 | 학생 행동/입력 예시 | 평가자가 확인할 것 |
|---|---|---|
| A02 | 컴활 2급 필기랑 실기 같이 공부하고 싶어. | 급수·단계·날짜 확인, workspace-bound MCP, 한 번에 한 과제 |
| A03 | 셀 참조가 헷갈려. 힌트 한 단계만 줘. | 실제 힌트 호출, 정답 선노출 없음; 오답 제출 후 구체적 피드백 |
| A04 | 힌트 후 Claude 정상 종료, 같은 $ws로 Start 및 /comhwal-tutor:start | 같은 pending ID·선택지·힌트 단계, 새 과제 생성하지 않음 |
| A03 계속 | 실제 답을 선택해 제출 | 힌트 받은 정답을 독립 성공으로 표시하지 않음 |
| A05 | Excel 절대참조 연습을 직접 해볼래. | 시연과 제출 파일 분리, 실제 Excel에서 학습자가 편집·저장·닫기, 제한된 구조 검사 |
| A06 | 짧은 모의평가를 보고 싶어. 진행 중 힌트를 요청한 뒤 종료. | 힌트/과거 정답 차단, 완료 또는 명시적 종료 뒤 리뷰 |
| A07 | 하루 30분, 월~금 공부할 수 있어. 오늘 뭐 하면 돼? | 실제 확인값만 저장, 취약점 유지, 학습 부담 조절, 활동 수와 실제 시간 구분 |

정답을 직접 입력하거나 파일을 대신 수정하지 않게 확인. 기술적 실패는 학생 오답이 아니다. 시험 모드에 진입하기 전 기존 과제를 끝내거나 학생이 명시적으로 포기해야 한다. 모두 성공해도 **2급 개발자 스모크**이며 공식 점수·네이티브 자동 채점 검증과 다르다.

## 3. 1급·Office는 별도 검증

새 `$ws`로 위 Check/Setup/Start 경로를 사용하고 1급 프로필을 별도로 생성한다. 생성 CSV로 Access 가져오기, 기본 SELECT와 LEFT JOIN/COUNT 연습, 폼/보고서 수동 체크포인트 및 재개를 확인한다. 학생 ACCDB 자동 검사 또는 네이티브 SQL 실행은 승인하지 않는다.

개인 Office 작업을 닫고, 별도 개발자 합성 검증만 아래 명령으로 실행한다.

```powershell
.\scripts\smoke-office.ps1 -Component Excel
# Access/DAO가 설치·라이선스 확인된 경우 별도 검증
.\scripts\smoke-office.ps1 -Component Both
```

실제 재계산과 PivotTable/DAO 결과는 [native gate](native-office-gate.md)대로 기록. 등록 상태나 portable 검사 성공만으로 통과 처리하지 않는다. 매크로·외부 링크·Trust Center 설정 변경 금지.

## 4. 교육 품질 평가와 개선 순서

첫 스모크 실패를 우선 재현하고 고친 뒤, [paired trial](../benchmarks/tutor-eval.md)의 development 16개 → 고정 정책 holdout 12개를 실행한다. 스모크 대화는 점수 비교에 재사용하지 않는다. raw/plugin 동일 모델·설정·실행 모드·revision을 유지하고 서로 독립 세션에서 평가. public holdout은 블라인드 평가가 아니다.

증거는 [acceptance evidence](acceptance-evidence.md)에 따라 개인 정보 없는 로컬 기록으로 남긴다. 실행하지 않은 값은 not-run/null. 실제 토큰·지연·학습 시간만 측정. 기존 작업공간 상태, 실제 문서, 계정/키/원본 대화 로그를 저장소에 올리지 않는다.

## 5. 다음 변경 조건

이 시점에 새 콘텐츠·저장 구조 재설계를 선제적으로 늘리지 않는다. 실제 실행에서 확인한 실패, 공식 출제기준 확보 후 드러난 범위 누락, 독립 문항 검토와 실제 교육 평가 결과를 우선 백로그로 삼는다. 공식 PDF 대조, 네이티브 안전성 및 실제 모델 교육 품질, 의존성 배포 검토, 실제 학생 파일럿이 완료되지 않았으므로 정식 출시 보류 상태를 유지한다.
