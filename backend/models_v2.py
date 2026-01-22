"""
새로운 데이터베이스 모델 (v2)
PDF의 영문 필드명을 기반으로 설계
"""

from sqlalchemy import Column, Integer, String, Float, ForeignKey, Table
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


# ============================================================================
# 관리되어야 하는 기본 테이블
# ============================================================================

class RiskTolerance(Base):
    """위험수용성향 관리 테이블"""
    __tablename__ = 'risk_tolerance'

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(Integer, unique=True, nullable=False)  # 1, 2, 3, 4, 5
    name_kr = Column(String(50), nullable=False)  # 안정형, 안정추구형, 위험수익중간형, 적극투자형, 공격투자형
    name_en = Column(String(50), nullable=False)  # Conservative, Moderately Conservative, Balanced, Moderately Aggressive, Aggressive
    description = Column(String(200))

    # Relationships
    portfolio_allocations = relationship('PortfolioAllocation', back_populates='risk_tolerance')
    product_risk_mappings = relationship('ProductRiskMapping', back_populates='risk_tolerance')


class Portfolio(Base):
    """포트폴리오 관리 테이블 (총수익포트폴리오, 소득포트폴리오)"""
    __tablename__ = 'portfolio'

    id = Column(Integer, primary_key=True, autoincrement=True)
    port_code = Column(String(20), unique=True, nullable=False)  # total_return, income
    port_name_kr = Column(String(50), nullable=False)  # 총수익포트폴리오, 소득포트폴리오
    port_name_en = Column(String(50))  # Total Return Portfolio, Income Portfolio
    age_criteria = Column(String(100))  # 만 60세 미만, 만 60세 이상
    description = Column(String(200))

    # Relationships
    allocations = relationship('PortfolioAllocation', back_populates='portfolio')


class AssetClass(Base):
    """자산군 관리 테이블"""
    __tablename__ = 'asset_class'

    id = Column(Integer, primary_key=True, autoincrement=True)
    asset_class_code = Column(String(20), unique=True, nullable=False)  # cash, bond, equity_growth, equity_dividend, alternative
    asset_class_name_kr = Column(String(50), nullable=False)  # 현금성, 채권, 주식(성장), 주식(배당), 대체/리츠
    asset_class_name_en = Column(String(50))  # Cash, Bond, Equity(Growth), Equity(Dividend), Alternative/REITs
    sort_order = Column(Integer)
    description = Column(String(200))

    # Relationships
    portfolio_allocations = relationship('PortfolioAllocation', back_populates='asset_class')
    asset_product_mappings = relationship('AssetProductMapping', back_populates='asset_class')


class ProductGroup(Base):
    """금융상품군 관리 테이블 (예적금, CMA, 펀드, ETF 등)"""
    __tablename__ = 'prod_group'

    id = Column(Integer, primary_key=True, autoincrement=True)
    prod_group_code = Column(String(20), unique=True, nullable=False)
    prod_group_name_kr = Column(String(50), nullable=False)  # 예적금, CMA, RP, CP/단기사채, 채권, 펀드, ETF, 파생결합증권, 파생결합사채, 주식, 선물옵션, 대체투자
    prod_group_name_en = Column(String(50))
    sort_order = Column(Integer)
    description = Column(String(200))

    # Relationships
    product_details = relationship('ProductDetail', back_populates='product_group')


class ProductDetail(Base):
    """세부상품 관리 테이블"""
    __tablename__ = 'prod_detail'

    id = Column(Integer, primary_key=True, autoincrement=True)
    prod_detail_code = Column(String(50), unique=True, nullable=False)
    prod_detail_name_kr = Column(String(100), nullable=False)  # 정기예금, MMF(6등급), 국내주식형(1~2등급) 등
    prod_detail_name_en = Column(String(100))

    # Foreign Keys
    prod_group_id = Column(Integer, ForeignKey('prod_group.id'), nullable=False)

    # 상품성격 (prod_type): 채권형, 성장형, 배당형 등
    prod_type = Column(String(50))  # NULL 가능 (채권형, 성장형, 배당형, -는 NULL)

    # 비고
    desc = Column(String(500))

    # Relationships
    product_group = relationship('ProductGroup', back_populates='product_details')
    product_group_mappings = relationship('ProductGroupMapping', back_populates='product_detail')
    product_risk_mappings = relationship('ProductRiskMapping', back_populates='product_detail')
    asset_product_mappings = relationship('AssetProductMapping', back_populates='product_detail')


