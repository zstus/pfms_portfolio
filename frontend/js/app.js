// API 기본 URL
const API_BASE_URL = 'http://localhost:5001/api';

// 전역 변수
let portfolioChartBefore = null;
let portfolioChartAfter = null;
let currentRecommendation = null;
let currentPortfolioData = {
    before: null,
    after: null
};
let financialGoals = []; // 재무목표 배열

let lastAIRequestPayload = null; // AI 전송 JSON

// 페이지 로드 시 초기화
document.addEventListener('DOMContentLoaded', function() {
    loadRiskProfiles();
    setupEventListeners();
    setupFinancialGoalListeners();
});

// 이벤트 리스너 설정
function setupEventListeners() {
    const form = document.getElementById('portfolioForm');
    form.addEventListener('submit', handleFormSubmit);

    const riskProfileSelect = document.getElementById('riskProfile');
    riskProfileSelect.addEventListener('change', handleRiskProfileChange);
}

// 위험수용성향 목록 로드
async function loadRiskProfiles() {
    try {
        const response = await fetch(`${API_BASE_URL}/risk-tolerance`);
        const riskProfiles = await response.json();

        const select = document.getElementById('riskProfile');
        riskProfiles.forEach(rp => {
            const option = document.createElement('option');
            option.value = rp.code;
            option.textContent = `${rp.code}. ${rp.name_kr}`;
            option.setAttribute('data-description', rp.description);
            select.appendChild(option);
        });
    } catch (error) {
        console.error('위험수용성향 로드 실패:', error);
        showError('위험수용성향 정보를 불러올 수 없습니다.');
    }
}

// 위험수용성향 변경 시
function handleRiskProfileChange(event) {
    const selectedOption = event.target.options[event.target.selectedIndex];
    const description = selectedOption.getAttribute('data-description');
    const descriptionElement = document.getElementById('riskDescription');

    if (description) {
        descriptionElement.textContent = description;
        descriptionElement.style.color = '#2563eb';
    } else {
        descriptionElement.textContent = '';
    }
}

// 폼 제출 처리
async function handleFormSubmit(event) {
    event.preventDefault();

    const age = parseInt(document.getElementById('age').value);
    const riskProfileCode = parseInt(document.getElementById('riskProfile').value);

    if (!age || !riskProfileCode) {
        showError('모든 필드를 입력해주세요.');
        return;
    }

    // 로딩 표시
    const submitButton = event.target.querySelector('button[type="submit"]');
    const originalText = submitButton.textContent;
    submitButton.innerHTML = '<span class="loading"></span> 추천 중...';
    submitButton.disabled = true;

    try {
        // 포트폴리오 추천 요청
        const response = await fetch(`${API_BASE_URL}/portfolio/recommend`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                age: age,
                risk_tolerance_code: riskProfileCode
            })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || '포트폴리오 추천에 실패했습니다.');
        }

        const recommendation = await response.json();
        currentRecommendation = recommendation;

        // 결과 표시
        displayRecommendation(recommendation);

        // 결과 섹션으로 스크롤
        document.getElementById('resultSection').scrollIntoView({ behavior: 'smooth' });

    } catch (error) {
        console.error('포트폴리오 추천 실패:', error);
        showError(error.message);
    } finally {
        submitButton.textContent = originalText;
        submitButton.disabled = false;
    }
}

// 추천 결과 표시
async function displayRecommendation(recommendation) {
    // 결과 섹션 표시
    document.getElementById('resultSection').style.display = 'block';

    const age = recommendation.age;
    const riskCode = recommendation.risk_code;

    // 은퇴 전 포트폴리오 (총수익포트폴리오) - 현재 입력된 위험성향
    currentPortfolioData.before = await loadAllProductRecommendationsWithAllocation(
        'total_return',
        riskCode,
        document.getElementById('productRecommendationsBefore'),
        'portfolioChartBefore',
        'titleBefore'
    );
    updateJsonDownloadState();

    // 은퇴 후 포트폴리오 (소득포트폴리오) - 위험성향 1단계 낮춤
    const afterRiskCode = Math.max(1, riskCode - 1);
    currentPortfolioData.after = await loadAllProductRecommendationsWithAllocation(
        'income',
        afterRiskCode,
        document.getElementById('productRecommendationsAfter'),
        'portfolioChartAfter',
        'titleAfter'
    );
    updateJsonDownloadState();

    // 재무목표가 있으면 자동으로 AI 조언 생성
    if (financialGoals.length > 0) {
        await generateAIAdviceAutomatically();
    }
}

