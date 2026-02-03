"""
Smart Ledger Database Module
SQLite를 사용한 데이터베이스 관리 모듈
"""

import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Optional, Tuple
import pandas as pd


class LedgerDatabase:
    """가계부 데이터베이스 관리 클래스"""

    def __init__(self, db_path: str = "data/ledger.db"):
        """
        데이터베이스 초기화

        Args:
            db_path: 데이터베이스 파일 경로
        """
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._init_database()

    def _get_connection(self) -> sqlite3.Connection:
        """데이터베이스 연결 생성"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_database(self):
        """데이터베이스 테이블 초기화"""
        conn = self._get_connection()
        cursor = conn.cursor()

        # 거래 내역 테이블
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                type TEXT NOT NULL CHECK(type IN ('수입', '지출')),
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                description TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 예산 설정 테이블
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                month TEXT NOT NULL UNIQUE,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.commit()
        conn.close()

    # ==================== 거래 내역 관련 메서드 ====================

    def add_transaction(
        self,
        date: str,
        trans_type: str,
        category: str,
        amount: float,
        description: str = ""
    ) -> int:
        """
        거래 내역 추가

        Args:
            date: 날짜 (YYYY-MM-DD)
            trans_type: 거래 유형 ('수입' 또는 '지출')
            category: 카테고리
            amount: 금액
            description: 설명

        Returns:
            추가된 거래의 ID
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO transactions (date, type, category, amount, description)
            VALUES (?, ?, ?, ?, ?)
        """, (date, trans_type, category, amount, description))

        trans_id = cursor.lastrowid
        conn.commit()
        conn.close()

        return trans_id

    def get_transactions(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        trans_type: Optional[str] = None,
        category: Optional[str] = None
    ) -> pd.DataFrame:
        """
        거래 내역 조회

        Args:
            start_date: 시작 날짜 (YYYY-MM-DD)
            end_date: 종료 날짜 (YYYY-MM-DD)
            trans_type: 거래 유형 ('수입' 또는 '지출')
            category: 카테고리

        Returns:
            거래 내역 DataFrame
        """
        conn = self._get_connection()

        query = "SELECT * FROM transactions WHERE 1=1"
        params = []

        if start_date:
            query += " AND date >= ?"
            params.append(start_date)

        if end_date:
            query += " AND date <= ?"
            params.append(end_date)

        if trans_type:
            query += " AND type = ?"
            params.append(trans_type)

        if category:
            query += " AND category = ?"
            params.append(category)

        query += " ORDER BY date DESC, created_at DESC"

        df = pd.read_sql_query(query, conn, params=params)
        conn.close()

        return df

    def update_transaction(
        self,
        trans_id: int,
        date: Optional[str] = None,
        trans_type: Optional[str] = None,
        category: Optional[str] = None,
        amount: Optional[float] = None,
        description: Optional[str] = None
    ) -> bool:
        """
        거래 내역 수정

        Args:
            trans_id: 거래 ID
            date: 날짜
            trans_type: 거래 유형
            category: 카테고리
            amount: 금액
            description: 설명

        Returns:
            수정 성공 여부
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        updates = []
        params = []

        if date is not None:
            updates.append("date = ?")
            params.append(date)

        if trans_type is not None:
            updates.append("type = ?")
            params.append(trans_type)

        if category is not None:
            updates.append("category = ?")
            params.append(category)

        if amount is not None:
            updates.append("amount = ?")
            params.append(amount)

        if description is not None:
            updates.append("description = ?")
            params.append(description)

        if not updates:
            conn.close()
            return False

        params.append(trans_id)
        query = f"UPDATE transactions SET {', '.join(updates)} WHERE id = ?"

        cursor.execute(query, params)
        success = cursor.rowcount > 0

        conn.commit()
        conn.close()

        return success

    def delete_transaction(self, trans_id: int) -> bool:
        """
        거래 내역 삭제

        Args:
            trans_id: 거래 ID

        Returns:
            삭제 성공 여부
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("DELETE FROM transactions WHERE id = ?", (trans_id,))
        success = cursor.rowcount > 0

        conn.commit()
        conn.close()

        return success

    def get_categories(self, trans_type: Optional[str] = None) -> List[str]:
        """
        사용된 카테고리 목록 조회

        Args:
            trans_type: 거래 유형 ('수입' 또는 '지출')

        Returns:
            카테고리 목록
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        if trans_type:
            cursor.execute(
                "SELECT DISTINCT category FROM transactions WHERE type = ? ORDER BY category",
                (trans_type,)
            )
        else:
            cursor.execute(
                "SELECT DISTINCT category FROM transactions ORDER BY category"
            )

        categories = [row[0] for row in cursor.fetchall()]
        conn.close()

        return categories

    # ==================== 예산 관련 메서드 ====================

    def set_budget(self, month: str, category: str, amount: float) -> bool:
        """
        월별 예산 설정

        Args:
            month: 월 (YYYY-MM)
            category: 카테고리
            amount: 예산 금액

        Returns:
            설정 성공 여부
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT OR REPLACE INTO budgets (month, category, amount)
            VALUES (?, ?, ?)
        """, (month, category, amount))

        conn.commit()
        conn.close()

        return True

    def get_budget(self, month: str) -> Optional[Dict[str, float]]:
        """
        월별 예산 조회

        Args:
            month: 월 (YYYY-MM)

        Returns:
            예산 정보 딕셔너리
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT category, amount FROM budgets WHERE month = ?",
            (month,)
        )

        result = cursor.fetchone()
        conn.close()

        if result:
            return {"category": result[0], "amount": result[1]}
        return None

    def get_all_budgets(self) -> pd.DataFrame:
        """
        모든 예산 조회

        Returns:
            예산 DataFrame
        """
        conn = self._get_connection()
        df = pd.read_sql_query(
            "SELECT * FROM budgets ORDER BY month DESC",
            conn
        )
        conn.close()

        return df

    # ==================== 통계 관련 메서드 ====================

    def get_summary_by_category(
        self,
        start_date: str,
        end_date: str,
        trans_type: str
    ) -> pd.DataFrame:
        """
        카테고리별 합계 조회

        Args:
            start_date: 시작 날짜 (YYYY-MM-DD)
            end_date: 종료 날짜 (YYYY-MM-DD)
            trans_type: 거래 유형 ('수입' 또는 '지출')

        Returns:
            카테고리별 합계 DataFrame
        """
        conn = self._get_connection()

        df = pd.read_sql_query("""
            SELECT
                category,
                SUM(amount) as total_amount,
                COUNT(*) as count
            FROM transactions
            WHERE date BETWEEN ? AND ?
                AND type = ?
            GROUP BY category
            ORDER BY total_amount DESC
        """, conn, params=[start_date, end_date, trans_type])

        conn.close()

        return df

    def get_daily_summary(
        self,
        start_date: str,
        end_date: str
    ) -> pd.DataFrame:
        """
        일별 수입/지출 합계 조회

        Args:
            start_date: 시작 날짜 (YYYY-MM-DD)
            end_date: 종료 날짜 (YYYY-MM-DD)

        Returns:
            일별 합계 DataFrame
        """
        conn = self._get_connection()

        df = pd.read_sql_query("""
            SELECT
                date,
                type,
                SUM(amount) as total_amount
            FROM transactions
            WHERE date BETWEEN ? AND ?
            GROUP BY date, type
            ORDER BY date
        """, conn, params=[start_date, end_date])

        conn.close()

        return df

    def get_monthly_summary(self, year: int) -> pd.DataFrame:
        """
        월별 수입/지출 합계 조회

        Args:
            year: 연도

        Returns:
            월별 합계 DataFrame
        """
        conn = self._get_connection()

        df = pd.read_sql_query("""
            SELECT
                strftime('%Y-%m', date) as month,
                type,
                SUM(amount) as total_amount
            FROM transactions
            WHERE strftime('%Y', date) = ?
            GROUP BY month, type
            ORDER BY month
        """, conn, params=[str(year)])

        conn.close()

        return df

    def get_total_by_type(
        self,
        start_date: str,
        end_date: str
    ) -> Dict[str, float]:
        """
        기간 내 수입/지출 총액 조회

        Args:
            start_date: 시작 날짜 (YYYY-MM-DD)
            end_date: 종료 날짜 (YYYY-MM-DD)

        Returns:
            {"수입": amount, "지출": amount} 형태의 딕셔너리
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                type,
                SUM(amount) as total
            FROM transactions
            WHERE date BETWEEN ? AND ?
            GROUP BY type
        """, (start_date, end_date))

        results = {row[0]: row[1] for row in cursor.fetchall()}
        conn.close()

        return {
            "수입": results.get("수입", 0.0),
            "지출": results.get("지출", 0.0)
        }