# ============================================================================
# 관계 테이블 (Mapping Tables)
# ============================================================================

class PortfolioAllocation(Base):
    """
    관계테이블 1: 포트폴리오별 자산군별 위험성향별 배분율 관리

    예: 총수익포트폴리오 + 안정형 + 현금성 = 20%
    """
    __tablename__ = 'portfolio_allocation'

    id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    portfolio_id = Column(Integer, ForeignKey('portfolio.id'), nullable=False)
    asset_class_id = Column(Integer, ForeignKey('asset_class.id'), nullable=False)
    risk_tolerance_id = Column(Integer, ForeignKey('risk_tolerance.id'), nullable=False)

    # 배분 비중 (%)
    allocation_pct = Column(Float, nullable=False)

    # Relationships
    portfolio = relationship('Portfolio', back_populates='allocations')
    asset_class = relationship('AssetClass', back_populates='portfolio_allocations')
    risk_tolerance = relationship('RiskTolerance', back_populates='portfolio_allocations')

    # Unique constraint: 포트폴리오 + 자산군 + 위험성향 조합은 유일
    __table_args__ = (
        {'sqlite_autoincrement': True},
    )


class ProductGroupMapping(Base):
    """
    관계테이블 2: 세부상품별 금융상품군 매핑 (정보성)

    실제로는 ProductDetail에 prod_group_id FK가 있어서 이미 매핑되어 있지만,
    추가적인 정보나 다대다 관계가 필요한 경우를 위한 테이블
    """
    __tablename__ = 'prod_group_mapping'

    id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    prod_detail_id = Column(Integer, ForeignKey('prod_detail.id'), nullable=False)

    # 추가 정보 필드 (필요시)
    sort_order = Column(Integer)
    is_primary = Column(Integer, default=1)  # 1: 주요 상품군, 0: 부차적 상품군

    # Relationships
    product_detail = relationship('ProductDetail', back_populates='product_group_mappings')


class ProductRiskMapping(Base):
    """
    관계테이블 3: 세부상품별 제시가능한 위험수용성향 매핑

    예: 정기예금 → 위험성향 1,2,3,4,5 모두 가능
        국내주식형(1~2등급) → 위험성향 5만 가능
    """
    __tablename__ = 'prod_risk_mapping'

    id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    prod_detail_id = Column(Integer, ForeignKey('prod_detail.id'), nullable=False)
    risk_tolerance_id = Column(Integer, ForeignKey('risk_tolerance.id'), nullable=False)

    # Relationships
    product_detail = relationship('ProductDetail', back_populates='product_risk_mappings')
    risk_tolerance = relationship('RiskTolerance', back_populates='product_risk_mappings')

    # Unique constraint
    __table_args__ = (
        {'sqlite_autoincrement': True},
    )


class AssetProductMapping(Base):
    """
    관계테이블 4: 자산군별 위험성향별 세부상품 매핑

    예: 현금성 자산군에 속하는 세부상품들을 매핑
    이 테이블과 ProductRiskMapping을 함께 조인하면
    "현금성 + 안정형(1)에 제시 가능한 세부상품" 조회 가능
    """
    __tablename__ = 'asset_prod_mapping'

    id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    asset_class_id = Column(Integer, ForeignKey('asset_class.id'), nullable=False)
    prod_detail_id = Column(Integer, ForeignKey('prod_detail.id'), nullable=False)

    # 정렬 순서 (같은 자산군 내에서의 상품 표시 순서)
    sort_order = Column(Integer)

    # Relationships
    asset_class = relationship('AssetClass', back_populates='asset_product_mappings')
    product_detail = relationship('ProductDetail', back_populates='asset_product_mappings')

    # Unique constraint
    __table_args__ = (
        {'sqlite_autoincrement': True},
    )


# ============================================================================
# 헬퍼 함수
# ============================================================================