// 포트폴리오 코드와 위험성향으로 배분 및 상품 추천 로드
async function loadAllProductRecommendationsWithAllocation(portfolioCode, riskCode, container, canvasId, titleId) {
    container.innerHTML = '<div class="product-recommendation-loading">상품 정보를 불러오는 중...</div>';

    try {
        // 포트폴리오 추천 API 호출 (나이는 포트폴리오 코드로 결정되므로 임의 설정)
        const age = portfolioCode === 'total_return' ? 30 : 65;
        const response = await fetch(`${API_BASE_URL}/portfolio/recommend`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                age: age,
                risk_tolerance_code: riskCode
            })
        });

        if (!response.ok) {
            throw new Error('포트폴리오 정보를 불러올 수 없습니다.');
        }

        const recommendation = await response.json();
        const allocations = recommendation.allocations;
        const riskProfileName = recommendation.risk_profile;

        // 타이틀 업데이트 (위험수용성향 포함)
        const titleElement = document.getElementById(titleId);
        const prefix = portfolioCode === 'total_return' ? '은퇴 전: ' : '은퇴 후: ';
        titleElement.innerHTML = `${prefix}${recommendation.portfolio_type} (${riskProfileName})`;

        // 비중이 0보다 큰 자산군만 필터링
        const activeAllocations = allocations.filter(a => a.percentage > 0);

        if (activeAllocations.length === 0) {
            container.innerHTML = '<div class="product-recommendation-loading">추천 상품이 없습니다.</div>';
            return;
        }

        // 차트 그리기
        drawChart(canvasId, activeAllocations);

        container.innerHTML = '';

        // 각 자산군별로 상품 로드 (비중 포함)
        const productsData = {};
        for (const allocation of activeAllocations) {
            const products = await loadProductRecommendationForAssetWithPercentage(
                allocation.asset_class,
                allocation.asset_class_code,
                allocation.percentage,
                riskCode,
                container
            );
            productsData[allocation.asset_class] = {
                percentage: allocation.percentage,
                products: products
            };
        }

        // 데이터 반환
        return {
            allocations: activeAllocations,
            riskProfile: riskProfileName,
            portfolioType: recommendation.portfolio_type,
            productsData: productsData
        };
    } catch (error) {
        console.error('포트폴리오 로드 실패:', error);
        container.innerHTML = '<div class="product-recommendation-loading">정보를 불러올 수 없습니다.</div>';
        return null;
    }
}

// 비중을 포함한 특정 자산군의 상품 추천 로드
async function loadProductRecommendationForAssetWithPercentage(assetClassName, assetClassCode, percentage, riskCode, container) {
    try {
        const response = await fetch(
            `${API_BASE_URL}/products?asset_class_code=${encodeURIComponent(assetClassCode)}&risk_tolerance_code=${riskCode}`
        );

        if (!response.ok) {
            throw new Error('상품 정보를 불러올 수 없습니다.');
        }

        const products = await response.json();

        // 자산군별 상품 추천 아이템 생성
        const itemDiv = document.createElement('div');
        itemDiv.className = 'product-recommendation-item';

        const headerDiv = document.createElement('div');
        headerDiv.className = 'product-recommendation-header';
        headerDiv.textContent = `${assetClassName} (${percentage}%)`;

        if (products.length === 0) {
            const emptyDiv = document.createElement('div');
            emptyDiv.className = 'product-detail-list';
            emptyDiv.textContent = '추천 상품이 없습니다.';
            itemDiv.appendChild(headerDiv);
            itemDiv.appendChild(emptyDiv);
        } else {
            // 금융상품군별로 그룹화
            const groupedByProdGroup = {};

            products.forEach(product => {
                const prodType = product.prod_type && product.prod_type !== '-' ? product.prod_type : null;
                const groupKey = prodType ? `${product.prod_group}(${prodType})` : product.prod_group;

                if (!groupedByProdGroup[groupKey]) {
                    groupedByProdGroup[groupKey] = {
                        prod_group: product.prod_group,
                        prod_type: prodType,
                        products: []
                    };
                }

                groupedByProdGroup[groupKey].products.push(product.prod_detail);
            });

            itemDiv.appendChild(headerDiv);

            // 각 금융상품군별로 섹션 생성
            Object.keys(groupedByProdGroup).forEach(groupKey => {
                const group = groupedByProdGroup[groupKey];

                const groupSection = document.createElement('div');
                groupSection.className = 'product-group-section';

                const groupTitle = document.createElement('span');
                groupTitle.className = 'product-group-title';
                groupTitle.textContent = groupKey + ': ';

                const detailList = document.createElement('span');
                detailList.className = 'product-detail-list';
                detailList.textContent = group.products.join(', ');

                groupSection.appendChild(groupTitle);
                groupSection.appendChild(detailList);
                itemDiv.appendChild(groupSection);
            });

            container.appendChild(itemDiv);
            return groupedByProdGroup;
        }

        container.appendChild(itemDiv);
        return {};

    } catch (error) {
        console.error(`${assetClassName} 상품 로드 실패:`, error);

        const itemDiv = document.createElement('div');
        itemDiv.className = 'product-recommendation-item';

        const headerDiv = document.createElement('div');
        headerDiv.className = 'product-recommendation-header';
        headerDiv.textContent = assetClassName;

        const errorDiv = document.createElement('div');
        errorDiv.className = 'product-detail-list';
        errorDiv.textContent = '상품 정보를 불러올 수 없습니다.';

        itemDiv.appendChild(headerDiv);
        itemDiv.appendChild(errorDiv);
        container.appendChild(itemDiv);

        return {};
    }
}

