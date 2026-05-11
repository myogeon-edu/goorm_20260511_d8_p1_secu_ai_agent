# Sentinel AI Security Platform (Phase 1 MVP)

LLM·AI Agent용 **런타임 보안 게이트웨이**의 1단계 구현입니다. **규칙·정책이 기본**이고, 필요할 때만 **옵션으로 LLM**을 붙일 수 있습니다.

## 기능 요약

| 영역 | 내용 |
|------|------|
| Prompt 보안 | 정제, 주입 패턴 탐지, 위험도·분류(safe / suspicious / malicious), 정책에 따른 차단 |
| Tool 보안 | YAML 정책(허용 도구, 차단 액션, 승인 필요), 위험 문자열·args 검사 |
| 감사 | SQLite에 요청·판정 기록(append-only 설계) |
| 대시보드 | React 기반 집계·차트·감사 조회 |
| 옵션 AI | OpenAI 호환 API로 위험도 보조(환경 변수로만 활성화) |

## 디렉터리 구조

```text
day_8/
  backend/          # FastAPI + SQLAlchemy
  frontend/         # Vite + React 18 + TypeScript
  policies/         # 에이전트별 YAML 정책
  .env.example      # 환경 변수 예시(백엔드용)
```

## 사전 요구 사항

- **Python 3.12+** 권장(3.14 사용 시 `requirements.txt`의 유연한 버전으로 휠 설치).
- **Node.js 20+** 권장(Vite 6 기준).

## 백엔드 실행

```powershell
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

- API 베이스: `http://127.0.0.1:8000`
- 헬스: `GET http://127.0.0.1:8000/health`

선택: `backend` 폴더에 `.env`를 두고 [`.env.example`](.env.example)을 참고해 `DATABASE_URL`, `CORS_ORIGINS`, `AI_*` 등을 설정합니다.

### 데이터베이스

기본값은 **SQLite** `sqlite:///./sentinel.db`입니다. `uvicorn`을 `backend`에서 실행하면 보통 `backend/sentinel.db` 파일이 생성됩니다.  
미리 넣은 샘플 데이터는 없으며, **API 호출 시마다** 감사 테이블에 이벤트가 쌓입니다.

## 프론트엔드 실행

```powershell
cd frontend
npm install
npm run dev
```

기본 주소는 `http://localhost:5173`입니다. `vite.config.ts`의 프록시가 `/api`를 백엔드 `8000`으로 넘기므로, **백엔드와 프론트를 동시에** 띄운 뒤 사용합니다.

## 주요 API

| 메서드 | 경로 | 설명 |
|--------|------|------|
| `POST` | `/api/v1/prompt/analyze` | 프롬프트 분석·위험도·차단 여부 |
| `POST` | `/api/v1/tool/execute` | 툴 호출 검증(실제 외부 호출 없음, 게이트만) |
| `GET` | `/api/v1/audit/events` | 감사 이벤트 목록(필터·페이지) |
| `GET` | `/api/v1/dashboard/summary` | 대시보드용 집계 JSON |

요청·응답 스키마는 `backend/app/schemas.py`를 참고하면 됩니다.

## 정책 파일 (`policies/`)

에이전트 ID별로 `*.yaml`을 둡니다. 예: `allowed_tools`, `blocked_actions`, `requires_approval`, `block_on_suspicious` 등.  
파일을 수정하면 서버가 **mtime 기준으로 다시 로드**합니다.

## 옵션 LLM

`AI_ENABLED=true` 이고 `OPENAI_API_KEY`가 설정된 경우에만 외부 호출이 가능합니다. 키가 없거나 꺼 두면 **전부 규칙 경로**만 사용합니다.  
세부 동작은 `backend/app/services/ai_optional.py`와 `.env.example` 주석을 참고하세요.

## 라이선스·명세

본 저장소는 교육·프로토타입용 MVP입니다. 엔터프라이즈 명세(OPA, Postgres, SIEM 등)는 이후 단계에서 확장할 수 있도록 모듈을 나누어 두었습니다.
