# comhwal-tutor
Claude Code 기반 컴퓨터활용능력 1·2급 적응형 개인 과외 플러그인. 한국어, Windows Office 우선, 학생은 질문에 답하고 직접 실습한다.

**현재 상태: 0.1.0 개발용 프로토타입.** 필기 원본 문제 60개, 로컬 학습 기록, 교육 Skills, Excel 8개 주제의 구조 기반 실습 24종 및 별도 시연 파일, 읽기 전용 환경 점검 제공. 공식 전 범위 매핑, 실제 Office/Access 및 Computer Use 연동, 실기 종합 채점은 미완료. 합격을 보장하지 않는다.

## 개발 환경에서 시작
Python 3.10 이상, Claude Code 설치 및 로그인 필요. 실습은 Microsoft Excel이 있는 Windows 권장.
```sh
git clone https://github.com/winterholic/comhwal-tutor.git
cd comhwal-tutor
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
claude --plugin-dir ./plugins/comhwal-tutor
```
Claude Code에서 `/comhwal-tutor:start` 실행. 마켓플레이스 설치(개발 중, 실제 설치 검증 전): `/plugin marketplace add winterholic/comhwal-tutor`, `/plugin install comhwal-tutor@winterholic-education`.

학습 폴더는 학생이 선택하며 플러그인 캐시와 분리한다. 개인 파일을 대상으로 조작하지 않는다. 실습은 복제된 파일에서 수행한다. Python CLI는 프로젝트 외부에서도 명시적 작업 폴더를 지정해 실행할 수 있다.

## 설계
- [제품/아키텍처](docs/architecture.md)
- [작업 계획 및 검증 상태](docs/roadmap.md)
- [출처 및 오픈소스 후보](docs/sources.md)
- [교육 정책](plugins/comhwal-tutor/knowledge/pedagogy.md)
- [커리큘럼](plugins/comhwal-tutor/knowledge/curriculum.json)

MIT. 공식 기출문제나 유료 교육 콘텐츠를 복제하지 않는다. 예제는 자체 제작한다.

## Research and benchmarks
- [Upstream review](docs/upstream-review.md)
- [Official exam source register](docs/exam-scope.md)
- [Offline knowledge benchmark](benchmarks/README.md)

Office 환경 힌트: `python plugins/comhwal-tutor/tools/office_probe.py`. 실제 Office를 실행하지 않으며, Excel 구조 검사는 계산 결과·공식 시험 점수를 검증하지 않습니다.

학습 추천: `next` 명령은 대기 중인 실습, 복습 예정일, 선수 학습, 신규 학습, 자동 채점 미지원 주제를 고려합니다. 샘플 숙련도를 시험 합격 가능성과 동일시하지 않습니다.

추가 오프라인 기능: `mock-start` / `mock-answer` / `mock-finish` (급수별 미니 필기 진단, 공식 점수 아님). `access-practice` / `submit-access-sql` (1급 CSV 가져오기 + 공통 SQL 결과 검사, 실제 ACCDB 검사 아님).

필기 개념 카드 14개, 개념별 오답 관찰 및 선택 훈련: `concepts`, `lesson --concept ID`, `quiz --topic TOPIC --concept ID`. `mock-start --mode extended`는 학습 문제은행을 공유하는 40/60문제 진단이며 독립 모의고사는 아닙니다.

## Windows 개발용 실행 준비
[설치·실행 안내](docs/windows-setup.md) — 전용 Python 환경, 테스트 및 고정 작업 폴더를 사용하는 로컬 MCP 실행기. Claude 로그인 및 실제 Office 설치는 별도. [교육 품질 다중 턴 평가](benchmarks/tutor-eval.md)도 모델 실행 전 준비했습니다.

네이티브 Office 개발 검증: [Windows synthetic smoke](docs/native-office-gate.md). Excel 재계산·피벗 및 Access DAO 실험을 합성 자료로 수행하는 별도 스크립트이며 학생 답안 검사는 아닙니다.

분리 평가 문제 30개: `mock-start --mode independent` (2급 20문제, 1급 30문제). 공개된 자체 제작 평가은행이며 반복 응시·유사 개념으로 인한 제한이 있습니다.