def get_portfolio_recommendation(session, age, risk_tolerance_code):
    """
    나이와 위험수용성향에 따른 포트폴리오 추천

    Args:
        session: SQLAlchemy session
        age: 현재 나이
        risk_tolerance_code: 위험수용성향 코드 (1~5)

    Returns:
        포트폴리오 배분 정보
    """
    RETIREMENT_AGE = 60

    # 포트폴리오 유형 결정
    if age < RETIREMENT_AGE:
        port_code = 'total_return'
    else:
        port_code = 'income'

    # 데이터 조회
    portfolio = session.query(Portfolio).filter_by(port_code=port_code).first()
    risk_tolerance = session.query(RiskTolerance).filter_by(code=risk_tolerance_code).first()

    if not portfolio or not risk_tolerance:
        return None

    # 자산 배분 비중 조회
    allocations = session.query(
        PortfolioAllocation, AssetClass
    ).join(
        AssetClass
    ).filter(
        PortfolioAllocation.portfolio_id == portfolio.id,
        PortfolioAllocation.risk_tolerance_id == risk_tolerance.id
    ).order_by(
        AssetClass.sort_order
    ).all()

    result = {
        'portfolio_type': portfolio.port_name_kr,
        'portfolio_code': portfolio.port_code,
        'risk_profile': risk_tolerance.name_kr,
        'risk_code': risk_tolerance.code,
        'age': age,
        'allocations': [
            {
                'asset_class': asset_class.asset_class_name_kr,
                'asset_class_code': asset_class.asset_class_code,
                'percentage': allocation.allocation_pct
            }
            for allocation, asset_class in allocations
        ]
    }

    return result


def get_products_by_asset_and_risk(session, asset_class_code, risk_tolerance_code):
    """
    자산군과 위험수용성향에 맞는 세부상품 목록 조회

    Args:
        session: SQLAlchemy session
        asset_class_code: 자산군 코드 (예: 'cash', 'bond', 'equity_growth')
        risk_tolerance_code: 위험수용성향 코드 (1~5)

    Returns:
        세부상품 목록
    """
    # 자산군과 위험성향 조회
    asset_class = session.query(AssetClass).filter_by(asset_class_code=asset_class_code).first()
    risk_tolerance = session.query(RiskTolerance).filter_by(code=risk_tolerance_code).first()

    if not asset_class or not risk_tolerance:
        return []

    # 쿼리: AssetProductMapping과 ProductRiskMapping을 조인하여
    # 해당 자산군이면서 해당 위험성향에 맞는 상품 조회
    products = session.query(
        ProductDetail, ProductGroup
    ).join(
        AssetProductMapping, ProductDetail.id == AssetProductMapping.prod_detail_id
    ).join(
        ProductRiskMapping, ProductDetail.id == ProductRiskMapping.prod_detail_id
    ).join(
        ProductGroup, ProductDetail.prod_group_id == ProductGroup.id
    ).filter(
        AssetProductMapping.asset_class_id == asset_class.id,
        ProductRiskMapping.risk_tolerance_id == risk_tolerance.id
    ).order_by(
        ProductGroup.sort_order,
        AssetProductMapping.sort_order,
        ProductDetail.id
    ).all()

    result = []
    for product_detail, product_group in products:
        result.append({
            'prod_detail': product_detail.prod_detail_name_kr,
            'prod_group': product_group.prod_group_name_kr,
            'prod_type': product_detail.prod_type if product_detail.prod_type else '-',
            'asset_class': asset_class.asset_class_name_kr,
            'desc': product_detail.desc if product_detail.desc else ''
        })

    return result


def get_all_products_with_info(session):
    """
    모든 세부상품 정보를 금융상품군, 자산군, 위험성향과 함께 조회

    Returns:
        전체 상품 목록 (디버깅 및 관리 목적)
    """
    products = session.query(
        ProductDetail, ProductGroup, AssetClass
    ).join(
        ProductGroup, ProductDetail.prod_group_id == ProductGroup.id
    ).join(
        AssetProductMapping, ProductDetail.id == AssetProductMapping.prod_detail_id
    ).join(
        AssetClass, AssetProductMapping.asset_class_id == AssetClass.id
    ).order_by(
        ProductGroup.sort_order,
        ProductDetail.id
    ).all()

    result = []
    for product_detail, product_group, asset_class in products:
        # 해당 상품의 위험성향 조회
        risk_tolerances = session.query(RiskTolerance).join(
            ProductRiskMapping
        ).filter(
            ProductRiskMapping.prod_detail_id == product_detail.id
        ).order_by(
            RiskTolerance.code
        ).all()

        risk_codes = [rt.code for rt in risk_tolerances]

        result.append({
            'prod_detail': product_detail.prod_detail_name_kr,
            'prod_group': product_group.prod_group_name_kr,
            'prod_type': product_detail.prod_type if product_detail.prod_type else '-',
            'asset_class': asset_class.asset_class_name_kr,
            'risk_tolerance': ','.join(map(str, risk_codes)),
            'desc': product_detail.desc if product_detail.desc else ''
        })

    return result
