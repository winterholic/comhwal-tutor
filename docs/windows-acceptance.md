# Windows 실사용 전 검증 체크리스트
개발 프리뷰 0.1.0. 이 문서는 작업 순서이며 통과 보고서가 아니다. 실제 Windows/Claude/Office의 성공 여부를 CI 또는 등록 여부로 대체하지 않는다.

## A. 준비 및 설치 (개발자)
1. 신뢰할 수 있는 checkout의 정확한 commit SHA를 기록한다. 최신 Windows/Linux CI에서 테스트 및 Windows offline Setup 성공을 확인한다. CI artifact의 preflight-report.json은 정적 범위, 프롬프트 바이트, 고정 런타임 확인 자료다.
2. 한국어 Windows, Python 3.11 x64, Claude Code 설치 및 로그인, 데스크톱 Excel/Access의 설치·라이선스를 직접 확인한다. 실제 Office 버전·비트수·언어 및 Windows 빌드를 기록한다. 개인정보, 토큰, 실제 학습 파일을 기록하지 않는다.
3. 개인 문서와 분리한 새 합성 학습 폴더에서 student-windows.ps1의 Check → Setup → Check를 실행한다. 기존 폴더에 덮어쓰거나 조직 보안 정책을 해제하지 않는다. 오프라인 설치 시 신뢰된 별도 해시를 확인한다.
4. Check의 setup_verified=true는 Setup/의존성/코드 동일성에 관한 증거일 뿐이다. Office/Claude 검증값으로 해석하지 않는다.

## B. 실제 Claude 연결 검증
- Start로 Claude 실행. /comhwal-tutor:start 호출 후 올바른 플러그인 및 workspace-bound MCP가 표시되는지 확인. 다른 MCP/전역 설정 추가 금지.
- 2급 필기 및 실기, 1급 필기 및 실기는 각각 별도 새 합성 작업공간에서 시험. 급수·단계·날짜 확인, 불필요한 CLI 노출 없이 한 번에 한 과제.
- 필기: 일반 퀴즈에서 힌트 요청, Claude 종료/재시작, 힌트 보존 및 assisted 결과 확인. 실제 선택지만 제출.
- Excel: 별도 시연과 실습 생성, 학습자가 직접 입력 후 저장/닫기, 구조 검사 결과 확인. 실제 Office 재계산/시각 결과와 구조 증거는 구별.
- Access: 생성 CSV로 연습 DB 작성, 제한된 SELECT 제출, portable 결과가 native mastery로 표시되지 않는지 확인.
- 안내형 과제: 피벗 또는 Access 폼 중 하나에서 체크포인트 저장, 재시작, 미완료 항목 코칭 및 학습자 확인 보고. 자동 완료 금지.
- 모의시험: 힌트/기존 답안 조회 차단, 종료 후 오답 리뷰. 결과 수치는 샘플 점수로만 표현.
- 실제 교육 품질: benchmarks/tutor-eval.md의 development/holdout 패킷과 사람이 확인한 평가 근거. 모델 및 실행 설정과 실제 도구 호출 수·입력/출력 토큰(측정 가능한 경우)을 기록. 미측정 값은 null, 합성 테스트 결과와 혼합하지 않는다.

## C. 별도 네이티브 검증
[native Office gate](native-office-gate.md)와 [provider preflight](office-integration-preflight.md)에 따른 격리된 합성 실험만 수행. Office 시험용 계정에서 개인 문서를 닫고 synthetic smoke를 실행한다. upstream 서버 자동 등록 금지. 실제 Excel 파일 구조 비교, Access 폼/보고서/이벤트 동작은 별도 확인한다. 매크로·외부 링크 활성화, 보안 정책 변경, 학생 ACCDB 자동 오픈 금지.

## D. 결과 기록 (필요시 로컬 보관)
각 항목은 pass / fail / unavailable / not-run과 재현 가능한 증거를 기록한다. 실제 실행하지 않았다면 not-run. 환경 차이와 실패 사항을 별도 기록. 정식 공개 배포 전 공식 출제 범위, 저작권·의존성 라이선스·보안, 실제 학습자 평가 및 네이티브 격리 정책 검토가 남아 있다.
