"""
데이터베이스 초기화 스크립트 (v2)
세부상품.pdf와 포트폴리오.pdf의 데이터를 기반으로 새로운 스키마에 데이터 삽입
"""

import os
import sys
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# 데이터베이스 파일 경로
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, 'database', 'portfolio_v2.db')
DATABASE_URL = f'sqlite:///{DB_PATH}'

# 엔진 및 세션 생성
engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(bind=engine)

from models_v2 import (
    Base, RiskTolerance, Portfolio, AssetClass, ProductGroup, ProductDetail,
    PortfolioAllocation, ProductGroupMapping, ProductRiskMapping, AssetProductMapping
)


def init_database():
    """데이터베이스 초기화"""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    Base.metadata.create_all(bind=engine)
    print(f"Database initialized at: {DB_PATH}")


def parse_risk_codes(risk_str):
    """위험수용성향 문자열 파싱 (예: '1,2,3,4,5' -> [1, 2, 3, 4, 5])"""
    if not risk_str or str(risk_str).strip() == '' or str(risk_str).strip() == '-':
        return []
    return [int(x.strip()) for x in str(risk_str).split(',')]


def init_risk_tolerance(session):
    """위험수용성향 데이터 초기화"""
    risk_tolerances = [
        {'code': 1, 'name_kr': '안정형', 'name_en': 'Conservative', 'description': '원금 보존을 최우선으로 하는 투자 성향'},
        {'code': 2, 'name_kr': '안정추구형', 'name_en': 'Moderately Conservative', 'description': '안정성을 중시하되 약간의 수익 추구'},
        {'code': 3, 'name_kr': '위험수익중간형', 'name_en': 'Balanced', 'description': '중간 수준의 위험과 수익 추구'},
        {'code': 4, 'name_kr': '적극투자형', 'name_en': 'Moderately Aggressive', 'description': '높은 수익을 위해 상당한 위험 감수'},
        {'code': 5, 'name_kr': '공격투자형', 'name_en': 'Aggressive', 'description': '최대 수익을 위해 높은 위험 감수'},
    ]

    for rt_data in risk_tolerances:
        rt = RiskTolerance(**rt_data)
        session.add(rt)

    session.commit()
    print("✓ 위험수용성향 데이터 초기화 완료")


def init_portfolio(session):
    """포트폴리오 유형 데이터 초기화"""
    portfolios = [
        {
            'port_code': 'total_return',
            'port_name_kr': '총수익포트폴리오',
            'port_name_en': 'Total Return Portfolio',
            'age_criteria': '만 60세 미만',
            'description': '은퇴 전 자본 증식을 목적으로 하는 포트폴리오'
        },
        {
            'port_code': 'income',
            'port_name_kr': '소득포트폴리오',
            'port_name_en': 'Income Portfolio',
            'age_criteria': '만 60세 이상',
            'description': '은퇴 후 안정적인 소득 창출을 목적으로 하는 포트폴리오'
        },
    ]

    for p_data in portfolios:
        p = Portfolio(**p_data)
        session.add(p)

    session.commit()
    print("✓ 포트폴리오 유형 데이터 초기화 완료")


def init_asset_class(session):
    """자산군 데이터 초기화"""
    asset_classes = [
        {'asset_class_code': 'equity_growth', 'asset_class_name_kr': '주식(성장)', 'asset_class_name_en': 'Equity(Growth)', 'sort_order': 1},
        {'asset_class_code': 'equity_dividend', 'asset_class_name_kr': '주식(배당)', 'asset_class_name_en': 'Equity(Dividend)', 'sort_order': 2},
        {'asset_class_code': 'bond', 'asset_class_name_kr': '채권', 'asset_class_name_en': 'Bond', 'sort_order': 3},
        {'asset_class_code': 'alternative', 'asset_class_name_kr': '대체/리츠', 'asset_class_name_en': 'Alternative/REITs', 'sort_order': 4},
        {'asset_class_code': 'cash', 'asset_class_name_kr': '현금성', 'asset_class_name_en': 'Cash', 'sort_order': 5},
    ]

    for ac_data in asset_classes:
        ac = AssetClass(**ac_data)
        session.add(ac)

    session.commit()
    print("✓ 자산군 데이터 초기화 완료")