// 차트 그리기
function drawChart(canvasId, allocations) {
    const ctx = document.getElementById(canvasId).getContext('2d');

    // 기존 차트 제거
    if (canvasId === 'portfolioChartBefore' && portfolioChartBefore) {
        portfolioChartBefore.destroy();
    } else if (canvasId === 'portfolioChartAfter' && portfolioChartAfter) {
        portfolioChartAfter.destroy();
    }

    // 데이터 준비
    const labels = allocations.map(a => a.asset_class);
    const data = allocations.map(a => a.percentage);
    const colors = [
        '#2563eb', // 파랑
        '#10b981', // 초록
        '#f59e0b', // 주황
        '#ef4444', // 빨강
        '#8b5cf6'  // 보라
    ];

    // 차트 생성
    const chart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: data,
                backgroundColor: colors.slice(0, data.length),
                borderWidth: 2,
                borderColor: '#ffffff'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        padding: 10,
                        font: {
                            size: 11
                        }
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return `${context.label}: ${context.parsed}%`;
                        }
                    }
                }
            }
        }
    });

    // 전역 변수에 저장
    if (canvasId === 'portfolioChartBefore') {
        portfolioChartBefore = chart;
    } else if (canvasId === 'portfolioChartAfter') {
        portfolioChartAfter = chart;
    }
}


// 에러 표시
function showError(message) {
    // 기존 에러 메시지 제거
    const existingError = document.querySelector('.error-message');
    if (existingError) {
        existingError.remove();
    }

    // 새 에러 메시지 생성
    const errorDiv = document.createElement('div');
    errorDiv.className = 'error-message';
    errorDiv.textContent = message;

    // 입력 섹션 위에 표시
    const inputSection = document.querySelector('.input-section');
    inputSection.parentNode.insertBefore(errorDiv, inputSection);

    // 3초 후 자동 제거
    setTimeout(() => {
        errorDiv.remove();
    }, 5000);
}

// 재무목표 관련 이벤트 리스너
function setupFinancialGoalListeners() {
    const goalTypeSelect = document.getElementById('goalType');
    const customGoalInput = document.getElementById('customGoal');

    goalTypeSelect.addEventListener('change', function() {
        if (this.value === 'custom') {
            customGoalInput.style.display = 'inline-block';
            customGoalInput.focus();
        } else {
            customGoalInput.style.display = 'none';
        }
    });
}

// 재무목표 추가
function addGoal() {
    const goalTypeSelect = document.getElementById('goalType');
    const customGoalInput = document.getElementById('customGoal');
    const goalTiming = document.getElementById('goalTiming').value;
    const goalAmount = document.getElementById('goalAmount').value;

    // 재무목표 결정
    let goalType;
    if (goalTypeSelect.value === 'custom') {
        goalType = customGoalInput.value.trim();
    } else {
        goalType = goalTypeSelect.value;
    }

    // 입력 검증
    if (!goalType) {
        alert('재무목표를 선택하거나 입력해주세요.');
        return;
    }
    if (!goalTiming) {
        alert('필요시기를 선택해주세요.');
        return;
    }
    if (!goalAmount || goalAmount <= 0) {
        alert('목표금액을 입력해주세요.');
        return;
    }

    // 재무목표 추가
    const goal = {
        type: goalType,
        timing: goalTiming,
        amount: parseInt(goalAmount)
    };
    financialGoals.push(goal);

    // 목표 표시 업데이트
    displayGoalsList();

    // 입력 필드 초기화
    goalTypeSelect.value = '';
    customGoalInput.value = '';
    customGoalInput.style.display = 'none';
    document.getElementById('goalTiming').value = '';
    document.getElementById('goalAmount').value = '';
}

