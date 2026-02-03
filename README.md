# 💰 Smart Ledger - AI 스마트 가계부

EasyOCR을 활용한 영수증 자동 인식 기반 스마트 가계부 애플리케이션입니다.

## 주요 기능

### 📸 AI 영수증 인식
- EasyOCR을 사용한 한국어/영어 영수증 자동 인식
- 영수증에서 금액, 날짜, 가게명 자동 추출
- 추출된 정보 자동 입력 및 수동 수정 가능

### 📝 자산 관리
- 수입/지출 내역 저장 및 관리
- 카테고리별 분류 (식비, 교통비, 쇼핑 등)
- 내역 조회, 수정, 삭제 기능
- 기간별, 카테고리별 필터링

### 📈 시각화 리포트
- Plotly를 이용한 인터랙티브 차트
- 카테고리별 지출 분석 (파이 차트, 막대 차트)
- 일별 수입/지출 추이 그래프
- 월별/주별 통계 제공

### 💳 예산 관리
- 월별 예산 설정 기능
- 실시간 예산 진행률 표시
- 예산 초과 시 경고 알림
- 예산 사용 현황 게이지 차트

## 기술 스택

- **언어**: Python 3.11+
- **프레임워크**: Streamlit 1.32+
- **OCR 엔진**: EasyOCR (한국어/영어 지원)
- **데이터베이스**: SQLite (파일 기반)
- **시각화**: Plotly
- **이미지 처리**: Pillow
- **데이터 처리**: Pandas

## 프로젝트 구조

```
smart_ledger/
├── .streamlit/
│   └── config.toml          # Streamlit 설정
├── data/
│   └── ledger.db            # SQLite 데이터베이스
├── src/
│   ├── database.py          # 데이터베이스 관리 모듈
│   └── ocr_engine.py        # OCR 엔진 모듈
├── app.py                   # 메인 애플리케이션
├── requirements.txt         # 의존성 패키지
└── README.md
```

## 설치 및 실행

### 1. 저장소 클론

```bash
git clone <repository-url>
cd Calculator
```

### 2. 가상환경 생성 (권장)

```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

### 3. 의존성 설치

```bash
pip install -r requirements.txt
```

### 4. 애플리케이션 실행

```bash
streamlit run app.py
```

브라우저에서 자동으로 `http://localhost:8501`이 열립니다.

## 사용 방법

### 영수증 스캔
1. "📸 영수증 스캔" 탭으로 이동
2. 영수증 이미지 업로드 (JPG, PNG)
3. AI가 자동으로 정보 추출
4. 추출된 정보 확인 및 수정
5. 저장 버튼 클릭

### 내역 관리
1. "📝 내역 관리" 탭으로 이동
2. 수동으로 내역 추가 또는 기존 내역 조회
3. 기간, 유형, 카테고리별 필터링
4. 필요시 내역 수정 또는 삭제

### 통계 분석
1. "📈 통계 분석" 탭으로 이동
2. 분석 기간 선택 (이번 달, 최근 3개월 등)
3. 카테고리별 지출 비율 및 추이 확인
4. 일별/월별 수입/지출 그래프 확인

### 예산 설정
1. "💳 예산 설정" 탭으로 이동
2. 월별 예산 금액 설정
3. 실시간 예산 사용 현황 확인
4. 예산 초과 시 경고 확인

## 주요 특징

### OCR 엔진 최적화
- `st.cache_resource`를 사용하여 EasyOCR 모델 캐싱
- 빠른 응답 속도 및 메모리 효율성
- 한국어/영어 동시 인식

### 데이터베이스 설계
- SQLite를 사용한 경량 데이터베이스
- 거래 내역 및 예산 정보 관리
- CRUD 기능 완벽 지원

### 사용자 친화적 UI
- Streamlit 기반의 직관적인 인터페이스
- 반응형 레이아웃 (use_container_width=True)
- 실시간 데이터 업데이트

### 시각화
- Plotly를 사용한 인터랙티브 차트
- 다양한 통계 분석 기능
- 예산 진행률 게이지 차트

## 개발 가이드

### 데이터베이스 스키마

#### transactions 테이블
- `id`: 거래 ID (PRIMARY KEY)
- `date`: 거래 날짜
- `type`: 거래 유형 (수입/지출)
- `category`: 카테고리
- `amount`: 금액
- `description`: 설명
- `created_at`: 생성 시간

#### budgets 테이블
- `id`: 예산 ID (PRIMARY KEY)
- `month`: 월 (YYYY-MM)
- `category`: 카테고리
- `amount`: 예산 금액
- `created_at`: 생성 시간

### 주요 모듈

#### database.py
- `LedgerDatabase`: 데이터베이스 관리 클래스
  - 거래 내역 CRUD
  - 예산 설정 및 조회
  - 통계 데이터 조회

#### ocr_engine.py
- `ReceiptOCR`: OCR 처리 클래스
  - 텍스트 추출
  - 금액 파싱
  - 영수증 정보 추출

## 라이선스

이 프로젝트는 교육 목적으로 제작되었습니다.

## 기여

버그 리포트 및 기능 제안은 Issues 탭을 통해 제출해주세요.

## 문의

프로젝트 관련 문의사항이 있으시면 Issues를 통해 연락주세요.