def init_portfolio_allocation(session):
    """포트폴리오 배분 비중 데이터 초기화 (포트폴리오.pdf 기반)"""

    # 포트폴리오.pdf 데이터
    # 총수익포트폴리오
    total_return_data = {
        # 위험성향 코드: {자산군 코드: 비중}
        1: {'equity_growth': 15, 'equity_dividend': 0, 'bond': 60, 'alternative': 5, 'cash': 20},
        2: {'equity_growth': 25, 'equity_dividend': 0, 'bond': 50, 'alternative': 10, 'cash': 15},
        3: {'equity_growth': 45, 'equity_dividend': 0, 'bond': 35, 'alternative': 10, 'cash': 10},
        4: {'equity_growth': 65, 'equity_dividend': 0, 'bond': 20, 'alternative': 10, 'cash': 5},
        5: {'equity_growth': 80, 'equity_dividend': 0, 'bond': 10, 'alternative': 5, 'cash': 5},
    }

    # 소득포트폴리오
    income_data = {
        1: {'equity_growth': 0, 'equity_dividend': 10, 'bond': 65, 'alternative': 5, 'cash': 20},
        2: {'equity_growth': 0, 'equity_dividend': 20, 'bond': 50, 'alternative': 15, 'cash': 15},
        3: {'equity_growth': 0, 'equity_dividend': 30, 'bond': 35, 'alternative': 25, 'cash': 10},
        4: {'equity_growth': 0, 'equity_dividend': 40, 'bond': 25, 'alternative': 30, 'cash': 5},
        5: {'equity_growth': 0, 'equity_dividend': 45, 'bond': 15, 'alternative': 35, 'cash': 5},
    }

    # 참조 데이터
    portfolios = {p.port_code: p for p in session.query(Portfolio).all()}
    risk_tolerances = {rt.code: rt for rt in session.query(RiskTolerance).all()}
    asset_classes = {ac.asset_class_code: ac for ac in session.query(AssetClass).all()}

    # 총수익포트폴리오 배분 삽입
    for risk_code, allocations in total_return_data.items():
        for asset_code, pct in allocations.items():
            alloc = PortfolioAllocation(
                portfolio_id=portfolios['total_return'].id,
                risk_tolerance_id=risk_tolerances[risk_code].id,
                asset_class_id=asset_classes[asset_code].id,
                allocation_pct=pct
            )
            session.add(alloc)

    # 소득포트폴리오 배분 삽입
    for risk_code, allocations in income_data.items():
        for asset_code, pct in allocations.items():
            alloc = PortfolioAllocation(
                portfolio_id=portfolios['income'].id,
                risk_tolerance_id=risk_tolerances[risk_code].id,
                asset_class_id=asset_classes[asset_code].id,
                allocation_pct=pct
            )
            session.add(alloc)

    session.commit()
    print("✓ 포트폴리오 배분 비중 데이터 초기화 완료")


def init_product_group(session):
    """금융상품군 데이터 초기화"""
    product_groups = [
        {'prod_group_code': 'deposit', 'prod_group_name_kr': '예적금', 'prod_group_name_en': 'Deposit', 'sort_order': 1},
        {'prod_group_code': 'cma', 'prod_group_name_kr': 'CMA', 'prod_group_name_en': 'CMA', 'sort_order': 2},
        {'prod_group_code': 'rp', 'prod_group_name_kr': 'RP', 'prod_group_name_en': 'RP', 'sort_order': 3},
        {'prod_group_code': 'cp', 'prod_group_name_kr': 'CP/단기사채', 'prod_group_name_en': 'CP/Short-term Bond', 'sort_order': 4},
        {'prod_group_code': 'bond', 'prod_group_name_kr': '채권', 'prod_group_name_en': 'Bond', 'sort_order': 5},
        {'prod_group_code': 'fund', 'prod_group_name_kr': '펀드', 'prod_group_name_en': 'Fund', 'sort_order': 6},
        {'prod_group_code': 'etf', 'prod_group_name_kr': 'ETF', 'prod_group_name_en': 'ETF', 'sort_order': 7},
        {'prod_group_code': 'els', 'prod_group_name_kr': '파생결합증권', 'prod_group_name_en': 'ELS/DLS', 'sort_order': 8},
        {'prod_group_code': 'elb', 'prod_group_name_kr': '파생결합사채', 'prod_group_name_en': 'ELB/DLB', 'sort_order': 9},
        {'prod_group_code': 'stock', 'prod_group_name_kr': '주식', 'prod_group_name_en': 'Stock', 'sort_order': 10},
        {'prod_group_code': 'futures', 'prod_group_name_kr': '선물옵션', 'prod_group_name_en': 'Futures/Options', 'sort_order': 11},
        {'prod_group_code': 'alternative', 'prod_group_name_kr': '대체투자', 'prod_group_name_en': 'Alternative Investment', 'sort_order': 12},
    ]

    for pg_data in product_groups:
        pg = ProductGroup(**pg_data)
        session.add(pg)

    session.commit()
    print("✓ 금융상품군 데이터 초기화 완료")