// 재무목표 목록 표시
function displayGoalsList() {
    const goalsList = document.getElementById('goalsList');

    if (financialGoals.length === 0) {
        goalsList.innerHTML = '';
        updateJsonDownloadState();
        return;
    }

    let html = '<div style="margin-bottom: 10px;">';
    financialGoals.forEach((goal, index) => {
        html += `
            <div class="goal-item" style="display: inline-block; margin: 5px; padding: 8px 12px; background: #e0f2fe; border-radius: 6px; font-size: 0.9rem;">
                <span>${goal.type} (${goal.timing}, ${goal.amount}만원)</span>
                <button type="button" onclick="removeGoal(${index})" style="margin-left: 8px; background: none; border: none; color: #ef4444; cursor: pointer; font-weight: bold;">×</button>
            </div>
        `;
    });
    html += '</div>';

    goalsList.innerHTML = html;
    updateJsonDownloadState();
}

// 재무목표 제거
function removeGoal(index) {
    financialGoals.splice(index, 1);
    displayGoalsList();
    updateJsonDownloadState();
}

function updateJsonDownloadState() {
    const button = document.getElementById('downloadJsonBtn');
    if (!button) {
        return;
    }
    const ready = !!currentPortfolioData.before && financialGoals.length > 0;
    button.disabled = !ready;
    if (!ready) {
        lastAIRequestPayload = null;
    }
}

function buildAIAdviceRequestData() {
    if (!currentPortfolioData.before) {
        throw new Error('포트폴리오 추천을 먼저 실행해주세요.');
    }
    if (financialGoals.length === 0) {
        throw new Error('재무목표를 하나 이상 입력해주세요.');
    }

    const portfolioData = currentPortfolioData.before;
    const assetBreakdown = Object.entries(portfolioData.productsData || {}).map(([assetClass, assetInfo]) => {
        const productGroups = Object.entries(assetInfo.products || {}).map(([groupKey, groupValue]) => ({
            group_name: groupValue.prod_group || groupKey,
            display_name: groupKey,
            product_type: groupValue.prod_type || null,
            products: Array.isArray(groupValue.products) ? groupValue.products : []
        }));

        return {
            asset_class: assetClass,
            percentage: assetInfo.percentage,
            product_groups: productGroups
        };
    });

    const goalPayload = financialGoals.map(goal => {
        const amountManwon = parseInt(goal.amount, 10);
        const amountWon = Number.isNaN(amountManwon) ? goal.amount : amountManwon * 10000;
        return {
            goal_name: goal.type,
            goal_period: goal.timing,
            goal_amount: amountWon,
            goal_currency: 'KRW'
        };
    });

    return {
        financial_goals: goalPayload,
        portfolio_data: {
            portfolio_type: portfolioData.portfolioType,
            risk_profile: portfolioData.riskProfile,
            asset_breakdown: assetBreakdown
        }
    };
}

// AI 조언 자동 생성 (포트폴리오 추천 시)
async function generateAIAdviceAutomatically() {
    // 포트폴리오 데이터 확인
    if (!currentPortfolioData.before) {
        return;
    }

    // 재무목표 확인
    if (financialGoals.length === 0) {
        return;
    }

    // AI 조언 섹션 표시
    const adviceSection = document.getElementById('aiAdviceSection');
    const adviceContent = document.getElementById('aiAdviceContent');
    adviceSection.style.display = 'block';
    adviceContent.innerHTML = '<div class="ai-advice-loading">AI가 포트폴리오 조언을 생성하고 있습니다...</div>';

    // 스크롤
    adviceSection.scrollIntoView({ behavior: 'smooth' });

    try {
        const requestData = buildAIAdviceRequestData();
        lastAIRequestPayload = requestData;

        // 백엔드 API 호출
        const response = await fetch(`${API_BASE_URL}/ai-advice`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(requestData)
        });

        if (!response.ok) {
            throw new Error('AI 조언 생성 요청에 실패했습니다.');
        }

        const result = await response.json();

        // 조언 표시
        adviceContent.textContent = result.advice;

        // 데모 모드인 경우 콘솔에 메시지 출력
        if (result.is_demo && result.message) {
            console.log('⚠️ ', result.message);
        }

    } catch (error) {
        console.error('AI 조언 생성 실패:', error);
        adviceContent.innerHTML = '<div class="ai-advice-loading">조언 생성에 실패했습니다. 다시 시도해주세요.</div>';
    }
}

function downloadAIJson() {
    try {
        const payload = buildAIAdviceRequestData();
        lastAIRequestPayload = payload;

        const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
        const link = document.createElement('a');
        link.href = url;
        link.download = `ai_portfolio_payload_${timestamp}.json`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        setTimeout(() => URL.revokeObjectURL(url), 0);
    } catch (error) {
        alert(error.message || 'JSON을 다운로드할 수 없습니다.');
    }
}
