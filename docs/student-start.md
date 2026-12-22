# 학생용 Windows 시작 안내 (개발 프리뷰)
이 단계는 공개 배포용 설치 프로그램이 아니다. 신뢰할 수 있는 저장소 체크아웃, Windows PowerShell, Python 3.11 x64, Claude Code 설치 및 로그인, 실기용 Office가 필요하다. 처음 한 번만 개발자가 설치를 도와주는 방식이다.

```powershell
.\scripts\student-windows.ps1 -Action Check
.\scripts\student-windows.ps1 -Action Setup
.\scripts\student-windows.ps1 -Action Start
```

기본 학습 폴더는 사용자 홈 아래 comhwal-learning이다. 필요하면 세 명령에 동일한 -Workspace 경로를 지정한다. Check는 설치 여부 힌트만 출력하며 모델 호출, 파일 생성, Office 실행을 하지 않는다. Setup은 로컬 Python 환경을 구성하고 테스트를 실행한다. Start만 Claude를 실행하며 사용량이 발생할 수 있다. Claude 창에서 /comhwal-tutor:start 를 한 번 실행한 뒤부터는 대화와 실습으로 진행한다. 기존 학습 기록은 유지한다. 쉬었다 돌아와도 진행 중인 과제와 힌트 단계는 그대로 이어진다. 기한이 지난 시간제 평가는 종료 후 기록을 확인한다. 학습 리포트의 활동 건수는 실제 공부 시간이나 합격 가능성이 아니다.

스크립트 실행이 조직 정책으로 막히면 관리자에게 문의한다. 보안 정책 해제, 관리자 권한 실행, 자동 Office 설치, 로그인 정보 수집은 하지 않는다. 실제 한국어 Windows에서 설치/실행 및 Office 연동 검증은 아직 필요하다. 개발자 상세 안내: [windows-setup.md](windows-setup.md).

Setup은 고정 버전 가상환경을 사용하며 테스트 완료 표시를 남긴다. 코드·패키지가 달라지면 Start가 중단되므로 Setup을 다시 실행한다. 기존 학습 파일은 유지한다.

개발자가 검토한 오프라인 wheel 묶음이 있다면 Setup에 -Wheelhouse 및 -ManifestSha256을 함께 지정할 수 있다. [오프라인 설치 안내](offline-install.md).

개발자가 첫 실제 사용 전에 [Windows 검증 체크리스트](windows-acceptance.md)를 수행한다. 정식 배포나 Office 자동 채점을 보장하는 단계가 아니다.