def init_product_detail(session):
    """세부상품 데이터 초기화 (세부상품.pdf 기반)"""

    # 참조 데이터
    prod_groups = {pg.prod_group_name_kr: pg for pg in session.query(ProductGroup).all()}
    asset_classes = {ac.asset_class_name_kr: ac for ac in session.query(AssetClass).all()}
    risk_tolerances = {rt.code: rt for rt in session.query(RiskTolerance).all()}

    # 세부상품.pdf 데이터 (prod_detail, prod_group, prod_type, asset_class, risk_tolerance, desc)
    products_data = [
        # 예적금
        ('정기예금', '예적금', None, '현금성', '1,2,3,4,5', ''),
        ('적립식저축', '예적금', None, '현금성', '1,2,3,4,5', ''),
        ('목적부예금', '예적금', None, '현금성', '1,2,3,4,5', ''),

        # CMA
        ('CMA(RP형)', 'CMA', None, '현금성', '1,2,3,4,5', ''),
        ('CMA(MMW형)', 'CMA', None, '현금성', '1,2,3,4,5', ''),
        ('CMA(MMF형)', 'CMA', None, '현금성', '1,2,3,4,5', ''),
        ('CMA(발행어음)', 'CMA', None, '현금성', '1,2,3,4,5', ''),

        # RP
        ('RP(안정형)', 'RP', None, '현금성', '1', ''),
        ('RP(수익형)', 'RP', None, '현금성', '2,3,4,5', ''),

        # CP/단기사채
        ('CP/단기사채(A1)', 'CP/단기사채', None, '현금성', '1', ''),
        ('CP/단기사채(A2)', 'CP/단기사채', None, '현금성', '2', ''),
        ('CP/단기사채(A3)', 'CP/단기사채', None, '현금성', '3', ''),
        ('CP/단기사채(B이하)', 'CP/단기사채', None, '현금성', '4,5', ''),
        ('CP/단기사채(무등급)', 'CP/단기사채', None, '현금성', '4,5', ''),

        # 채권
        ('국고채(AAA~AA-)', '채권', None, '채권', '1', ''),
        ('통안채(AAA~AA-)', '채권', None, '채권', '1', ''),
        ('지방채(AAA~AA-)', '채권', None, '채권', '1', ''),
        ('정부보증채(AAA-AA-)', '채권', None, '채권', '1', ''),
        ('회사채(A+~A-)', '채권', None, '채권', '2', ''),
        ('금융채(A+~A-)', '채권', None, '채권', '2', ''),
        ('회사채(BBB+~BBB-)', '채권', None, '채권', '3', ''),
        ('금융채(BBB+~BBB-)', '채권', None, '채권', '3', ''),
        ('하이일드채(BB+~BB-)', '채권', None, '채권', '4', ''),
        ('주식관련사채(BW)', '채권', None, '채권', '4', ''),
        ('주식관련사채(CB)', '채권', None, '채권', '4', ''),
        ('투기등급채권(B+이하)', '채권', None, '채권', '5', ''),
        ('무등급채권', '채권', None, '채권', '5', ''),

        # 펀드 - 채권형
        ('MMF(6등급)', '펀드', '채권형', '현금성', '1', ''),
        ('단기국공채(6등급)', '펀드', '채권형', '현금성', '1', ''),
        ('국공채(5등급)', '펀드', '채권형', '채권', '2', ''),
        ('단기우량채(5등급)', '펀드', '채권형', '채권', '2', ''),
        ('채권혼합형(4등급)', '펀드', '채권형', '채권', '3', ''),
        ('중장기채권형(4등급)', '펀드', '채권형', '채권', '3', ''),

        # 펀드 - 성장형
        ('주식혼합형(3등급)', '펀드', '성장형', '주식(성장)', '4', ''),
        ('자산배분형(3등급)', '펀드', '성장형', '대체/리츠', '4', '자산배분형펀드는 주식,채권,원자재,부동산 등을 섞어 운용. 그러므로 주식(성장) 군에 포함시키는 경우 주식노출 비중이 왜곡될 수 있을 것 같아 대체/리츠로 분류했으며, 성장형으로 분류한 이유는 위험등급.'),
        ('국내주식형(1~2등급)', '펀드', '성장형', '주식(성장)', '5', ''),
        ('해외주식형(1~2등급)', '펀드', '성장형', '주식(성장)', '5', ''),
        ('섹터(1~2등급)', '펀드', '성장형', '주식(성장)', '5', ''),
        ('테마(1~2등급)', '펀드', '성장형', '주식(성장)', '5', ''),
        ('레버리지(1~2등급)', '펀드', '성장형', '주식(성장)', '5', ''),
        ('인버스(1~2등급)', '펀드', '성장형', '주식(성장)', '5', ''),

        # 펀드 - 기타
        ('대체투자(1~2등급)', '펀드', None, '대체/리츠', '5', ''),
        ('파생상품(1~2등급)', '펀드', None, '대체/리츠', '5', ''),

        # 펀드 - 배당형
        ('배당주 펀드', '펀드', '배당형', '주식(배당)', '3,4', ''),

        # ETF - 채권형
        ('채권 ETF', 'ETF', '채권형', '채권', '1', ''),

        # ETF - 배당형
        ('저변동 ETF', 'ETF', '배당형', '주식(배당)', '2', ''),
        ('배당주/커버드콜 ETF', 'ETF', '배당형', '주식(배당)', '3,4', ''),

        # ETF - 성장형
        ('주식 ETF(지수형)', 'ETF', '성장형', '주식(성장)', '3', ''),
        ('테마 ETF', 'ETF', '성장형', '주식(성장)', '4', ''),
        ('해외 ETF', 'ETF', '성장형', '주식(성장)', '4', ''),
        ('이머징 ETF', 'ETF', '성장형', '주식(성장)', '4', ''),
        ('레버리지 ETF', 'ETF', '성장형', '주식(성장)', '5', ''),
        ('인버스 ETF', 'ETF', '성장형', '주식(성장)', '5', ''),
        ('골드/원자재 선물 ETF', 'ETF', '성장형', '대체/리츠', '4,5', ''),

        # 파생결합증권
        ('원금보장형', '파생결합증권', None, '채권', '1', ''),
        ('원금부분보장형(95% 이상)', '파생결합증권', None, '대체/리츠', '2', ''),
        ('원금부분보장형(90~95%)', '파생결합증권', None, '대체/리츠', '3', ''),
        ('원금부분보장형(80~90%)', '파생결합증권', None, '대체/리츠', '4', ''),
        ('원금비보장형', '파생결합증권', None, '대체/리츠', '5', ''),
        ('원금손실형 ELW', '파생결합증권', None, '대체/리츠', '5', ''),

        # 파생결합사채
        ('원금지급형', '파생결합사채', None, '채권', '2,3,4,5', ''),

        # 주식 - 성장형
        ('일반주식', '주식', '성장형', '주식(성장)', '4,5', ''),
        ('신용거래', '주식', '성장형', '주식(성장)', '5', ''),
        ('투자경고종목', '주식', '성장형', '주식(성장)', '5', ''),
        ('투자위험종목', '주식', '성장형', '주식(성장)', '5', ''),
        ('관리종목', '주식', '성장형', '주식(성장)', '5', ''),
        ('비상장주식', '주식', '성장형', '주식(성장)', '5', ''),

        # 주식 - 배당형
        ('배당주/우선주', '주식', '배당형', '주식(배당)', '3,4,5', ''),

        # 선물옵션
        ('선물옵션', '선물옵션', None, '대체/리츠', '5', '특정 시점에 미리 정한 가격으로 자산을 사고팔기로 약속한 파생계약은 (소유보다는) 방향성에 베팅하는 \'전략\'의 성격이 강하고 주식과 상관관계가 낮아(장폭락 때 수익을 내거나 시장과 상관없이 절대수익 창출 가능) 대체/리츠의 범주로 분류해 봄'),

        # 대체투자
        ('안정형 리츠', '대체투자', None, '대체/리츠', '3', ''),
        ('인프라펀드', '대체투자', None, '대체/리츠', '3', ''),
        ('리츠 전반', '대체투자', None, '대체/리츠', '4', ''),
        ('원자재 ETF', '대체투자', None, '대체/리츠', '4', ''),
        ('금', '대체투자', None, '대체/리츠', '4', ''),
        ('귀금속', '대체투자', None, '대체/리츠', '4', ''),
        ('가상자산', '대체투자', None, '대체/리츠', '5', ''),
        ('사모펀드', '대체투자', None, '대체/리츠', '5', ''),
    ]

    product_count = 0
    for prod_detail_name, prod_group_name, prod_type, asset_class_name, risk_str, desc in products_data:
        # ProductDetail 생성
        prod_detail_code = f"{prod_group_name}_{prod_detail_name}".replace('/', '_').replace('(', '').replace(')', '').replace(' ', '_')

        product_detail = ProductDetail(
            prod_detail_code=prod_detail_code,
            prod_detail_name_kr=prod_detail_name,
            prod_group_id=prod_groups[prod_group_name].id,
            prod_type=prod_type,
            desc=desc
        )
        session.add(product_detail)
        session.flush()

        # AssetProductMapping 생성 (자산군과 세부상품 매핑)
        asset_mapping = AssetProductMapping(
            asset_class_id=asset_classes[asset_class_name].id,
            prod_detail_id=product_detail.id,
            sort_order=product_count
        )
        session.add(asset_mapping)

        # ProductRiskMapping 생성 (위험수용성향 매핑)
        risk_codes = parse_risk_codes(risk_str)
        for risk_code in risk_codes:
            if risk_code in risk_tolerances:
                risk_mapping = ProductRiskMapping(
                    prod_detail_id=product_detail.id,
                    risk_tolerance_id=risk_tolerances[risk_code].id
                )
                session.add(risk_mapping)

        product_count += 1

    session.commit()
    print(f"✓ 세부상품 데이터 초기화 완료 ({product_count}개 상품)")