Excel 실기 종합 진단: `practical-start` / `practical-submit --id ID --number N` / `practical-finish --id ID` (2급 5과제 25분, 1급 6과제 30분). 제출 시 구조 검사 결과를 고정하고 종료 후 공개. Access 및 공식 실기 배점은 미지원.

장기 학습 계획: `configure-study --minutes 45 --weekdays 1 3 5` / `study-plan`. Access SQL 6종 및 테이블·폼·보고서 수동 실습 가이드 3종 제공(실제 ACCDB 채점 아님).

피벗·매크로·VBA 수동 실습 3종: `excel-guide --topic excel.pivot` 등. 매크로 실행이나 보안 설정 변경은 하지 않습니다. 복습 일정은 1/3/7/14/30일 간격으로 조정되며 공식 숙련도를 뜻하지 않습니다.

수동 실습 자기보고: `report-guide --id ID --outcome needs-help --checks 1`. `learning-report`는 자동 채점, 공통 SQL, 자기보고, 최근 평가를 분리 집계합니다. 실제 Office 숙련도나 합격 가능성을 의미하지 않습니다.

[학습 데이터 보호 및 복구](docs/data-safety.md): 로컬 작업 단위 잠금, 명시적 상태 백업·복구(CLI 전용). 실습 파일은 별도 전체 폴더 백업 필요.

학생용 Windows 진입점: [시작 안내](docs/student-start.md). Check → Setup → Start로 분리하며 Start 전에는 Claude를 호출하지 않습니다.

[자동 채점기 감사](docs/grading-audit.md): 수식·원본 값·외부 연결·SQL 경계 데이터 반례 검사 강화.

교육 범위 보강: 자체 학습 문제 84개, 개념 카드 22종, 별도 평가 문제 30개. 2027년 AI 기초·윤리 항목은 공식 첨부파일 확인 전 잠정 보강으로 분리했습니다.

MCP 컨텍스트 경량화: 최근 평가 3건씩과 집계만 전달하고, 완료한 평가의 오답·결과는 assessment_review로 필요한 만큼 조회합니다. 기존 로컬 기록 및 CLI 전체 결과는 유지합니다.

[학생 파일럿 평가](docs/student-pilot.md): 별도 사전·사후 문제 44개, 동일 개념별 다른 문항, 급수·연도 필터와 기술적 점수 변화 비교. 총 자체 필기 문제 158개(학습 84, 일반 평가 30, 파일럿 44).

[교육 품질 비교 평가](benchmarks/tutor-eval.md): 24개 시나리오, 기본 Claude/플러그인 비교용 자료 및 실제 관측 근거 기반 채점 도구. 모델 실행은 별도.

[Claude 실행 전 감사 및 남은 검증 기준](docs/pre-claude-audit.md). 수동 실습 재개, Access 단계 추천, 개념 복습 추천 개선 및 오프라인 저장소·의존성 측정 추가.

문항 점검: 158개 자체 문제의 구조 검증 및 정답·해설 검토, 일반 문제 선택지 셔플, 사전·사후 22개 세부 기술 쌍(v2). 공식 출제 범위와 난이도 동등성은 별도 검증 대상입니다.

실기 및 MCP 경계 감사: 제한된 XLSX 스냅숏 검사, XML 복잡도 제한, SQL 실행 제한과 정렬 반례, 입력 타입 엄격 검사. 실제 Office 검증은 별도.

[설치 재현성 및 의존성 잠금](docs/dependency-lock.md): Python 3.11 x64 고정 버전 환경, 설치 검증 표시, 시작 전 소스·의존성 확인. 패키지 파일 해시 및 라이선스 최종 심사는 별도.

[난이도별 학습](docs/difficulty-progression.md): 기초 84문제, 응용·추론 44문제, 일반 평가 30문제, 사전·사후 44문제(총 202개). 기존 평가은행 유지, 난이도별 추천 및 선택 지원.

[종합 실기](docs/integrated-practice.md): Excel 보고서형 4종 및 Access 복합 SQL 3종 추가, 급수별 선수 학습 추천. 기존 모의평가 구조는 유지합니다.

[오프라인 설치 및 무결성 검사](docs/offline-install.md): 플랫폼별 wheel SHA-256 검증, 해시 기반 설치 및 라이선스 검토 증거 수집. 배포 승인과 별개.
