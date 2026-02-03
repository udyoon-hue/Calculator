"""
Smart Ledger OCR Engine Module
EasyOCR을 사용한 영수증 텍스트 인식 모듈
"""

import re
from typing import List, Dict, Tuple, Optional
import streamlit as st
from PIL import Image
import numpy as np


@st.cache_resource
def load_ocr_reader():
    """
    EasyOCR Reader 로드 (캐시됨)

    Returns:
        easyocr.Reader 인스턴스
    """
    import easyocr
    reader = easyocr.Reader(['ko', 'en'], gpu=False)
    return reader


class ReceiptOCR:
    """영수증 OCR 처리 클래스"""

    def __init__(self):
        """OCR 엔진 초기화"""
        self.reader = load_ocr_reader()

    def extract_text(self, image: Image.Image) -> List[Tuple[str, float]]:
        """
        이미지에서 텍스트 추출

        Args:
            image: PIL Image 객체

        Returns:
            [(텍스트, 신뢰도)] 형태의 리스트
        """
        # PIL Image를 numpy array로 변환
        image_array = np.array(image)

        # OCR 수행
        results = self.reader.readtext(image_array)

        # 결과 정리: (텍스트, 신뢰도)
        extracted_texts = [(text, confidence) for _, text, confidence in results]

        return extracted_texts

    def parse_amount(self, text: str) -> Optional[float]:
        """
        텍스트에서 금액 추출

        Args:
            text: 입력 텍스트

        Returns:
            추출된 금액 (없으면 None)
        """
        # 금액 패턴: 숫자 + 쉼표 조합
        # 예: 1,000 / 10000 / 1,000원 / ₩1,000
        patterns = [
            r'[\d,]+',  # 숫자와 쉼표
            r'\d+',  # 순수 숫자
        ]

        for pattern in patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                # 쉼표 제거하고 숫자로 변환
                cleaned = match.replace(',', '')
                if cleaned.isdigit():
                    amount = float(cleaned)
                    # 합리적인 금액 범위 체크 (100원 ~ 10,000,000원)
                    if 100 <= amount <= 10000000:
                        return amount

        return None

    def extract_receipt_items(
        self,
        image: Image.Image,
        confidence_threshold: float = 0.5
    ) -> Dict[str, any]:
        """
        영수증에서 항목과 금액 추출

        Args:
            image: PIL Image 객체
            confidence_threshold: 신뢰도 임계값

        Returns:
            {
                'items': [{'name': str, 'amount': float}],
                'total': float,
                'raw_texts': [str]
            }
        """
        # 텍스트 추출
        texts = self.extract_text(image)

        # 신뢰도가 낮은 텍스트 필터링
        filtered_texts = [
            text for text, conf in texts if conf >= confidence_threshold
        ]

        # 항목과 금액 추출
        items = []
        amounts = []
        raw_texts = []

        for text in filtered_texts:
            raw_texts.append(text)
            amount = self.parse_amount(text)

            if amount:
                amounts.append(amount)
                # 금액과 함께 나타난 텍스트를 항목명으로 사용
                item_name = re.sub(r'[\d,₩원\s]+', '', text).strip()
                if item_name:
                    items.append({
                        'name': item_name,
                        'amount': amount
                    })

        # 총액 추정: 가장 큰 금액을 총액으로 간주
        total = max(amounts) if amounts else 0.0

        return {
            'items': items,
            'total': total,
            'amounts': amounts,
            'raw_texts': raw_texts
        }

    def detect_total_amount(self, texts: List[str]) -> Optional[float]:
        """
        영수증에서 총액 감지

        Args:
            texts: 추출된 텍스트 리스트

        Returns:
            감지된 총액 (없으면 None)
        """
        # "합계", "총액", "total" 등의 키워드 근처의 금액 찾기
        total_keywords = ['합계', '총액', '계', 'total', 'sum', '결제']

        for i, text in enumerate(texts):
            text_lower = text.lower()

            # 총액 키워드가 포함된 경우
            if any(keyword in text_lower for keyword in total_keywords):
                # 같은 줄에 금액이 있는지 확인
                amount = self.parse_amount(text)
                if amount:
                    return amount

                # 다음 줄에 금액이 있는지 확인
                if i + 1 < len(texts):
                    next_amount = self.parse_amount(texts[i + 1])
                    if next_amount:
                        return next_amount

        return None

    def process_receipt_image(
        self,
        image: Image.Image,
        confidence_threshold: float = 0.5
    ) -> Dict[str, any]:
        """
        영수증 이미지 처리 및 정보 추출 (통합 메서드)

        Args:
            image: PIL Image 객체
            confidence_threshold: 신뢰도 임계값

        Returns:
            {
                'items': [{'name': str, 'amount': float}],
                'total': float,
                'detected_total': float,
                'raw_texts': [str],
                'all_amounts': [float]
            }
        """
        # 기본 정보 추출
        result = self.extract_receipt_items(image, confidence_threshold)

        # 총액 감지 시도
        detected_total = self.detect_total_amount(result['raw_texts'])

        # 감지된 총액이 있으면 사용, 없으면 추정값 사용
        final_total = detected_total if detected_total else result['total']

        return {
            'items': result['items'],
            'total': final_total,
            'detected_total': detected_total,
            'raw_texts': result['raw_texts'],
            'all_amounts': result['amounts']
        }


def format_currency(amount: float) -> str:
    """
    금액을 한국 통화 형식으로 포맷팅

    Args:
        amount: 금액

    Returns:
        포맷팅된 문자열 (예: "1,000원")
    """
    return f"{amount:,.0f}원"


def extract_date_from_text(texts: List[str]) -> Optional[str]:
    """
    텍스트에서 날짜 추출

    Args:
        texts: 텍스트 리스트

    Returns:
        추출된 날짜 (YYYY-MM-DD 형식, 없으면 None)
    """
    date_patterns = [
        r'(\d{4})[년\-\./](\d{1,2})[월\-\./](\d{1,2})',  # 2024년 01월 15일 형식
        r'(\d{4})[\-\./](\d{1,2})[\-\./](\d{1,2})',  # 2024-01-15 형식
        r'(\d{2})[년\-\./](\d{1,2})[월\-\./](\d{1,2})',  # 24년 01월 15일 형식
    ]

    for text in texts:
        for pattern in date_patterns:
            match = re.search(pattern, text)
            if match:
                groups = match.groups()

                # 연도 처리
                year = groups[0]
                if len(year) == 2:
                    year = f"20{year}"

                month = groups[1].zfill(2)
                day = groups[2].zfill(2)

                return f"{year}-{month}-{day}"

    return None


def detect_store_name(texts: List[str]) -> Optional[str]:
    """
    텍스트에서 가게 이름 감지

    Args:
        texts: 텍스트 리스트

    Returns:
        감지된 가게 이름 (없으면 None)
    """
    # 일반적으로 영수증 상단에 가게 이름이 위치
    # 첫 번째로 나타나는 한글이나 영문 텍스트를 가게 이름으로 간주
    for text in texts[:5]:  # 상위 5개 텍스트만 확인
        # 숫자나 특수문자만 있는 텍스트는 제외
        if re.search(r'[가-힣a-zA-Z]', text):
            # 너무 짧거나 긴 텍스트 제외
            if 2 <= len(text) <= 30:
                return text

    return None