def main():
    """메인 초기화 함수"""
    print("=" * 70)
    print("포트폴리오 추천 시스템 - 데이터베이스 초기화 (v2)")
    print("=" * 70)

    # 데이터베이스 초기화
    init_database()

    # 세션 생성
    session = SessionLocal()

    try:
        # 기본 참조 데이터 초기화
        print("\n[1/6] 위험수용성향 데이터 초기화...")
        init_risk_tolerance(session)

        print("\n[2/6] 포트폴리오 유형 데이터 초기화...")
        init_portfolio(session)

        print("\n[3/6] 자산군 데이터 초기화...")
        init_asset_class(session)

        print("\n[4/6] 포트폴리오 배분 비중 데이터 초기화...")
        init_portfolio_allocation(session)

        print("\n[5/6] 금융상품군 데이터 초기화...")
        init_product_group(session)

        print("\n[6/6] 세부상품 데이터 초기화...")
        init_product_detail(session)

        print("\n" + "=" * 70)
        print("데이터베이스 초기화 완료!")
        print("=" * 70)

        # 데이터 통계
        print("\n📊 데이터 통계:")
        print(f"  - 위험수용성향: {session.query(RiskTolerance).count()}개")
        print(f"  - 포트폴리오 유형: {session.query(Portfolio).count()}개")
        print(f"  - 자산군: {session.query(AssetClass).count()}개")
        print(f"  - 포트폴리오 배분: {session.query(PortfolioAllocation).count()}개")
        print(f"  - 금융상품군: {session.query(ProductGroup).count()}개")
        print(f"  - 세부상품: {session.query(ProductDetail).count()}개")
        print(f"  - 자산-상품 매핑: {session.query(AssetProductMapping).count()}개")
        print(f"  - 상품-위험성향 매핑: {session.query(ProductRiskMapping).count()}개")

    except Exception as e:
        print(f"\n❌ 오류 발생: {e}")
        import traceback
        traceback.print_exc()
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == '__main__':
    main()
