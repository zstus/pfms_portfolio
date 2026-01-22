"""
Flask API 서버 (v2)
새로운 데이터베이스 스키마 기반
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import json
import os
import re

from database_v2 import SessionLocal
from models_v2 import (
    RiskTolerance, Portfolio, AssetClass, ProductGroup, ProductDetail,
    get_portfolio_recommendation, get_products_by_asset_and_risk, get_all_products_with_info
)

# Flask 앱 초기화
app = Flask(__name__,
            static_folder='../frontend',
            static_url_path='')
CORS(app)

# 데이터베이스 확인
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, 'database', 'portfolio_v2.db')


def load_env_file():
    """루트 .env 파일을 읽어 환경 변수 설정"""
    env_path = os.path.join(BASE_DIR, '.env')
    if not os.path.exists(env_path):
        return

    try:
        with open(env_path, 'r', encoding='utf-8') as env_file:
            for line in env_file:
                stripped = line.strip()
                if not stripped or stripped.startswith('#'):
                    continue
                if '=' not in stripped:
                    continue
                key, value = stripped.split('=', 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = value
    except Exception as exc:
        print(f".env 파일 로드 실패: {exc}")


load_env_file()

if not os.path.exists(DB_PATH):
    print("⚠️  데이터베이스가 존재하지 않습니다. init_db_v2.py를 먼저 실행해주세요.")
    print(f"실행 명령: python backend/init_db_v2.py")


@app.route('/')
def index():
    """메인 페이지"""
    return send_from_directory(app.static_folder, 'index.html')


@app.route('/api/health', methods=['GET'])
def health_check():
    """서버 상태 확인"""
    return jsonify({
        'status': 'healthy',
        'message': '포트폴리오 추천 시스템 API 서버 (v2)',
        'database': 'portfolio_v2.db'
    }), 200


@app.route('/api/risk-tolerance', methods=['GET'])
def get_risk_tolerance_list():
    """위험수용성향 목록 조회"""
    session = SessionLocal()
    try:
        risk_tolerances = session.query(RiskTolerance).order_by(RiskTolerance.code).all()

        result = [
            {
                'id': rt.id,
                'code': rt.code,
                'name_kr': rt.name_kr,
                'name_en': rt.name_en,
                'description': rt.description
            }
            for rt in risk_tolerances
        ]

        return jsonify(result), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()


@app.route('/api/asset-classes', methods=['GET'])
def get_asset_classes_list():
    """자산군 목록 조회"""
    session = SessionLocal()
    try:
        asset_classes = session.query(AssetClass).order_by(AssetClass.sort_order).all()

        result = [
            {
                'id': ac.id,
                'code': ac.asset_class_code,
                'name_kr': ac.asset_class_name_kr,
                'name_en': ac.asset_class_name_en,
                'description': ac.description
            }
            for ac in asset_classes
        ]

        return jsonify(result), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()


@app.route('/api/portfolio/recommend', methods=['POST'])
def recommend_portfolio():
    """포트폴리오 추천"""
    try:
        data = request.get_json()

        # 입력 검증
        if 'age' not in data or 'risk_tolerance_code' not in data:
            return jsonify({'error': '나이(age)와 위험수용성향(risk_tolerance_code)을 입력해주세요.'}), 400

        age = int(data['age'])
        risk_tolerance_code = int(data['risk_tolerance_code'])

        if age < 0 or age > 120:
            return jsonify({'error': '올바른 나이를 입력해주세요.'}), 400

        if risk_tolerance_code < 1 or risk_tolerance_code > 5:
            return jsonify({'error': '위험수용성향은 1~5 사이의 값이어야 합니다.'}), 400

        session = SessionLocal()
        try:
            # 포트폴리오 추천
            recommendation = get_portfolio_recommendation(session, age, risk_tolerance_code)

            if not recommendation:
                return jsonify({'error': '포트폴리오를 찾을 수 없습니다.'}), 404

            return jsonify(recommendation), 200
        finally:
            session.close()

    except ValueError:
        return jsonify({'error': '올바른 형식의 데이터를 입력해주세요.'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/products', methods=['GET'])
def get_products():
    """상품 목록 조회 (자산군 + 위험성향 필터)"""
    session = SessionLocal()
    try:
        # 쿼리 파라미터
        asset_class_code = request.args.get('asset_class_code')
        risk_tolerance_code = request.args.get('risk_tolerance_code', type=int)

        if not asset_class_code or not risk_tolerance_code:
            return jsonify({'error': '자산군 코드(asset_class_code)와 위험수용성향(risk_tolerance_code)을 입력해주세요.'}), 400

        # 상품 목록 조회
        products = get_products_by_asset_and_risk(session, asset_class_code, risk_tolerance_code)

        return jsonify(products), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()


@app.route('/api/products/all', methods=['GET'])
def get_all_products():
    """전체 상품 목록 조회 (디버깅용)"""
    session = SessionLocal()
    try:
        products = get_all_products_with_info(session)
        return jsonify(products), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()


@app.route('/api/product-groups', methods=['GET'])
def get_product_groups():
    """금융상품군 목록 조회"""
    session = SessionLocal()
    try:
        product_groups = session.query(ProductGroup).order_by(ProductGroup.sort_order).all()

        result = [
            {
                'id': pg.id,
                'code': pg.prod_group_code,
                'name_kr': pg.prod_group_name_kr,
                'name_en': pg.prod_group_name_en
            }
            for pg in product_groups
        ]

        return jsonify(result), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()


@app.route('/api/portfolios', methods=['GET'])
def get_portfolios():
    """포트폴리오 유형 목록 조회"""
    session = SessionLocal()
    try:
        portfolios = session.query(Portfolio).all()

        result = [
            {
                'id': p.id,
                'code': p.port_code,
                'name_kr': p.port_name_kr,
                'name_en': p.port_name_en,
                'age_criteria': p.age_criteria,
                'description': p.description
            }
            for p in portfolios
        ]

        return jsonify(result), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()


@app.route('/api/ai-advice', methods=['POST'])
def get_ai_advice():
    """AI 포트폴리오 조언 생성"""
    try:
        data = request.get_json()

        if not data:
            return jsonify({'error': '요청 본문이 필요합니다.'}), 400

        portfolio_data = data.get('portfolio_data')
        if not isinstance(portfolio_data, dict):
            return jsonify({'error': 'portfolio_data가 필요합니다.'}), 400

        raw_goals = data.get('financial_goals')
        if raw_goals is None:
            financial_goals = []
        elif isinstance(raw_goals, list):
            financial_goals = raw_goals
        else:
            financial_goals = [raw_goals]

        if not financial_goals:
            legacy_goal = {
                'goal_name': data.get('goal_type'),
                'goal_period': data.get('goal_timing'),
                'goal_amount': data.get('goal_amount')
            }
            if legacy_goal['goal_name'] or legacy_goal['goal_amount']:
                financial_goals = [legacy_goal]

        if not financial_goals:
            return jsonify({'error': 'financial_goals가 필요합니다.'}), 400

        try:
            portfolio_summary = build_portfolio_summary(portfolio_data)
            goals_summary = build_financial_goal_summary(financial_goals)
        except ValueError as exc:
            return jsonify({'error': str(exc)}), 400

        goal_categories = categorize_goals(goals_summary)

        # OpenAI API 키 (환경 변수)
        api_key = os.getenv('OPENAI_API_KEY')

        if not api_key:
            advice = generate_demo_advice(portfolio_summary, goals_summary)
            return jsonify({
                'advice': advice,
                'is_demo': True,
                'message': 'OpenAI API 키가 설정되지 않아 데모 응답을 반환합니다.'
            }), 200

        # OpenAI API 호출
        try:
            from openai import OpenAI
            client = OpenAI(api_key=api_key)

            system_prompt = build_system_prompt(portfolio_summary, goal_categories)
            prompt = build_prompt(portfolio_summary, goals_summary, goal_categories)

            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=1000
            )

            advice = response.choices[0].message.content

            return jsonify({
                'advice': advice,
                'is_demo': False
            }), 200

        except Exception as e:
            print(f"OpenAI API 호출 실패: {str(e)}")
            import traceback
            traceback.print_exc()
            # API 호출 실패 시 데모 응답
            advice = generate_demo_advice(portfolio_summary, goals_summary)
            return jsonify({
                'advice': advice,
                'is_demo': True,
                'message': f'AI API 호출 실패: {str(e)}'
            }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


def build_portfolio_summary(portfolio_data):
    """포트폴리오 데이터를 자산군별 JSON 구조로 정리"""
    portfolio_type = portfolio_data.get('portfolio_type') or portfolio_data.get('portfolioType')
    risk_profile = portfolio_data.get('risk_profile') or portfolio_data.get('riskProfile')

    asset_entries = []
    raw_breakdown = portfolio_data.get('asset_breakdown')

    if isinstance(raw_breakdown, list):
        for asset in raw_breakdown:
            asset_entries.append(_build_asset_entry(asset.get('asset_class') or asset.get('name'), asset))
    else:
        legacy_map = {
            'cash_data': '현금성',
            'bond_data': '채권',
            'equity_growth_data': '주식(성장)',
            'equity_dividend_data': '주식(배당)',
            'alternative_data': '대체/리츠'
        }
        for key, label in legacy_map.items():
            asset_info = portfolio_data.get(key)
            if asset_info:
                asset_entries.append(_build_asset_entry(label, asset_info))

    asset_entries = [entry for entry in asset_entries if entry]

    if not asset_entries:
        raise ValueError('포트폴리오 자산 배분 정보가 필요합니다.')

    return {
        'portfolio_type': portfolio_type,
        'risk_profile': risk_profile,
        'asset_allocation': asset_entries
    }


def _build_asset_entry(asset_class_name, asset_info):
    if not isinstance(asset_info, dict):
        return None

    name = asset_info.get('asset_class') or asset_class_name
    percentage = _to_number(asset_info.get('percentage'))
    asset_code = asset_info.get('asset_class_code') or asset_info.get('asset_code')
    product_groups = normalize_product_groups(
        asset_info.get('product_groups') or asset_info.get('products')
    )

    entry = {
        'asset_class': name,
        'percentage': percentage,
        'product_groups': product_groups
    }

    if asset_code:
        entry['asset_class_code'] = asset_code

    return entry


def build_financial_goal_summary(financial_goals):
    """재무목표 배열을 정규화"""
    if not isinstance(financial_goals, list):
        raise ValueError('financial_goals는 리스트여야 합니다.')

    normalized = []
    for goal in financial_goals:
        if not isinstance(goal, dict):
            continue

        goal_name = goal.get('goal_name') or goal.get('name') or goal.get('type')
        goal_period = (
            goal.get('goal_period') or goal.get('period') or goal.get('goal_timing')
            or goal.get('time_horizon') or goal.get('timing')
        )
        goal_currency_hint = (goal.get('goal_currency') or goal.get('currency') or goal.get('amount_unit'))

        raw_amount = goal.get('goal_amount') or goal.get('amount') or goal.get('target_amount')
        if isinstance(goal_currency_hint, str) and goal_currency_hint.upper() == 'KRW':
            goal_amount = _to_number(raw_amount)
            goal_currency = 'KRW'
        else:
            goal_amount = _to_won(raw_amount)
            goal_currency = 'KRW' if isinstance(goal_amount, (int, float)) else goal_currency_hint

        normalized.append({
            'goal_name': goal_name,
            'goal_period': goal_period,
            'goal_amount': goal_amount,
            'goal_currency': goal_currency
        })

    normalized = [goal for goal in normalized if goal['goal_name']]

    if not normalized:
        raise ValueError('재무목표 정보가 필요합니다.')

    return normalized


def normalize_product_groups(raw_groups):
    """상품군 데이터를 일관된 형태로 변환"""
    if not raw_groups:
        return []

    formatted = []

    if isinstance(raw_groups, dict):
        iterable = raw_groups.items()
    elif isinstance(raw_groups, list):
        iterable = [(group.get('display_name'), group) for group in raw_groups]
    else:
        iterable = []

    for display_name, info in iterable:
        info = info or {}
        products = info.get('products')
        if isinstance(products, list):
            product_list = products
        elif products:
            product_list = [products]
        else:
            product_list = []

        entry = {
            'group_name': info.get('group_name') or info.get('prod_group') or display_name,
            'display_label': display_name or info.get('group_name') or info.get('prod_group'),
            'product_type': info.get('product_type') or info.get('prod_type'),
            'products': product_list
        }
        formatted.append(entry)

    return formatted


def _to_number(value):
    try:
        if value is None:
            return None
        number = float(value)
        if number.is_integer():
            return int(number)
        return number
    except (TypeError, ValueError):
        return value


def _to_won(value):
    number = _to_number(value)
    if isinstance(number, (int, float)):
        return int(number * 10000)
    return number


def _format_won(value):
    if isinstance(value, (int, float)):
        return f"{int(value):,}원"
    return str(value or '-')


def build_prompt(portfolio_summary, goals_summary, goal_categories=None):
    """AI 프롬프트 생성"""
    if goal_categories is None:
        goal_categories = categorize_goals(goals_summary)

    portfolio_json = json.dumps(portfolio_summary, ensure_ascii=False, indent=2)
    goals_json = json.dumps(goals_summary, ensure_ascii=False, indent=2)

    goal_cluster_summary = (
        f"단기(< 1년): {_format_goal_cluster(goal_categories['short'])}\n"
        f"중기(1~5년): {_format_goal_cluster(goal_categories['mid'])}\n"
        f"장기(> 5년): {_format_goal_cluster(goal_categories['long'])}"
    )

    prompt = f"""아래는 고객의 은퇴 전 포트폴리오 구성과 재무목표 정보입니다. JSON을 먼저 살펴본 뒤 그 의미를 설명하고 제안을 작성해 주세요.

