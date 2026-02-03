"""
Smart Ledger - AI 스마트 가계부
EasyOCR을 활용한 영수증 자동 인식 가계부 애플리케이션
"""

import streamlit as st
from datetime import datetime, timedelta
from PIL import Image
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from typing import Optional

from src.database import LedgerDatabase
from src.ocr_engine import ReceiptOCR, format_currency, extract_date_from_text, detect_store_name


# ==================== 페이지 설정 ====================

st.set_page_config(
    page_title="Smart Ledger",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==================== 초기화 ====================

@st.cache_resource
def init_database():
    """데이터베이스 초기화"""
    return LedgerDatabase()


@st.cache_resource
def init_ocr():
    """OCR 엔진 초기화"""
    return ReceiptOCR()


# 데이터베이스 및 OCR 초기화
db = init_database()
ocr = init_ocr()

# 세션 상태 초기화
if 'selected_tab' not in st.session_state:
    st.session_state.selected_tab = "영수증 스캔"


# ==================== 공통 카테고리 정의 ====================

EXPENSE_CATEGORIES = [
    "식비", "교통비", "쇼핑", "의료/건강", "주거/통신",
    "문화/여가", "교육", "보험", "기타"
]

INCOME_CATEGORIES = [
    "급여", "부업", "투자", "용돈", "기타"
]


# ==================== 헤더 ====================

st.title("💰 Smart Ledger")
st.markdown("**AI 영수증 인식 기반 스마트 가계부**")
st.markdown("---")


# ==================== 사이드바 ====================

with st.sidebar:
    st.header("📊 빠른 통계")

    # 이번 달 요약
    today = datetime.now()
    start_of_month = today.replace(day=1).strftime("%Y-%m-%d")
    end_of_month = today.strftime("%Y-%m-%d")

    monthly_totals = db.get_total_by_type(start_of_month, end_of_month)

    col1, col2 = st.columns(2)
    with col1:
        st.metric("이번 달 수입", format_currency(monthly_totals["수입"]))
    with col2:
        st.metric("이번 달 지출", format_currency(monthly_totals["지출"]))

    balance = monthly_totals["수입"] - monthly_totals["지출"]
    st.metric("잔액", format_currency(balance), delta=f"{balance:,.0f}원")

    st.markdown("---")

    # 예산 진행률
    current_month = today.strftime("%Y-%m")
    budget_info = db.get_budget(current_month)

    if budget_info:
        budget_amount = budget_info["amount"]
        spent = monthly_totals["지출"]
        progress = (spent / budget_amount) * 100 if budget_amount > 0 else 0

        st.subheader("예산 진행률")
        st.progress(min(progress / 100, 1.0))
        st.write(f"{format_currency(spent)} / {format_currency(budget_amount)}")
        st.write(f"**{progress:.1f}%** 사용")

        if progress > 100:
            st.error("⚠️ 예산 초과!")
        elif progress > 80:
            st.warning("주의: 예산의 80% 이상 사용")


# ==================== 메인 탭 ====================

tab1, tab2, tab3, tab4 = st.tabs([
    "📸 영수증 스캔",
    "📝 내역 관리",
    "📈 통계 분석",
    "💳 예산 설정"
])


# ==================== 탭 1: 영수증 스캔 ====================

with tab1:
    st.header("📸 영수증 스캔")
    st.write("영수증 사진을 업로드하면 AI가 자동으로 내역을 추출합니다.")

    uploaded_file = st.file_uploader(
        "영수증 이미지 업로드",
        type=["jpg", "jpeg", "png"],
        help="JPG, JPEG, PNG 형식의 이미지를 업로드하세요"
    )

    if uploaded_file:
        col1, col2 = st.columns([1, 1])

        with col1:
            st.subheader("업로드된 이미지")
            image = Image.open(uploaded_file)
            st.image(image, use_container_width=True)

        with col2:
            st.subheader("추출된 정보")

            with st.spinner("영수증을 분석하는 중..."):
                # OCR 수행
                result = ocr.process_receipt_image(image)

                # 날짜 추출
                detected_date = extract_date_from_text(result['raw_texts'])
                # 가게 이름 추출
                store_name = detect_store_name(result['raw_texts'])

            # 추출 결과 표시
            st.success("✅ 분석 완료!")

            if store_name:
                st.info(f"**가게명:** {store_name}")

            st.metric("총 금액", format_currency(result['total']))

            # 감지된 항목 표시
            if result['items']:
                st.write("**감지된 항목:**")
                for item in result['items']:
                    st.write(f"- {item['name']}: {format_currency(item['amount'])}")

            # 모든 감지된 금액 표시
            if result['all_amounts']:
                with st.expander("모든 감지된 금액 보기"):
                    for amount in result['all_amounts']:
                        st.write(f"- {format_currency(amount)}")

            st.markdown("---")

            # 수동 입력 폼
            st.subheader("내역 저장")

            with st.form("receipt_form"):
                # 날짜
                trans_date = st.date_input(
                    "날짜",
                    value=datetime.strptime(detected_date, "%Y-%m-%d") if detected_date else datetime.now()
                )

                # 카테고리
                category = st.selectbox("카테고리", EXPENSE_CATEGORIES)

                # 금액
                amount = st.number_input(
                    "금액 (원)",
                    min_value=0,
                    value=int(result['total']),
                    step=100
                )

                # 설명
                description = st.text_input(
                    "설명",
                    value=store_name if store_name else ""
                )

                # 제출
                submitted = st.form_submit_button("💾 저장하기", use_container_width=True)

                if submitted:
                    if amount > 0:
                        trans_id = db.add_transaction(
                            date=trans_date.strftime("%Y-%m-%d"),
                            trans_type="지출",
                            category=category,
                            amount=amount,
                            description=description
                        )
                        st.success(f"✅ 거래 내역이 저장되었습니다! (ID: {trans_id})")
                        st.rerun()
                    else:
                        st.error("금액을 입력해주세요.")


# ==================== 탭 2: 내역 관리 ====================

with tab2:
    st.header("📝 내역 관리")

    # 내역 입력 폼
    with st.expander("➕ 새 내역 추가", expanded=True):
        with st.form("manual_input_form"):
            col1, col2, col3 = st.columns(3)

            with col1:
                trans_date = st.date_input("날짜", value=datetime.now())
                trans_type = st.radio("유형", ["지출", "수입"], horizontal=True)

            with col2:
                if trans_type == "지출":
                    category = st.selectbox("카테고리", EXPENSE_CATEGORIES)
                else:
                    category = st.selectbox("카테고리", INCOME_CATEGORIES)

                amount = st.number_input("금액 (원)", min_value=0, step=1000)

            with col3:
                description = st.text_area("설명", height=100)

            submitted = st.form_submit_button("💾 저장", use_container_width=True)

            if submitted:
                if amount > 0:
                    trans_id = db.add_transaction(
                        date=trans_date.strftime("%Y-%m-%d"),
                        trans_type=trans_type,
                        category=category,
                        amount=amount,
                        description=description
                    )
                    st.success(f"✅ 저장되었습니다! (ID: {trans_id})")
                    st.rerun()
                else:
                    st.error("금액을 입력해주세요.")

    st.markdown("---")

    # 내역 조회 필터
    st.subheader("🔍 내역 조회")

    col1, col2, col3 = st.columns(3)

    with col1:
        filter_type = st.selectbox(
            "유형 필터",
            ["전체", "수입", "지출"]
        )

    with col2:
        # 기간 필터
        period = st.selectbox(
            "기간",
            ["전체", "이번 달", "지난 달", "최근 7일", "사용자 지정"]
        )

    with col3:
        filter_category = st.selectbox(
            "카테고리 필터",
            ["전체"] + db.get_categories()
        )

    # 날짜 범위 설정
    if period == "이번 달":
        start_date = datetime.now().replace(day=1)
        end_date = datetime.now()
    elif period == "지난 달":
        first_day_this_month = datetime.now().replace(day=1)
        end_date = first_day_this_month - timedelta(days=1)
        start_date = end_date.replace(day=1)
    elif period == "최근 7일":
        end_date = datetime.now()
        start_date = end_date - timedelta(days=7)
    elif period == "사용자 지정":
        col_start, col_end = st.columns(2)
        with col_start:
            start_date = st.date_input("시작 날짜", value=datetime.now() - timedelta(days=30))
        with col_end:
            end_date = st.date_input("종료 날짜", value=datetime.now())
    else:  # 전체
        start_date = None
        end_date = None

    # 데이터 조회
    df = db.get_transactions(
        start_date=start_date.strftime("%Y-%m-%d") if start_date else None,
        end_date=end_date.strftime("%Y-%m-%d") if end_date else None,
        trans_type=filter_type if filter_type != "전체" else None,
        category=filter_category if filter_category != "전체" else None
    )

    # 내역 표시
    if not df.empty:
        st.write(f"**총 {len(df)}건의 내역**")

        # 데이터 포맷팅
        df_display = df.copy()
        df_display['amount'] = df_display['amount'].apply(lambda x: f"{x:,.0f}원")
        df_display = df_display[['date', 'type', 'category', 'amount', 'description']]
        df_display.columns = ['날짜', '유형', '카테고리', '금액', '설명']

        st.dataframe(df_display, use_container_width=True, hide_index=True)

        # 삭제 기능
        with st.expander("🗑️ 내역 삭제"):
            delete_id = st.number_input(
                "삭제할 내역 ID",
                min_value=1,
                step=1,
                help="삭제하려는 내역의 ID를 입력하세요"
            )
            if st.button("삭제", type="primary"):
                if db.delete_transaction(delete_id):
                    st.success("✅ 삭제되었습니다.")
                    st.rerun()
                else:
                    st.error("❌ 해당 ID의 내역을 찾을 수 없습니다.")
    else:
        st.info("조회된 내역이 없습니다.")


# ==================== 탭 3: 통계 분석 ====================

with tab3:
    st.header("📈 통계 분석")

    # 기간 선택
    col1, col2 = st.columns(2)
    with col1:
        analysis_period = st.selectbox(
            "분석 기간",
            ["이번 달", "지난 달", "최근 3개월", "최근 6개월", "올해"]
        )

    # 날짜 범위 설정
    today = datetime.now()
    if analysis_period == "이번 달":
        start_date = today.replace(day=1)
        end_date = today
    elif analysis_period == "지난 달":
        first_day_this_month = today.replace(day=1)
        end_date = first_day_this_month - timedelta(days=1)
        start_date = end_date.replace(day=1)
    elif analysis_period == "최근 3개월":
        end_date = today
        start_date = today - timedelta(days=90)
    elif analysis_period == "최근 6개월":
        end_date = today
        start_date = today - timedelta(days=180)
    else:  # 올해
        start_date = today.replace(month=1, day=1)
        end_date = today

    # 데이터 조회
    start_str = start_date.strftime("%Y-%m-%d")
    end_str = end_date.strftime("%Y-%m-%d")

    # 총 수입/지출
    totals = db.get_total_by_type(start_str, end_str)

    # 메트릭 표시
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("총 수입", format_currency(totals["수입"]))
    with col2:
        st.metric("총 지출", format_currency(totals["지출"]))
    with col3:
        balance = totals["수입"] - totals["지출"]
        st.metric("잔액", format_currency(balance))

    st.markdown("---")

    # 카테고리별 지출 분석
    st.subheader("💳 카테고리별 지출")

    expense_by_category = db.get_summary_by_category(start_str, end_str, "지출")

    if not expense_by_category.empty:
        col1, col2 = st.columns([1, 1])

        with col1:
            # 파이 차트
            fig_pie = px.pie(
                expense_by_category,
                values='total_amount',
                names='category',
                title='카테고리별 지출 비율'
            )
            st.plotly_chart(fig_pie, use_container_width=True)

        with col2:
            # 막대 차트
            fig_bar = px.bar(
                expense_by_category,
                x='category',
                y='total_amount',
                title='카테고리별 지출 금액',
                labels={'total_amount': '금액 (원)', 'category': '카테고리'}
            )
            st.plotly_chart(fig_bar, use_container_width=True)

        # 상세 테이블
        with st.expander("상세 데이터 보기"):
            display_df = expense_by_category.copy()
            display_df['total_amount'] = display_df['total_amount'].apply(
                lambda x: f"{x:,.0f}원"
            )
            display_df.columns = ['카테고리', '총 금액', '거래 횟수']
            st.dataframe(display_df, use_container_width=True, hide_index=True)
    else:
        st.info("해당 기간에 지출 내역이 없습니다.")

    st.markdown("---")

    # 일별 수입/지출 추이
    st.subheader("📅 일별 추이")

    daily_summary = db.get_daily_summary(start_str, end_str)

    if not daily_summary.empty:
        # 피벗 테이블 생성
        daily_pivot = daily_summary.pivot(
            index='date',
            columns='type',
            values='total_amount'
        ).fillna(0)

        # 라인 차트
        fig_line = go.Figure()

        if '수입' in daily_pivot.columns:
            fig_line.add_trace(go.Scatter(
                x=daily_pivot.index,
                y=daily_pivot['수입'],
                mode='lines+markers',
                name='수입',
                line=dict(color='green', width=2)
            ))

        if '지출' in daily_pivot.columns:
            fig_line.add_trace(go.Scatter(
                x=daily_pivot.index,
                y=daily_pivot['지출'],
                mode='lines+markers',
                name='지출',
                line=dict(color='red', width=2)
            ))

        fig_line.update_layout(
            title='일별 수입/지출 추이',
            xaxis_title='날짜',
            yaxis_title='금액 (원)',
            hovermode='x unified'
        )

        st.plotly_chart(fig_line, use_container_width=True)
    else:
        st.info("해당 기간에 거래 내역이 없습니다.")


# ==================== 탭 4: 예산 설정 ====================

with tab4:
    st.header("💳 예산 설정")

    # 현재 월
    current_month = datetime.now().strftime("%Y-%m")

    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("예산 설정")

        with st.form("budget_form"):
            budget_month = st.text_input(
                "월 (YYYY-MM)",
                value=current_month,
                help="예산을 설정할 월을 입력하세요"
            )

            budget_category = st.selectbox(
                "카테고리",
                ["전체"] + EXPENSE_CATEGORIES
            )

            budget_amount = st.number_input(
                "예산 금액 (원)",
                min_value=0,
                step=10000,
                value=1000000
            )

            submitted = st.form_submit_button("💾 저장", use_container_width=True)

            if submitted:
                if budget_amount > 0:
                    db.set_budget(budget_month, budget_category, budget_amount)
                    st.success("✅ 예산이 설정되었습니다!")
                    st.rerun()
                else:
                    st.error("예산 금액을 입력해주세요.")

    with col2:
        st.subheader("현재 예산 현황")

        budget_info = db.get_budget(current_month)

        if budget_info:
            # 이번 달 지출 조회
            start_of_month = datetime.now().replace(day=1).strftime("%Y-%m-%d")
            end_of_month = datetime.now().strftime("%Y-%m-%d")
            monthly_totals = db.get_total_by_type(start_of_month, end_of_month)

            budget_amt = budget_info["amount"]
            spent = monthly_totals["지출"]
            remaining = budget_amt - spent
            progress = (spent / budget_amt) * 100 if budget_amt > 0 else 0

            # 게이지 차트
            fig_gauge = go.Figure(go.Indicator(
                mode="gauge+number+delta",
                value=spent,
                domain={'x': [0, 1], 'y': [0, 1]},
                title={'text': "예산 사용률"},
                delta={'reference': budget_amt, 'increasing': {'color': "red"}},
                gauge={
                    'axis': {'range': [None, budget_amt]},
                    'bar': {'color': "darkblue"},
                    'steps': [
                        {'range': [0, budget_amt * 0.5], 'color': "lightgreen"},
                        {'range': [budget_amt * 0.5, budget_amt * 0.8], 'color': "yellow"},
                        {'range': [budget_amt * 0.8, budget_amt], 'color': "orange"}
                    ],
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75,
                        'value': budget_amt
                    }
                }
            ))

            st.plotly_chart(fig_gauge, use_container_width=True)

            # 상세 정보
            st.metric("설정 예산", format_currency(budget_amt))
            st.metric("사용 금액", format_currency(spent))
            st.metric("남은 예산", format_currency(remaining))
            st.progress(min(progress / 100, 1.0))
            st.write(f"**{progress:.1f}%** 사용")

            if progress > 100:
                st.error("⚠️ 예산을 초과했습니다!")
            elif progress > 80:
                st.warning("⚠️ 예산의 80% 이상을 사용했습니다.")
            else:
                st.success("✅ 예산 내에서 관리 중입니다.")
        else:
            st.info("이번 달 예산이 설정되지 않았습니다. 왼쪽 폼에서 예산을 설정하세요.")

    st.markdown("---")

    # 예산 이력
    st.subheader("📋 예산 설정 이력")

    all_budgets = db.get_all_budgets()

    if not all_budgets.empty:
        display_budgets = all_budgets.copy()
        display_budgets['amount'] = display_budgets['amount'].apply(
            lambda x: f"{x:,.0f}원"
        )
        display_budgets = display_budgets[['month', 'category', 'amount']]
        display_budgets.columns = ['월', '카테고리', '예산']

        st.dataframe(display_budgets, use_container_width=True, hide_index=True)
    else:
        st.info("설정된 예산이 없습니다.")


# ==================== 푸터 ====================

st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: gray;'>
        <p>Smart Ledger v1.0 | Powered by EasyOCR & Streamlit</p>
    </div>
    """,
    unsafe_allow_html=True
)
