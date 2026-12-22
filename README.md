# comhwal-tutor

Claude Code에서 공부하는 한국어 컴퓨터활용능력 1·2급 적응형 개인 과외 플러그인. 학생이 직접 문제를 풀고 Excel/Access를 실습하며, 튜터는 답을 대신 입력하지 않고 설명·힌트·피드백·복습을 제공한다.

**0.1.0 개발 프리뷰 · 정식 배포 보류.** 실제 Claude Code 및 데스크톱 Office 검증, 공식 출제기준 전체 대조, 학습 효과 검증이 끝나지 않았다. 합격 보장 또는 공식 시험 채점 도구가 아니다.

## 무엇을 할 수 있나

- 급수·필기/실기·시험일과 학습 가능 시간에 맞춘 학습 경로, 핵심 집중/표준 학습 및 간격 반복 복습.
- 필기 개념 설명, 난이도별 원본 문제, 선택지별 오답 교정, 단계별 힌트, 학습용 및 별도 문제은행 기반 종합평가.
- Excel 시연 파일과 별도 실습 파일 생성, 제한된 수식·값·워크북 구조 검사, 시간 제한 진단.
- 1급 Access 공통 SQL 결과 검사 및 테이블·폼·보고서 등 직접 수행 가이드. 실제 ACCDB 자동 채점은 지원하지 않는다.
- 학습 기록 로컬 저장, 진행 재개, 최근 7일 학습 활동 및 개념별 증거 리포트, 명시적인 상태 백업/복구.

## 개발 프리뷰 시작 (Windows)

준비물: 신뢰할 수 있는 Git checkout, Windows PowerShell, Python 3.11 x64, 설치 및 로그인된 Claude Code, 실기용 데스크톱 Excel(1급은 Access도 필요). Claude 사용량과 Office 라이선스는 별도다. 초기에는 개발자 도움을 권장한다.

```powershell
git clone https://github.com/winterholic/comhwal-tutor.git
cd comhwal-tutor
.\scripts\student-windows.ps1 -Action Check
.\scripts\student-windows.ps1 -Action Setup
.\scripts\student-windows.ps1 -Action Start
```

Claude Code에서 `/comhwal-tutor:start`를 한 번 실행하고 대화로 학습을 시작한다. Check는 읽기 전용이고 Setup은 Claude를 호출하지 않는다. Start만 모델을 실행한다. 기본 학습 폴더는 홈 디렉터리 아래 `comhwal-learning`이며, 다른 위치를 쓸 경우 세 명령에 동일한 `-Workspace`를 지정한다. 업데이트 후에는 Setup을 다시 실행할 수 있다. 개인 Office 문서는 사용하지 않는다.

- [학생용 시작 안내](docs/student-start.md) · [설치 상세](docs/windows-setup.md) · [오프라인 설치](docs/offline-install.md)
- [실제 Windows 검증 체크리스트](docs/windows-acceptance.md) · [검증 결과 기록 양식](docs/acceptance-evidence.md) · [첫 실기기 검증 순서](docs/preview-handoff.md)

마켓플레이스 설치는 개발 중이며 실제 설치 성공은 검증되지 않았다. 전역 설정 변경이나 보안 정책 해제를 요구하지 않는다.

## 콘텐츠와 검증 현황

다음 수치는 2026-12-22 KST, [기준 커밋 99a2598](https://github.com/winterholic/comhwal-tutor/commit/99a2598aa3ea2e9edaf5b2b1f4227ac6f5e4a465)의 [Windows/Linux CI](https://github.com/winterholic/comhwal-tutor/actions/runs/50939752799)에서 확인한 스냅샷이다. 최신 실행은 CI의 preflight-report.json과 로그를 확인한다.

| 항목 | 기준 스냅샷 |
|---|---:|
| 자체 필기 문항 (학습·평가 포함) | 552 |
| 독립 계산·논리 정답 검증 | 127 |
| 필기 개념 | 70 |
| Excel 생성 실습 변형 | 98 |
| 공통 SQL 실습 변형 | 9 |
| 수동 Office 실습 가이드 | 21 |
| 단계별 필기/실기 힌트 및 가이드 코칭 | 210 / 321 / 90 |
| 자동화 테스트 | Windows/Linux 각 251 통과 |

2024–26년 외부 후보 자료의 함수 목록 기준으로 구조 검사형 실습에서 1급 133/137, 2급 82/82개 함수가 관찰됐다. 1급 나머지 네 배열 함수는 가이드로만 제공한다. 이는 공식 출제 범위, 실제 재계산 검증, 학생 숙련도 또는 합격률이 아니다. 2027–29 개편 관련 일부 보강은 잠정 범위로 분리된다.

| 검증 | 상태 |
|---|---|
| Windows/Linux Python·MCP 자동화 | 기준 CI 통과 |
| Windows 오프라인 Setup/Check 및 모의 실행 계약 | 기준 CI 통과 (실제 Claude/Office 미실행) |
| 실제 Claude 설치·모델 교육 평가 | 미실행 |
| 실제 Excel/Access 네이티브 동작 | 미실행 |
| 공식 출제기준 전체 대조 | 미완료 |
| 실제 학생 파일럿 | 미실행 |

## 개발자

Python 3.11 환경과 고정 의존성 설치 방법은 [dependency lock](docs/dependency-lock.md)을 따른다. 실환경 확인 전에는 합성 자료와 portable 테스트를 사용한다.

```sh
python -m unittest discover -s tests -v
python scripts/preflight_report.py
```

- [아키텍처](docs/architecture.md) · [로드맵](docs/roadmap.md) · [커리큘럼](plugins/comhwal-tutor/knowledge/curriculum.json) · [학습 전략](docs/curriculum-strategy.md)
- [공식 시험 범위 및 출처](docs/exam-scope.md) · [실기 범위](docs/practical-scope-gaps.md) · [출처/외부 후보](docs/sources.md)
- [교육 정책](plugins/comhwal-tutor/knowledge/pedagogy.md) · [모델 비교 평가](benchmarks/tutor-eval.md) · [학생 파일럿](docs/student-pilot.md)
- [자동 채점 감사](docs/grading-audit.md) · [데이터 안전](docs/data-safety.md) · [Office 검증](docs/native-office-gate.md) · [Claude 실행 전 감사](docs/pre-claude-audit.md)
- [배포·검증 증거 기록](docs/acceptance-evidence.md) · [벤치마크](benchmarks/README.md)

## 라이선스와 한계

MIT. 예제는 자체 제작하며 공식 기출문제·유료 강의·실제 학습자 기록을 저장소에 복제하지 않는다. 외부 Office 도구는 자동 설치·등록하지 않는다. 실습 파일 구조 검사와 실제 Office 동작·공식 실기 배점은 구별한다. 플러그인 권한을 무제한으로 부여하지 않으며 학습 데이터는 명시적으로 선택한 로컬 작업공간에서 관리한다.