## 은퇴 전 포트폴리오 정보 (JSON)
{portfolio_json}

위 포트폴리오 JSON은 유형, 위험성향, 자산군별 비중, 자산군별 추천 금융상품군과 세부 상품을 보여줍니다. 재무목표에 대한 제언을 할 때 이 세부상품 안에서 제시를 꼭 해주세요. 

## 고객 재무목표 정보 (JSON)
{goals_json}

위 재무목표 JSON은 고객의 재무목표에요. 각 목표의 이름, 필요 기간, 목표 금액(원 단위)과 통화 정보를 보여주고 있습니다.

## 목표 기간별 분류
{goal_cluster_summary}

이 정보 안에서, 고객이 가용한 포트폴리오 금융상품 및 비중을 활용하여 재무목표를 달성하기 위한 가장 심플하면서도 적절한 제안을 만들어주세요."""

    return prompt


def build_system_prompt(portfolio_summary, goal_categories):
    risk_profile = portfolio_summary.get('risk_profile') or '알 수 없는'
    short_names = _goal_names(goal_categories['short'])
    mid_names = _goal_names(goal_categories['mid'])
    long_names = _goal_names(goal_categories['long'])

    return (
        "당신은 고객의 재무목표 달성 기간에 맞춰 알고리즘이 제안한 포트폴리오 바구니를 전략적으로 배치하는 '최적 자산 배분 전략가'입니다.\n\n"
        "다음의 규칙대로 포트폴리오 조언을 생성해주세요. 먼저 '고객님의 위험수용성향 및 상황을 고려하여 아래처럼 포트폴리오 및 세부상품 제안을 드렸으니 참고하세요'로 시작할 것.\n\n"
        "그리고, 바로 고객의 재무목표에 대한 세부조언을 해주세요. 고객의 재무목표는 기간별로 1년미만, 1~5년, 5년이상으로 분류되어 있습니다. \n"
        "조언 문장에서는 단기재무목표, 중기재무목표, 장기재무목표를 위해 json으로 전달된 포트폴리오 내 금융상품군 안에서 각각 어떤 방식으로 운용해야 하는지 효과적이면서도 간결하게 설명해주세요.\n\n"
        "조언 문장에는 재무목표만 언급하고 '1년이내','1~5년','5년미만' 같은 시기나 목표금액을 절대 언급하지 마시오! 재무목표별 가장 핵심내용 1문장으로 표현하고, 재무목표달성을 위한 금융상품군 선택 및 이유를 담아주세요. \n\n"
        "문장은 엔터를 치지말고 계속 이어서 연결해서 제안해주세요. 고객님께서는 어떤 재무목표를 가지고 계신데 어떤 이유로 어떤 금융상품을 운용하는게 좋다는 문장을 만들어주세요. 전체적으로 하나의 문단이 의미있게 구성되도록 자연스럽게 문장을 구사해주세요.\n\n"
    )


def generate_demo_advice(portfolio_summary, goals_summary):
    """데모용 조언 생성 (API 키가 없을 때)"""
    lines = []

    lines.append('■ 재무목표 요약')
    for goal in goals_summary:
        amount = goal.get('goal_amount')
        amount_text = _format_won(amount)
        period_text = goal.get('goal_period') or '기간 미정'
        lines.append(f"- {goal.get('goal_name')}: {period_text}까지 {amount_text}")

    lines.append('')
    lines.append('■ 현재 포트폴리오 분석')
    portfolio_title = f"{portfolio_summary.get('portfolio_type', '')} ({portfolio_summary.get('risk_profile', '')})"
    lines.append(portfolio_title.strip())

    for asset in portfolio_summary.get('asset_allocation', []):
        asset_name = asset.get('asset_class') or '-'
        pct = asset.get('percentage')
        pct_text = f"{pct}%" if pct is not None else '-'
        product_groups = asset.get('product_groups') or []
        group_names = [group.get('display_label') or group.get('group_name') for group in product_groups[:2]]
        if group_names:
            lines.append(f"  - {asset_name}: {pct_text} | 주요 상품군: {', '.join(group_names)}")
        else:
            lines.append(f"  - {asset_name}: {pct_text}")

    primary_goal = goals_summary[0]
    period_text = primary_goal.get('goal_period') or '목표 시점'
    amount = primary_goal.get('goal_amount')
    amount_text = _format_won(amount)

    lines.append('')
    lines.append('■ 맞춤 조언')
    lines.append(f"1. 목표 달성 전략: {period_text}까지 {amount_text}을(를) 준비할 수 있도록 현금성·채권형 자산을 우선 활용하고 필요 시 성장형 자산을 단계적으로 축소하세요.")
    lines.append('2. 리스크 관리: 자산군별 비중을 정기적으로 점검하고 시장 변동성이 커지면 현금성·채권 비중을 소폭 상향해 방어력을 확보하세요.')
    lines.append('3. 실행 계획: 월별 적립금과 투자 일정을 정리하고, 6개월 단위로 목표 진행률과 포트폴리오 구성을 점검하세요.')

    return '\n'.join(lines)


def categorize_goals(goals_summary):
    categories = {
        'short': [],
        'mid': [],
        'long': []
    }

    for goal in goals_summary:
        category = _classify_goal_period(goal.get('goal_period'))
        categories[category].append(goal)

    return categories


def _classify_goal_period(period_text):
    if not period_text:
        return 'long'

    text = str(period_text)
    normalized = text.replace(' ', '').lower()

    if '단기' in normalized:
        return 'short'
    if '중기' in normalized:
        return 'mid'
    if '장기' in normalized:
        return 'long'

    if '1년이내' in normalized or '<1' in normalized or '<=1' in normalized:
        return 'short'
    if '5년이후' in normalized or '>5' in normalized or '5년후' in normalized:
        return 'long'
    if '1~5' in normalized or '1-5' in normalized or '1~5년' in normalized:
        return 'mid'

    match = re.search(r'(\d+)', normalized)
    if match:
        years = int(match.group(1))
        if '개월' in normalized and years <= 12:
            return 'short'
        if years <= 1:
            return 'short'
        if years <= 5:
            return 'mid'
        return 'long'

    return 'mid'


def _goal_names(goal_entries):
    if not goal_entries:
        return '해당 없음'
    names = [entry.get('goal_name') or '-' for entry in goal_entries]
    return ', '.join(names)


def _format_goal_cluster(goal_entries):
    if not goal_entries:
        return '해당 없음'

    formatted = []
    for entry in goal_entries:
        name = entry.get('goal_name') or '-'
        period_text = entry.get('goal_period') or '기간 미정'
        amount_text = _format_won(entry.get('goal_amount'))
        formatted.append(f"{name} ({period_text}, {amount_text})")

    return ', '.join(formatted)


@app.errorhandler(404)
def not_found(error):
    """404 에러 핸들러"""
    return jsonify({'error': '요청한 리소스를 찾을 수 없습니다.'}), 404


@app.errorhandler(500)
def internal_error(error):
    """500 에러 핸들러"""
    return jsonify({'error': '서버 내부 오류가 발생했습니다.'}), 500


if __name__ == '__main__':
    PORT = 5001
    print("=" * 70)
    print("포트폴리오 추천 시스템 - API 서버 시작 (v2)")
    print("=" * 70)
    print(f"서버 주소: http://localhost:{PORT}")
    print(f"API 문서: http://localhost:{PORT}/api/health")
    print(f"데이터베이스: portfolio_v2.db")
    print("=" * 70)

    # 개발 서버 실행
    app.run(debug=True, host='0.0.0.0', port=PORT)
