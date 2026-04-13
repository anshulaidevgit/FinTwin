# FinTwin AI - 6-Phase MVP Blueprint
## Ordered Priority: Monte Carlo → Paper Trading → AI Explainability → News Sentiment

**Execution Method:** Claude Code (self-iterating development)
**Scope:** Functional MVP with strict boundaries per phase
**Iteration:** Each phase builds on previous, no phase backtracking

---

## PHASE 1: MONTE CARLO SIMULATION ENGINE (Foundation)
**Duration:** Days 1-3  
**Owner:** Claude Code (Simulation Agent)  
**Definition of Done:** User inputs portfolio → Gets percentile outcomes in <2s

### Core Deliverable
```
INPUT:  {
  initial_wealth: 100000,
  annual_expenses: 50000,
  assets: [
    {name: "Stocks", weight: 0.6, mu: 0.10, sigma: 0.16},
    {name: "Bonds", weight: 0.4, mu: 0.04, sigma: 0.05}
  ],
  correlation_matrix: [[1.0, -0.25], [-0.25, 1.0]],
  years: 30,
  num_paths: 1000
}

OUTPUT: {
  percentiles: {
    p5: 180000,
    p25: 320000,
    p50: 520000,
    p75: 850000,
    p95: 1400000
  },
  metrics: {
    mean: 592000,
    std_dev: 280000,
    prob_success: 0.85,
    final_paths: [path_1_array, path_2_array, ...]
  },
  computation_time_ms: 1200
}
```

### Strict Implementation Rules

#### Rule 1: Use NumPy Only (No TensorFlow/PyTorch)
```python
# ✅ DO THIS
import numpy as np
from scipy.linalg import cholesky

# ❌ DON'T DO THIS
import tensorflow as tf
import torch
```

**Reason:** Fast, lightweight, no dependency bloat. Execution <2s guaranteed.

#### Rule 2: Vectorized Operations (No Loops Over Paths)
```python
# ✅ CORRECT - Process 1000 paths in single matrix operation
Z = np.random.standard_normal((num_paths, num_assets))
Z_correlated = Z @ self.L.T  # All 1000 paths at once
returns = np.exp(drift + shock_coeff * Z_correlated) - 1

# ❌ WRONG - Loops over paths (100x slower)
for i in range(num_paths):
    Z = np.random.normal(0, 1, num_assets)
    returns[i] = calculate_return(Z)
```

#### Rule 3: Cache Cholesky Decomposition
```python
# ✅ Calculate once during initialization
self.L = cholesky(correlation_matrix, lower=True)

# ✅ Reuse for all 1000 paths
for month in range(months):
    Z_correlated = Z @ self.L.T  # Uses cached L
```

**Reason:** Cholesky is O(n³). Compute once, not 1000×.

#### Rule 4: Monthly Time Steps Only (Δt = 1/12)
```python
# ✅ DO THIS - Standard granularity
dt = 1/12
months = years * 12

# ❌ DON'T DO THIS (too slow)
dt = 1/252  # Daily steps

# ❌ DON'T DO THIS (too coarse)
dt = 1  # Annual steps
```

#### Rule 5: Hardcoded Default Asset Parameters
```python
DEFAULT_ASSETS = {
    "stocks": {"mu": 0.10, "sigma": 0.16},
    "bonds": {"mu": 0.04, "sigma": 0.05},
    "cash": {"mu": 0.01, "sigma": 0.001}
}

DEFAULT_CORRELATION = np.array([
    [1.00, -0.25, 0.00],
    [-0.25, 1.00, 0.00],
    [0.00, 0.00, 1.00]
])
```

**No:** Estimating μ, σ from price data in MVP. **Yes:** Use historical benchmarks.

#### Rule 6: No Rebalancing
```python
# ✅ Weights stay constant
# Month 1: 60% stocks, 40% bonds
# Month 360: still 60% stocks, 40% bonds (no rebalancing)

# ❌ DON'T DO THIS
# if stocks > 65%:  rebalance()
```

**Reason:** Adds complexity. Phase 2+ can add rebalancing logic.

#### Rule 7: 1000 Paths Fixed
```python
# ✅ ALWAYS 1000 paths
num_paths = 1000

# ❌ DON'T PARAMETERIZE
num_paths = user_input  # No - creates UI burden
```

**Reason:** 1000 is statistically sufficient. <2s execution. Don't over-complicate.

#### Rule 8: Output Only Percentiles, Not All Paths
```python
# ✅ RETURN THIS (minimal memory)
result = {
    "p5": 180000,
    "p25": 320000,
    "p50": 520000,
    "p75": 850000,
    "p95": 1400000
}

# ❌ DON'T RETURN THIS (1000×360 = 360k floats)
result = {
    "all_paths": [[w0, w1, ..., w360], [...], ...]  # 1000 arrays
}

# ⚠️ EXCEPTION: Cache paths internally for visualization later
# But don't serialize them in API response
```

### Phase 1 Code Structure
```
monte_carlo/
├── simulator.py
│   ├── MonteCarloSimulator class
│   ├── __init__(assets, correlation, initial_wealth, expenses)
│   ├── simulate_paths(years, num_paths=1000) → percentiles dict
│   └── _update_wealth_batch(W, returns, expenses) → W_new
├── test_monte_carlo.py
│   └── test_basic_simulation()
│   └── test_execution_time()
│   └── test_percentile_output()
└── constants.py
    ├── DEFAULT_ASSETS
    ├── DEFAULT_CORRELATION
    └── ASSET_LIBRARY (Stocks, Bonds, etc.)
```

### Phase 1 Test Cases (Strict)
```python
def test_basic_simulation():
    # Input: 100k initial, 50k/year expense, 60/40 stock/bond
    # Expected: p50 outcome between 400k-700k (reasonable range)
    result = simulator.simulate_paths(years=30)
    assert 400000 < result['p50'] < 700000

def test_execution_time():
    # 1000 paths, 360 months must complete in <2 seconds
    import time
    start = time.time()
    simulator.simulate_paths(years=30, num_paths=1000)
    elapsed = time.time() - start
    assert elapsed < 2.0, f"Execution took {elapsed}s, must be <2s"

def test_percentile_ordering():
    # 5th < 25th < 50th < 75th < 95th always
    result = simulator.simulate_paths()
    assert result['p5'] < result['p25']
    assert result['p25'] < result['p50']
    assert result['p50'] < result['p75']
    assert result['p75'] < result['p95']

def test_expense_impact():
    # Doubling expenses should roughly halve final wealth
    result_base = simulator.simulate_paths(expenses=50000)
    result_double = simulator.simulate_paths(expenses=100000)
    ratio = result_base['p50'] / result_double['p50']
    assert 1.5 < ratio < 2.5  # Allow variance
```

### Phase 1 Self-Iteration Loop
```
1. Claude writes simulator.py (MonteCarloSimulator class)
2. Claude writes test_monte_carlo.py with strict tests above
3. Claude runs: python -m pytest test_monte_carlo.py
4. IF tests fail:
   → Claude identifies failure
   → Claude fixes implementation
   → Claude re-runs tests
   → LOOP until all pass
5. IF execution time > 2s:
   → Claude profiles with cProfile
   → Claude identifies bottleneck
   → Claude optimizes (vectorize, cache, etc.)
   → LOOP until <2s
6. APPROVED: When all tests pass + execution <2s
```

### Phase 1 API Endpoint
```python
@app.post("/simulate")
def run_simulation(request: SimulationRequest):
    """
    request = {
      initial_wealth: 100000,
      annual_expenses: 50000,
      assets: [{name, weight, mu, sigma}, ...],
      years: 30
    }
    """
    simulator = MonteCarloSimulator(
        assets=request.assets,
        correlation_matrix=DEFAULT_CORRELATION,
        initial_wealth=request.initial_wealth,
        annual_expenses=request.annual_expenses
    )
    result = simulator.simulate_paths(years=request.years)
    return {
        "status": "success",
        "percentiles": result['percentiles'],
        "metrics": result['metrics'],
        "computation_time_ms": result['time_ms']
    }
```

### Phase 1 Success Criteria
- ✅ Simulator executes in <2 seconds
- ✅ All pytest tests pass
- ✅ API endpoint returns JSON with percentiles
- ✅ No external financial data APIs required
- ✅ No UI dependency (backend-only)

---

## PHASE 2: PAPER TRADING INTEGRATION
**Duration:** Days 4-6  
**Owner:** Claude Code (Trading Agent)  
**Definition of Done:** User creates portfolio → Simulates trades → Gets historical returns

### Core Deliverable
```
INPUT: {
  portfolio_id: "port_123",
  trades: [
    {date: "2024-01-15", symbol: "AAPL", qty: 10, price: 150.0, action: "buy"},
    {date: "2024-02-01", symbol: "AAPL", qty: 5, price: 160.0, action: "sell"},
    {date: "2024-02-15", symbol: "BOND", qty: 20, price: 100.0, action: "buy"}
  ]
}

OUTPUT: {
  portfolio_id: "port_123",
  holdings: [
    {symbol: "AAPL", qty: 5, avg_cost: 150.0, current_price: 162.0, gain: 60.0},
    {symbol: "BOND", qty: 20, avg_cost: 100.0, current_price: 101.5, gain: 30.0}
  ],
  metrics: {
    total_invested: 1500.0,
    current_value: 1590.0,
    total_gain: 90.0,
    gain_pct: 6.0,
    volatility: 0.12,
    trades_count: 3
  }
}
```

### Strict Implementation Rules

#### Rule 1: Use Phase 1 Monte Carlo Directly
```python
# ✅ Import simulator from Phase 1
from monte_carlo.simulator import MonteCarloSimulator

# When user needs risk metrics for their paper portfolio:
simulator = MonteCarloSimulator(
    assets=[
        {"name": "AAPL", "weight": 0.4, "mu": 0.12, "sigma": 0.25},
        {"name": "BONDS", "weight": 0.6, "mu": 0.04, "sigma": 0.05}
    ],
    initial_wealth=portfolio_current_value,
    annual_expenses=0  # No expenses in paper trading
)
risk_outcomes = simulator.simulate_paths(years=1)  # 1-year forward simulation
```

#### Rule 2: No Live Price Data in MVP
```python
# ✅ Use static/cached prices
PRICE_CACHE = {
    "AAPL": {"price": 162.0, "last_update": "2024-01-15"},
    "BOND": {"price": 101.5, "last_update": "2024-01-15"}
}

# ❌ DON'T USE THIS (adds external dependency)
price = yfinance.download("AAPL")["Close"][-1]

# Alternative: Every 12 hours, Claude fetches latest once
# Store in local JSON, serve from cache
```

#### Rule 3: Trade Journal (CSV/JSON Storage)
```python
# ✅ Store trades in portable format
trades.json:
{
  "portfolio_id": "port_123",
  "created_at": "2024-01-01",
  "trades": [
    {
      "id": "trade_001",
      "date": "2024-01-15T10:30:00Z",
      "symbol": "AAPL",
      "action": "buy",
      "qty": 10,
      "price": 150.0,
      "fee": 5.0,
      "notes": "Started position"
    },
    ...
  ]
}

# Query: Find all trades for AAPL
# Filter: trades.json with symbol == "AAPL"
# No database complexity
```

#### Rule 4: Portfolio State Machine
```python
# Three states only:
PORTFOLIO_STATE = {
    "OPEN": 0,      # User actively trading
    "CLOSED": 1,    # User closed positions
    "ARCHIVED": 2   # Historical view only
}

# Transitions:
# OPEN → CLOSED (when all holdings liquidated)
# OPEN → ARCHIVED (user choice, no trading after)
# CLOSED ← OPEN (can reopen if <30 days)
```

#### Rule 5: Holdings Calculation (FIFO Cost Basis)
```python
# ✅ First-In-First-Out for cost basis
def calculate_holdings(trades):
    holdings = {}
    fifo_queue = {}  # {symbol: [(qty, price), ...]}
    
    for trade in sorted(trades, key=lambda t: t['date']):
        symbol = trade['symbol']
        
        if trade['action'] == 'buy':
            fifo_queue[symbol].append((trade['qty'], trade['price']))
        
        elif trade['action'] == 'sell':
            remaining = trade['qty']
            total_cost = 0
            while remaining > 0:
                qty_oldest, price_oldest = fifo_queue[symbol].pop(0)
                qty_sold = min(remaining, qty_oldest)
                total_cost += qty_sold * price_oldest
                remaining -= qty_sold
            
            # Record realized gain
            realized_gain = (trade['price'] * trade['qty']) - total_cost
    
    return holdings  # Current positions
```

**Why FIFO?** IRS standard, no ambiguity, deterministic.

#### Rule 6: Risk Attribution (Link to Monte Carlo)
```python
# ✅ For each holding, run one-year MC simulation
for holding in portfolio_holdings:
    asset_simulator = MonteCarloSimulator(
        assets=[holding],
        initial_wealth=holding['current_value'],
        annual_expenses=0
    )
    outcomes = asset_simulator.simulate_paths(years=1)
    
    holding['risk_downside'] = outcomes['p5']  # 5th percentile loss
    holding['risk_upside'] = outcomes['p95']   # 95th percentile gain
    holding['volatility'] = outcomes['std_dev']

return holdings_with_risk
```

#### Rule 7: Limit Paper Trading to 10 Portfolios per User
```python
# ✅ Scale constraint
MAX_PORTFOLIOS_PER_USER = 10
MAX_TRADES_PER_PORTFOLIO = 100

# Check before allowing new portfolio
user_portfolios = get_user_portfolios(user_id)
if len(user_portfolios) >= MAX_PORTFOLIOS_PER_USER:
    raise PermissionError(f"Max {MAX_PORTFOLIOS_PER_USER} portfolios allowed")
```

**Reason:** Prevents runaway storage, keeps MVP focused.

#### Rule 8: No Dividends/Splits in MVP
```python
# ✅ Simple buy/sell only
trade_actions = ["buy", "sell"]

# ❌ SKIP for MVP
# "dividend", "split", "deposit", "withdrawal"
```

### Phase 2 Code Structure
```
paper_trading/
├── portfolio.py
│   ├── Portfolio class
│   ├── add_trade(trade_dict)
│   ├── calculate_holdings()
│   ├── calculate_gain()
│   └── get_risk_metrics() → calls MonteCarloSimulator
├── trade_journal.py
│   ├── TradeJournal class
│   ├── load_from_json(path)
│   ├── save_to_json(path)
│   └── query_trades(symbol, date_range)
├── test_paper_trading.py
│   ├── test_fifo_cost_basis()
│   ├── test_gain_calculation()
│   ├── test_risk_metrics()
│   └── test_trade_recording()
└── constants.py
    ├── PORTFOLIO_STATES
    ├── MAX_PORTFOLIOS_PER_USER
    └── PRICE_CACHE
```

### Phase 2 Test Cases (Strict)
```python
def test_fifo_cost_basis():
    # Buy 10 AAPL @ 100, Buy 10 @ 110, Sell 15
    # Cost basis should be 10*100 + 5*110 = 1550
    trades = [
        {"date": "2024-01-01", "symbol": "AAPL", "action": "buy", "qty": 10, "price": 100},
        {"date": "2024-01-02", "symbol": "AAPL", "action": "buy", "qty": 10, "price": 110},
        {"date": "2024-01-03", "symbol": "AAPL", "action": "sell", "qty": 15, "price": 120}
    ]
    holdings = calculate_holdings(trades)
    assert holdings["AAPL"]["qty"] == 5
    assert abs(holdings["AAPL"]["avg_cost"] - 110) < 0.01

def test_gain_calculation():
    # 10 shares @ 100 cost, sell @ 120 = 200 gain
    trades = [
        {"date": "2024-01-01", "symbol": "AAPL", "action": "buy", "qty": 10, "price": 100},
        {"date": "2024-01-02", "symbol": "AAPL", "action": "sell", "qty": 10, "price": 120}
    ]
    result = calculate_gain(trades)
    assert result["realized_gain"] == 200.0

def test_risk_metrics_generation():
    # Ensure get_risk_metrics calls MonteCarloSimulator
    portfolio = Portfolio(portfolio_id="test_123")
    portfolio.add_trade({...})
    risk = portfolio.get_risk_metrics()
    assert "volatility" in risk
    assert "downside_risk" in risk
    assert risk["volatility"] > 0
```

### Phase 2 API Endpoints
```python
@app.post("/portfolio/create")
def create_portfolio(request: CreatePortfolioRequest):
    # user_id, portfolio_name, initial_capital
    portfolio = Portfolio.create(request)
    return {"portfolio_id": portfolio.id, "status": "created"}

@app.post("/portfolio/{portfolio_id}/trade")
def add_trade(portfolio_id: str, trade: TradeRequest):
    # {symbol, action, qty, price, date, notes}
    portfolio = Portfolio.load(portfolio_id)
    portfolio.add_trade(trade.dict())
    portfolio.save()
    return {"status": "trade_recorded"}

@app.get("/portfolio/{portfolio_id}/holdings")
def get_holdings(portfolio_id: str):
    portfolio = Portfolio.load(portfolio_id)
    return {
        "holdings": portfolio.calculate_holdings(),
        "metrics": portfolio.get_metrics(),
        "risk": portfolio.get_risk_metrics()
    }

@app.get("/portfolio/{portfolio_id}/trades")
def get_trades(portfolio_id: str, symbol: Optional[str] = None):
    portfolio = Portfolio.load(portfolio_id)
    return {
        "trades": portfolio.query_trades(symbol),
        "count": len(portfolio.trades)
    }
```

### Phase 2 Self-Iteration Loop
```
1. Claude writes portfolio.py with Portfolio class
2. Claude writes trade_journal.py with JSON serialization
3. Claude writes test_paper_trading.py
4. Claude runs: python -m pytest test_paper_trading.py
5. IF tests fail → Fix → Re-run → LOOP
6. Test with sample trades:
   - Buy AAPL 10@100
   - Buy BOND 20@100
   - Sell AAPL 5@120
7. Verify holdings, gains, risk metrics correct
8. APPROVED: When all tests pass + risk metrics computed correctly
```

### Phase 2 Success Criteria
- ✅ Add/view trades without external APIs
- ✅ Calculate holdings using FIFO cost basis
- ✅ Compute realized gains
- ✅ Generate risk metrics using Phase 1 MC
- ✅ Store portfolios in JSON (no DB)
- ✅ All tests pass

---

## PHASE 3: AI EXPLAINABILITY AGENT
**Duration:** Days 7-9  
**Owner:** Claude Code (Explanation Agent)  
**Definition of Done:** User sees metric → Clicks "Explain" → Gets AI-generated insight in <3s

### Core Deliverable
```
INPUT: {
  context_type: "volatility",
  user_profile: {
    experience: "beginner",
    risk_tolerance: "moderate",
    age: 35,
    investment_goal: "retirement"
  },
  metric_value: {
    volatility: 0.18,
    expected_return: 0.085,
    downside_risk: 0.12,
    portfolio_allocation: "60% stocks, 40% bonds"
  },
  action: "user_clicked_volatility_metric"
}

OUTPUT: {
  explanation: "Your portfolio has a volatility of 18%, which means your wealth could swing by about $18,000 in a typical year (based on a $100,000 portfolio). This is normal for a 60/40 stocks-to-bonds mix. In 3 out of 20 years, you might see drops of 20%+, but historically the market recovers within 2-3 years.",
  severity: "normal",
  recommendation: "This level of volatility is appropriate for your 30-year retirement horizon. If you felt uncomfortable during the 2020 market drop, consider shifting to 50/50.",
  resources: ["Understanding Volatility", "Portfolio Allocation Guide"],
  follow_up_questions: [
    "How would my volatility change if I increased bonds to 50%?",
    "What's the worst-case scenario for my portfolio?"
  ]
}
```

### Strict Implementation Rules

#### Rule 1: Use Claude API (Anthropic SDK) Only
```python
# ✅ USE THIS
from anthropic import Anthropic

client = Anthropic()
response = client.messages.create(
    model="claude-opus-4-20250514",
    max_tokens=500,
    messages=[{"role": "user", "content": prompt}]
)

# ❌ DON'T USE
# OpenAI, Llama, HuggingFace, etc.
```

**Reason:** Consistency, accuracy, availability.

#### Rule 2: Templated Prompts (No Ad-Hoc Generation)
```python
# ✅ USE TEMPLATES
EXPLANATION_TEMPLATES = {
    "volatility_beginner": """
    The user has volatility of {volatility}%. Explain in simple terms:
    1. What volatility means (price movement)
    2. Is {volatility}% good or bad for them?
    3. One specific action they could take
    
    Keep it 2-3 sentences. Avoid jargon.
    """,
    
    "volatility_advanced": """
    Portfolio volatility: {volatility}%
    Sharpe ratio: {sharpe}
    Max drawdown: {max_drawdown}%
    
    Analyze:
    1. Risk contribution by asset class
    2. Diversification effectiveness
    3. Specific rebalancing recommendation
    
    Use precise financial language.
    """,
    
    "downside_risk": """
    Your 5th percentile outcome (worst 5%): ${downside}
    Initial wealth: ${initial}
    
    Explain:
    1. What this means in plain English
    2. Is it acceptable? Compare to their stated risk tolerance
    3. What would reduce this number?
    
    2-4 sentences, empathetic tone.
    """
}

# Use by filling template
prompt = EXPLANATION_TEMPLATES[experience_level].format(
    volatility=0.18,
    sharpe=0.82,
    max_drawdown=0.25
)
```

**Why templates?** Consistent outputs, faster inference, no prompt injection.

#### Rule 3: Context-Aware Persona Detection
```python
# ✅ Map user profile to persona
def detect_persona(user_profile):
    """
    Returns: "beginner", "intermediate", or "advanced"
    """
    if user_profile["experience"] == "beginner":
        return "beginner"
    elif user_profile["experience"] in ["intermediate", "moderate"]:
        return "intermediate"
    elif user_profile["experience"] == "advanced":
        return "advanced"

# ✅ Select template based on persona
persona = detect_persona(user_profile)
prompt = EXPLANATION_TEMPLATES[f"{metric}_{persona}"]
```

#### Rule 4: Caching LLM Responses (24-hour TTL)
```python
# ✅ Cache to avoid redundant API calls
import hashlib
from datetime import datetime, timedelta

def get_explanation(context_key, metric_value):
    # Create deterministic cache key
    cache_key = hashlib.md5(
        f"{context_key}_{metric_value}".encode()
    ).hexdigest()
    
    # Check cache
    cached = EXPLANATION_CACHE.get(cache_key)
    if cached and (datetime.now() - cached['timestamp']) < timedelta(hours=24):
        return cached['explanation']
    
    # If not cached, call Claude
    response = client.messages.create(...)
    
    # Store in cache
    EXPLANATION_CACHE[cache_key] = {
        'explanation': response,
        'timestamp': datetime.now()
    }
    
    return response
```

**Why cache?** API cost reduction, instant follow-up responses.

#### Rule 5: Max 500 Tokens per Explanation
```python
# ✅ ALWAYS SET THIS
response = client.messages.create(
    model="claude-opus-4-20250514",
    max_tokens=500,  # HARD LIMIT
    messages=[...]
)

# ❌ DON'T DO THIS
# max_tokens=2000  # Too expensive, unnecessary
```

**Reason:** Explanations are short. 500 tokens = 3-4 solid paragraphs. MVP doesn't need essays.

#### Rule 6: Error Handling (Graceful Degradation)
```python
# ✅ If Claude API fails, return templated response
def get_explanation_with_fallback(context):
    try:
        response = client.messages.create(...)
        return {"explanation": response, "source": "ai"}
    except RateLimitError:
        return {
            "explanation": FALLBACK_EXPLANATIONS.get(context),
            "source": "fallback"
        }
    except Exception as e:
        log_error(e)
        return {
            "explanation": "Unable to generate explanation. Try again in a moment.",
            "source": "error"
        }
```

#### Rule 7: No Personalized Advice (Legal Guard)
```python
# ✅ ALWAYS ADD DISCLAIMER
LEGAL_DISCLAIMER = """
This explanation is educational only and not financial advice. 
Consult a financial advisor before making investment decisions.
Past performance does not guarantee future results.
"""

# Add to EVERY explanation response
response['disclaimer'] = LEGAL_DISCLAIMER
```

#### Rule 8: Track User Actions to Improve Prompts
```python
# ✅ Log every explanation request
def log_explanation(user_id, metric, persona, response, feedback):
    """
    Track: Did user find explanation helpful?
    Use data to refine prompts in Phase 4+
    """
    EXPLANATION_LOG.append({
        "user_id": user_id,
        "metric": metric,
        "persona": persona,
        "response": response,
        "feedback": feedback,  # "helpful", "too_simple", "too_complex", "wrong"
        "timestamp": datetime.now()
    })
```

### Phase 3 Code Structure
```
ai_explainability/
├── explainer.py
│   ├── Explainer class
│   ├── explain(context, metric, user_profile)
│   ├── get_explanation_with_fallback()
│   └── _create_prompt(context, persona, metric)
├── prompts.py
│   ├── EXPLANATION_TEMPLATES dict
│   ├── FALLBACK_EXPLANATIONS dict
│   └── LEGAL_DISCLAIMER
├── cache.py
│   ├── ExplanationCache class
│   ├── get(key)
│   ├── set(key, value, ttl=24h)
│   └── clear_expired()
├── personas.py
│   ├── detect_persona(user_profile)
│   └── PERSONA_RULES
├── test_explainability.py
│   ├── test_explanation_generation()
│   ├── test_caching()
│   ├── test_fallback()
│   └── test_response_length()
└── constants.py
    ├── MAX_TOKENS = 500
    ├── CACHE_TTL = 86400  # seconds
```

### Phase 3 Test Cases (Strict)
```python
def test_explanation_generation():
    # Call explainer, verify non-empty response
    explainer = Explainer()
    result = explainer.explain(
        context="volatility",
        metric={"volatility": 0.18},
        user_profile={"experience": "beginner"}
    )
    assert len(result["explanation"]) > 50
    assert "volatility" in result["explanation"].lower() or "movement" in result["explanation"].lower()

def test_caching_works():
    # Same input twice should hit cache
    explainer = Explainer()
    context = ("volatility", 0.18, "beginner")
    
    result1 = explainer.explain(*context)
    result2 = explainer.explain(*context)
    
    # Should be identical (not regenerated)
    assert result1["explanation"] == result2["explanation"]

def test_fallback_on_api_error():
    # Simulate Claude API failure
    mock_api_failure()
    explainer = Explainer()
    result = explainer.explain(...)
    
    assert "explanation" in result
    assert result["source"] == "fallback"  # Not "ai"

def test_token_limit():
    # Ensure response doesn't exceed 500 tokens
    explainer = Explainer()
    result = explainer.explain(...)
    token_count = estimate_tokens(result["explanation"])
    assert token_count <= 500

def test_disclaimer_included():
    # Every response must include legal disclaimer
    explainer = Explainer()
    result = explainer.explain(...)
    assert "disclaimer" in result
    assert "not financial advice" in result["disclaimer"]
```

### Phase 3 API Endpoint
```python
@app.post("/explain")
def explain_metric(request: ExplainRequest):
    """
    request = {
      user_id: "user_123",
      metric: "volatility",
      metric_value: 0.18,
      user_profile: {experience: "beginner", age: 35, ...}
    }
    """
    explainer = Explainer()
    explanation = explainer.explain(
        context=request.metric,
        metric=request.metric_value,
        user_profile=request.user_profile
    )
    
    return {
        "status": "success",
        "explanation": explanation["explanation"],
        "source": explanation["source"],
        "disclaimer": explanation["disclaimer"],
        "generation_time_ms": time.time() - start
    }

@app.post("/explain/feedback")
def submit_feedback(request: FeedbackRequest):
    """
    request = {user_id, explanation_id, feedback: "helpful" | "too_simple" | "wrong"}
    """
    log_explanation_feedback(request)
    return {"status": "feedback_recorded"}
```

### Phase 3 Self-Iteration Loop
```
1. Claude writes explainer.py with Explainer class
2. Claude writes prompts.py with 5+ template examples
3. Claude writes test_explainability.py
4. Claude runs: python -m pytest test_explainability.py
5. Test each template with different personas:
   - Beginner volatility explanation
   - Advanced Sharpe ratio explanation
   - Moderate downside risk explanation
6. Review LLM outputs for:
   - Accuracy (no wrong claims)
   - Clarity (appropriate jargon level)
   - Length (fits in 500 tokens)
7. APPROVED: When all tests pass + sample explanations are high quality
```

### Phase 3 Success Criteria
- ✅ Generate AI explanations for financial metrics
- ✅ Adapt to user experience level (beginner/intermediate/advanced)
- ✅ Cache responses to reduce API cost
- ✅ Include legal disclaimers
- ✅ Handle API failures gracefully
- ✅ Execute in <3 seconds
- ✅ All tests pass

---

## PHASE 4: NEWS SENTIMENT & TARGETED SCENARIOS
**Duration:** Days 10-12  
**Owner:** Claude Code (Sentiment Agent)  
**Definition of Done:** System fetches news → Detects sentiment → Adjusts MC scenarios

### Core Deliverable
```
INPUT: {
  portfolio: ["AAPL", "MSFT", "TLT", "GLD"],
  market_conditions: {
    fed_rate_decision: "hold",
    economic_data: "inflation_cooling",
    geopolitical_risk: "elevated",
    market_sentiment: "cautious"
  }
}

OUTPUT: {
  news_summary: [
    {
      headline: "Fed signals pause in rate hikes",
      source: "Reuters",
      sentiment: "positive",
      relevance_to_portfolio: 0.85,
      affected_assets: ["TLT", "AAPL"],
      impact: "Bonds likely to rally, tech gains from lower discount rates"
    },
    ...
  ],
  adjusted_scenarios: {
    base_case: {
      probability: 0.35,
      stock_return: 0.09,
      bond_return: 0.06,
      description: "Moderate growth, continued tech strength"
    },
    bullish_case: {
      probability: 0.30,  # Increased from 0.25 due to Fed pause
      stock_return: 0.14,
      bond_return: 0.08,
      description: "Strong rally on easing concerns, soft landing"
    },
    bearish_case: {
      probability: 0.25,  # Decreased from 0.35
      stock_return: -0.05,
      bond_return: 0.04,
      description: "Hard landing, recession triggered"
    },
    crisis_case: {
      probability: 0.10,
      stock_return: -0.25,
      bond_return: 0.15,
      description: "Geopolitical escalation, market shock"
    }
  },
  portfolio_impact_mc: {
    base_case_outcome: 680000,
    bullish_case_outcome: 890000,
    bearish_case_outcome: 420000,
    crisis_case_outcome: 280000,
    probability_weighted_expected: 610000
  }
}
```

### Strict Implementation Rules

#### Rule 1: No Real-Time News API in MVP
```python
# ✅ Use static daily news snapshot
NEWS_SNAPSHOT = {
    "timestamp": "2024-01-15T09:00:00Z",
    "items": [
        {
            "headline": "Fed signals pause in rate hikes",
            "source": "Reuters",
            "date": "2024-01-15"
        },
        ...
    ]
}

# Update once daily via scheduled task, not on-demand
# Or manually curated for demo

# ❌ DON'T USE (adds complexity)
# newsapi.org, finnhub, marketwatch scraping
```

**Reason:** Real-time news adds operational complexity for MVP. Daily snapshot sufficient.

#### Rule 2: Hardcoded Sentiment Analysis (No ML Model)
```python
# ✅ Rule-based sentiment using keyword matching
POSITIVE_KEYWORDS = [
    "surge", "rally", "gain", "profit", "beat", "growth",
    "bull", "optimistic", "strong", "recovery", "upside"
]

NEGATIVE_KEYWORDS = [
    "plunge", "crash", "loss", "miss", "decline",
    "bear", "pessimistic", "weak", "recession", "downside"
]

def analyze_sentiment(headline):
    pos_score = sum(1 for keyword in POSITIVE_KEYWORDS if keyword in headline.lower())
    neg_score = sum(1 for keyword in NEGATIVE_KEYWORDS if keyword in headline.lower())
    
    if pos_score > neg_score:
        return "positive"
    elif neg_score > pos_score:
        return "negative"
    else:
        return "neutral"

# ❌ DON'T USE (adds dependency)
# from transformers import pipeline
# classifier = pipeline("sentiment-analysis")
```

**Why rule-based?** No NLP library overhead. 90% accuracy on clear headlines. Good enough for MVP.

#### Rule 3: Asset Relevance Scoring (Hardcoded)
```python
# ✅ Hardcoded mapping
SENTIMENT_IMPACT = {
    "positive": {
        "stocks": {"return_delta": +0.02, "volatility_delta": -0.01},
        "bonds": {"return_delta": +0.005, "volatility_delta": 0},
        "real_estate": {"return_delta": +0.015, "volatility_delta": -0.005},
        "commodities": {"return_delta": 0, "volatility_delta": +0.02}
    },
    "negative": {
        "stocks": {"return_delta": -0.03, "volatility_delta": +0.02},
        "bonds": {"return_delta": -0.001, "volatility_delta": 0},
        "real_estate": {"return_delta": -0.02, "volatility_delta": +0.015},
        "commodities": {"return_delta": +0.01, "volatility_delta": +0.03}
    },
    "neutral": {
        "stocks": {"return_delta": 0, "volatility_delta": 0},
        "bonds": {"return_delta": 0, "volatility_delta": 0},
        "real_estate": {"return_delta": 0, "volatility_delta": 0},
        "commodities": {"return_delta": 0, "volatility_delta": 0}
    }
}

# Usage
impact = SENTIMENT_IMPACT["positive"]["stocks"]
adjusted_mu = base_mu + impact["return_delta"]
adjusted_sigma = base_sigma + impact["volatility_delta"]
```

**Why hardcoded?** Fast, deterministic, no ML training needed.

#### Rule 4: Scenario Weighting from Sentiment
```python
# ✅ Adjust scenario probabilities based on sentiment
SCENARIO_BASE_PROBABILITIES = {
    "bullish": 0.25,
    "base": 0.40,
    "bearish": 0.25,
    "crisis": 0.10
}

def adjust_scenario_probabilities(sentiment_vector):
    """
    sentiment_vector = average sentiment of all news items
    Range: -1.0 (all negative) to +1.0 (all positive)
    """
    prob = SCENARIO_BASE_PROBABILITIES.copy()
    
    if sentiment_vector > 0.3:  # Mostly positive news
        prob["bullish"] = 0.35
        prob["base"] = 0.35
        prob["bearish"] = 0.20
        prob["crisis"] = 0.10
    elif sentiment_vector < -0.3:  # Mostly negative news
        prob["bullish"] = 0.15
        prob["base"] = 0.30
        prob["bearish"] = 0.35
        prob["crisis"] = 0.20
    # else: keep base probabilities
    
    return prob

# Use adjusted probabilities in MC scenarios
```

#### Rule 5: Scenario-Specific Parameter Adjustments
```python
# ✅ Define each scenario's return/vol parameters
SCENARIOS = {
    "bullish": {
        "stocks_mu": 0.14,
        "stocks_sigma": 0.12,
        "bonds_mu": 0.06,
        "bonds_sigma": 0.04,
        "description": "Strong earnings, low inflation"
    },
    "base": {
        "stocks_mu": 0.10,
        "stocks_sigma": 0.16,
        "bonds_mu": 0.04,
        "bonds_sigma": 0.05,
        "description": "Historical average conditions"
    },
    "bearish": {
        "stocks_mu": -0.05,
        "stocks_sigma": 0.22,
        "bonds_mu": 0.03,
        "bonds_sigma": 0.06,
        "description": "Recession, high unemployment"
    },
    "crisis": {
        "stocks_mu": -0.25,
        "stocks_sigma": 0.35,
        "bonds_mu": 0.10,
        "bonds_sigma": 0.08,
        "description": "Financial panic, market crash"
    }
}

# For each scenario, run MC with specific μ, σ
for scenario_name, params in SCENARIOS.items():
    simulator = MonteCarloSimulator(
        assets=[
            {"name": "stocks", "weight": 0.6, "mu": params["stocks_mu"], "sigma": params["stocks_sigma"]},
            {"name": "bonds", "weight": 0.4, "mu": params["bonds_mu"], "sigma": params["bonds_sigma"]}
        ],
        ...
    )
    outcome = simulator.simulate_paths(years=30)
    scenario_results[scenario_name] = outcome
```

#### Rule 6: Max 5 News Items per Day
```python
# ✅ Limit scope
MAX_NEWS_ITEMS_PER_UPDATE = 5

# Rank by relevance to portfolio, keep top 5
ranked_news = sorted(news_items, key=lambda x: x['relevance_score'], reverse=True)
top_news = ranked_news[:MAX_NEWS_ITEMS_PER_UPDATE]
```

**Reason:** Prevents information overload, keeps output focused.

#### Rule 7: No External API Calls (Manual or Scheduled)
```python
# ✅ Option A: Manual update (one-time)
def load_news_snapshot(date="2024-01-15"):
    with open(f"data/news_{date}.json") as f:
        return json.load(f)

# ✅ Option B: Scheduled (if infrastructure available)
# Runs once daily at 4am EST (before market open)
@scheduler.scheduled_job('cron', hour=4, minute=0)
def daily_news_update():
    news = fetch_and_rank_news()
    save_to_file(news)

# ❌ DON'T DO (on-demand API calls)
# @app.get("/news")
# def get_latest_news():
#     return newsapi.everything(...)  # Fails if API down
```

#### Rule 8: Track Sentiment Accuracy
```python
# ✅ Log predictions vs actual outcomes
SENTIMENT_TRACKING = {
    "date": "2024-01-15",
    "sentiment_prediction": "positive",
    "predicted_scenarios": {
        "bullish": 0.35,
        "base": 0.35,
        "bearish": 0.20,
        "crisis": 0.10
    },
    "actual_market_return": 0.025,
    "correct_scenario": None  # Set after 1 month
}

# Use for Phase 4+ refinement
```

### Phase 4 Code Structure
```
news_sentiment/
├── sentiment_analyzer.py
│   ├── SentimentAnalyzer class
│   ├── analyze_headline(text) → "positive" | "neutral" | "negative"
│   ├── calculate_portfolio_relevance(headline, portfolio_assets)
│   └── aggregate_sentiment(news_items)
├── news_loader.py
│   ├── load_news_snapshot(date)
│   ├── rank_by_relevance(portfolio_assets)
│   └── limit_to_top_n(news_items, n=5)
├── scenario_adjuster.py
│   ├── adjust_scenario_probabilities(sentiment)
│   ├── adjust_asset_parameters(scenario, sentiment_adjustments)
│   └── run_scenario_simulation(scenario, adjusted_params)
├── test_sentiment.py
│   ├── test_sentiment_classification()
│   ├── test_relevance_scoring()
│   ├── test_scenario_adjustment()
│   └── test_mc_with_scenarios()
├── data/
│   ├── news_2024-01-15.json
│   ├── news_2024-01-16.json
│   └── ...
└── constants.py
    ├── SENTIMENT_KEYWORDS
    ├── SCENARIOS
    ├── SENTIMENT_IMPACT
```

### Phase 4 Test Cases (Strict)
```python
def test_sentiment_classification():
    # Positive headline
    assert analyze_sentiment("Tech stocks surge on earnings beat") == "positive"
    
    # Negative headline
    assert analyze_sentiment("Market crashes amid recession fears") == "negative"
    
    # Neutral headline
    assert analyze_sentiment("Market closes unchanged") == "neutral"

def test_relevance_scoring():
    # "Fed rate decision" is relevant to both stocks and bonds
    headline = "Fed signals pause in rate hikes"
    portfolio = ["AAPL", "TLT"]  # Tech stock + Bond ETF
    
    relevance = calculate_portfolio_relevance(headline, portfolio)
    assert relevance > 0.7  # High relevance

def test_scenario_probability_adjustment():
    # Positive sentiment should increase bullish probability
    positive_sentiment = 0.7
    prob = adjust_scenario_probabilities(positive_sentiment)
    
    assert prob["bullish"] > 0.25  # Increased from base 0.25
    assert prob["crisis"] == 0.10  # Crisis unchanged

def test_mc_with_adjusted_parameters():
    # Run MC with scenario-specific parameters
    scenario = "bullish"
    params = SCENARIOS[scenario]
    
    simulator = MonteCarloSimulator(
        assets=[
            {"name": "stocks", "weight": 0.6, "mu": params["stocks_mu"], "sigma": params["stocks_sigma"]},
            {"name": "bonds", "weight": 0.4, "mu": params["bonds_mu"], "sigma": params["bonds_sigma"]}
        ],
        ...
    )
    result = simulator.simulate_paths(years=30)
    
    assert result['p50'] > 500000  # Bullish should have higher expected outcome
```

### Phase 4 API Endpoint
```python
@app.get("/news-and-scenarios")
def get_news_with_scenarios(portfolio_symbols: List[str]):
    """
    Returns latest news + scenario-adjusted MC outcomes
    """
    # Load news
    news = load_news_snapshot()
    news = rank_by_relevance(portfolio_symbols)
    news = limit_to_top_n(news, 5)
    
    # Analyze sentiment
    headline_sentiments = [analyze_sentiment(item['headline']) for item in news]
    avg_sentiment = aggregate_sentiment(headline_sentiments)
    
    # Adjust scenarios
    scenario_probs = adjust_scenario_probabilities(avg_sentiment)
    
    # Run MC for each scenario
    scenario_outcomes = {}
    for scenario_name, probability in scenario_probs.items():
        params = SCENARIOS[scenario_name]
        result = run_scenario_simulation(params, portfolio_assets)
        scenario_outcomes[scenario_name] = {
            "probability": probability,
            "expected_return": result['p50'],
            "downside_risk": result['p5'],
            "description": params['description']
        }
    
    # Probability-weighted outcome
    weighted_outcome = sum(
        scenario_outcomes[s]['expected_return'] * scenario_outcomes[s]['probability']
        for s in scenario_outcomes
    )
    
    return {
        "news": news,
        "average_sentiment": avg_sentiment,
        "scenarios": scenario_outcomes,
        "probability_weighted_expected_outcome": weighted_outcome
    }
```

### Phase 4 Self-Iteration Loop
```
1. Claude writes sentiment_analyzer.py with keyword-based classification
2. Claude writes scenario_adjuster.py with SCENARIOS dict
3. Claude writes test_sentiment.py
4. Claude runs: python -m pytest test_sentiment.py
5. Test with sample news:
   - "Fed pauses rate hikes" → positive → bullish prob ↑
   - "Recession fears" → negative → bearish prob ↑
6. Verify MC outcomes adjust appropriately
7. APPROVED: When all tests pass + scenario outcomes differ correctly
```

### Phase 4 Success Criteria
- ✅ Load and classify news headlines
- ✅ Score relevance to user portfolio
- ✅ Adjust scenario probabilities based on sentiment
- ✅ Run MC simulations for each scenario
- ✅ Compute probability-weighted outcome
- ✅ All tests pass

---

## PHASE 5: DASHBOARD INTEGRATION & UI
**Duration:** Days 13-15  
**Owner:** Claude Code (Frontend Agent)  
**Definition of Done:** User sees interactive dashboard with all components

### Core Deliverable
Single-page React app with:
- Portfolio input form
- Real-time MC simulation outputs
- Paper trading interface
- AI explanations on hover
- News + scenarios panel

```
Dashboard Layout:
┌─────────────────────────────────────────────────┐
│ FinTwin AI - Financial Simulation & Explainability │
├─────────────────────────────────────────────────┤
│ [Portfolio Setup] [Paper Trading] [News & Scenarios] [Explanations] │
├─────────────────────────────────────────────────┤
│                                                 │
│ Portfolio Overview                              │
│ ┌──────────────────┐  ┌──────────────────┐    │
│ │ Initial Wealth   │  │ Annual Expenses  │    │
│ │ $100,000         │  │ $50,000          │    │
│ └──────────────────┘  └──────────────────┘    │
│                                                 │
│ Asset Allocation                                │
│ ┌──────────────────────────────────────────┐   │
│ │ Stocks: 60%    [=====------]              │   │
│ │ Bonds:  40%    [===--------]              │   │
│ └──────────────────────────────────────────┘   │
│                                                 │
│ Monte Carlo Outcomes (30 Years)                │
│ ┌──────────────────────────────────────────┐   │
│ │                                          │   │
│ │   Distribution of Final Wealth           │   │
│ │        ╱╲                                │   │
│ │       ╱  ╲                               │   │
│ │      ╱    ╲                              │   │
│ │     ╱      ╲                             │   │
│ │────────────────────────────── (x-axis)  │   │
│ │   $180K  $520K  $850K                   │   │
│ │   5th    50th   75th percentile         │   │
│ └──────────────────────────────────────────┘   │
│                                                 │
│ Risk Metrics                                    │
│ ┌──────────────────┐  ┌──────────────────┐    │
│ │ Volatility       │  │ Downside Risk    │    │
│ │ 18%   ? [explain]│  │ -18%   ? [explain]│    │
│ └──────────────────┘  └──────────────────┘    │
│                                                 │
└─────────────────────────────────────────────────┘
```

### Strict Implementation Rules

#### Rule 1: Use React Hooks Only (No Redux)
```javascript
// ✅ DO THIS
import { useState, useEffect } from 'react';

export function Dashboard() {
  const [portfolio, setPortfolio] = useState({...});
  const [mcResults, setMcResults] = useState(null);
  
  useEffect(() => {
    fetchSimulation(portfolio).then(setMcResults);
  }, [portfolio]);
}

// ❌ DON'T USE
// import { useSelector, useDispatch } from 'redux';
```

**Reason:** Simpler state management for MVP. No Redux boilerplate.

#### Rule 2: Fetch from Phase 1-4 Backend APIs Only
```javascript
// ✅ ONLY these endpoints
const API_ENDPOINTS = {
  simulate: "/api/simulate",           // Phase 1 (MC)
  portfolio: "/api/portfolio",         // Phase 2 (Paper Trading)
  explain: "/api/explain",              // Phase 3 (AI)
  newsAndScenarios: "/api/news-and-scenarios"  // Phase 4
};

// Call with standard fetch
const response = await fetch(`${API_ENDPOINTS.simulate}`, {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify(portfolio)
});
```

#### Rule 3: Use Recharts for Visualization Only
```javascript
// ✅ Use Recharts (lightweight charting library)
import { LineChart, Line, XAxis, YAxis } from 'recharts';

export function WealthChart({ paths }) {
  const data = paths.map((p, i) => ({month: i, wealth: p}));
  return (
    <LineChart width={600} height={300} data={data}>
      <XAxis dataKey="month" />
      <YAxis />
      <Line type="monotone" dataKey="wealth" stroke="#8884d8" />
    </LineChart>
  );
}

// ❌ DON'T USE
// import D3 from 'd3';  // Too heavy for MVP
// canvas.drawPath(...)  // Manual drawing too complex
```

#### Rule 4: No Complex State Management
```javascript
// ✅ Single state object
const [state, setState] = useState({
  portfolio: {...},
  mcResults: null,
  selectedMetric: null,
  explanation: null,
  loading: false
});

// ✅ Simple updaters
const updatePortfolio = (newPort) => setState({...state, portfolio: newPort});
const setLoading = (loading) => setState({...state, loading});

// ❌ DON'T USE (Redux, Context cascades, etc.)
```

#### Rule 5: One Component Per Section
```
components/
├── PortfolioSetup.jsx       # Input form
├── MonteCarloResults.jsx    # MC outputs (chart + percentiles)
├── RiskMetrics.jsx           # Volatility, VaR, etc.
├── PaperTrading.jsx          # Trade journal
├── NewsAndScenarios.jsx      # News + scenario outcomes
├── Explainer.jsx             # AI explanation panel
└── Dashboard.jsx             # Main layout (imports all)
```

**Rule:** Max 150 lines per component. If longer, split.

#### Rule 6: Form Validation (Client-Side)
```javascript
function validatePortfolioInput(data) {
  const errors = [];
  
  if (!data.initialWealth || data.initialWealth < 10000) {
    errors.push("Initial wealth must be at least $10,000");
  }
  if (!data.annualExpenses || data.annualExpenses < 0) {
    errors.push("Annual expenses must be non-negative");
  }
  if (data.assets.length === 0) {
    errors.push("Must have at least one asset");
  }
  const weightSum = data.assets.reduce((sum, a) => sum + a.weight, 0);
  if (Math.abs(weightSum - 1.0) > 0.01) {
    errors.push("Asset weights must sum to 100%");
  }
  
  return errors.length === 0 ? null : errors;
}

// Usage in form submit
const errors = validatePortfolioInput(formData);
if (errors) {
  setFormErrors(errors);
  return;
}
// Proceed with simulation
```

#### Rule 7: Error Boundary (Graceful Failure)
```javascript
export class ErrorBoundary extends React.Component {
  state = { hasError: false, error: null };

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="error-container">
          <h2>Something went wrong</h2>
          <p>{this.state.error?.message}</p>
          <button onClick={() => window.location.reload()}>
            Reload Page
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}

// Wrap entire app
<ErrorBoundary>
  <Dashboard />
</ErrorBoundary>
```

#### Rule 8: Loading States Everywhere
```javascript
// ✅ Show loading for every async operation
{loading ? (
  <div className="loading">Simulating... (1000 paths)</div>
) : (
  <div className="results">{results}</div>
)}

// ❌ DON'T SILENTLY WAIT
// Just show results without feedback
```

### Phase 5 Code Structure
```
frontend/
├── components/
│   ├── PortfolioSetup.jsx
│   ├── MonteCarloResults.jsx
│   ├── RiskMetrics.jsx
│   ├── PaperTrading.jsx
│   ├── NewsAndScenarios.jsx
│   ├── Explainer.jsx
│   └── Dashboard.jsx
├── hooks/
│   ├── useSimulation.js        # Fetch MC data
│   ├── useExplanation.js       # Fetch explanations
│   └── usePaperTrading.js      # Manage trades
├── utils/
│   ├── formatters.js           # Format currency, percentages
│   ├── validation.js           # Input validation
│   └── api.js                  # API client
├── styles/
│   ├── App.css
│   └── components.css
├── App.jsx
└── index.jsx
```

### Phase 5 Test Cases (Strict)
```javascript
import { render, screen, fireEvent } from '@testing-library/react';
import Dashboard from './Dashboard';

describe('Dashboard', () => {
  test('renders portfolio setup form', () => {
    render(<Dashboard />);
    expect(screen.getByText(/Initial Wealth/)).toBeInTheDocument();
  });

  test('validates initial wealth input', () => {
    const { getByText } = render(<Dashboard />);
    fireEvent.click(getByText(/Simulate/));
    expect(getByText(/at least $10,000/)).toBeInTheDocument();
  });

  test('displays MC results after simulation', async () => {
    render(<Dashboard />);
    // Fill form and submit
    fireEvent.change(screen.getByLabelText(/Initial Wealth/), {target: {value: 100000}});
    fireEvent.click(screen.getByText(/Simulate/));
    
    // Wait for results
    const p50 = await screen.findByText(/\$520,000/);
    expect(p50).toBeInTheDocument();
  });

  test('shows loading state during simulation', () => {
    render(<Dashboard />);
    fireEvent.click(screen.getByText(/Simulate/));
    expect(screen.getByText(/Simulating/)).toBeInTheDocument();
  });
});
```

### Phase 5 API Integration
```javascript
// utils/api.js
export const api = {
  async simulate(portfolio) {
    const response = await fetch('/api/simulate', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(portfolio)
    });
    if (!response.ok) throw new Error('Simulation failed');
    return response.json();
  },

  async explain(context, metric, userProfile) {
    const response = await fetch('/api/explain', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ context, metric, user_profile: userProfile })
    });
    if (!response.ok) throw new Error('Explanation failed');
    return response.json();
  },

  async getNewsAndScenarios(portfolioSymbols) {
    const response = await fetch(
      `/api/news-and-scenarios?symbols=${portfolioSymbols.join(',')}`
    );
    if (!response.ok) throw new Error('News fetch failed');
    return response.json();
  }
};
```

### Phase 5 Self-Iteration Loop
```
1. Claude creates React components using Phase 1-4 backend
2. Claude writes component tests
3. Claude runs: npm test
4. IF tests fail → Fix → Re-run → LOOP
5. Verify all API endpoints respond
6. Test full user flow:
   - Input portfolio
   - See MC results
   - Click "Explain volatility"
   - See AI explanation
   - View news & scenarios
7. APPROVED: When all tests pass + UI responsive
```

### Phase 5 Success Criteria
- ✅ Forms accept portfolio input
- ✅ Display MC outcomes with visualization
- ✅ Show risk metrics with explanations
- ✅ Paper trading interface functional
- ✅ News and scenarios displayed
- ✅ All API calls working
- ✅ Responsive design (desktop/mobile)
- ✅ All tests pass

---

## PHASE 6: DEPLOYMENT & SELF-ITERATION SETUP
**Duration:** Days 16-18  
**Owner:** Claude Code (DevOps Agent)  
**Definition of Done:** MVP runs in production, self-healing on code updates

### Core Deliverable
- Docker containerization
- CI/CD pipeline (auto-test + auto-deploy)
- Monitoring + alerting
- Self-iterating development loop

### Strict Implementation Rules

#### Rule 1: Single Docker Image (No Microservices)
```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Why single image?** MVP doesn't need service separation. Single container = easier deployment.

#### Rule 2: Environment Variables for Config
```
.env.production:
DEBUG=false
API_PORT=8000
CLAUDE_API_KEY=sk-...
MAX_SIMULATION_TIME=2000  # milliseconds
CACHE_TTL=86400
NEWS_UPDATE_HOUR=4  # 4am EST
```

**Why .env?** Easy config changes without code changes.

#### Rule 3: Health Check Endpoint
```python
@app.get("/health")
def health_check():
    """Liveness probe - returns 200 if system healthy"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }
```

#### Rule 4: Unit Test Coverage Requirement
```
Coverage must be ≥80%:
- Monte Carlo: 95%
- Paper Trading: 90%
- AI Explainability: 85%
- News Sentiment: 85%
```

Run before every deploy:
```bash
pytest --cov=. --cov-report=html
# If coverage < 80%, block deployment
```

#### Rule 5: Automated Testing Pipeline
```yaml
# .github/workflows/test.yml (if using GitHub)
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: pip install -r requirements.txt
      - name: Run tests
        run: pytest --cov=. --cov-report=term
      - name: Check coverage
        run: |
          coverage=$(coverage report | grep TOTAL | awk '{print $NF}')
          if [[ ${coverage%\%} -lt 80 ]]; then exit 1; fi
```

#### Rule 6: Staged Deployment
```
Deployment Stages:
1. DEV: Every commit → Tests run → If pass → Deploy to dev server
2. STAGING: Manual trigger → Full E2E tests → If pass → Deploy to staging
3. PRODUCTION: Manual approval → Deploy to prod

No pushing to production without manual approval.
```

#### Rule 7: Rollback Strategy
```bash
# If production breaks:
git log --oneline
git revert <broken_commit>
git push production
# Automatic redeploy to previous stable version
```

#### Rule 8: Claude Self-Iteration Instructions
```
Claude Development Loop:
1. User commits changes to github.com/fintwin/repo
2. GitHub Actions runs pytest + coverage check
3. If tests fail:
   → Claude clones repo
   → Claude identifies failure
   → Claude fixes code
   → Claude commits fix
   → Loop back to step 2
4. If tests pass:
   → Deploy to staging
   → Run E2E tests
   → If pass: Deploy to production
   → Monitor health endpoint
   → If health fails: Auto-rollback

User only needs to trigger: "Claude, iterate on the codebase"
Everything else is automatic.
```

### Phase 6 Code Structure
```
.
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.production
├── .env.development
├── main.py               # FastAPI entry point
├── monte_carlo/
├── paper_trading/
├── ai_explainability/
├── news_sentiment/
├── frontend/
├── tests/
│   ├── unit/
│   └── integration/
├── .github/
│   └── workflows/
│       ├── test.yml
│       └── deploy.yml
└── docs/
    └── API.md
```

### Phase 6 Test Cases (Strict)
```python
# tests/integration/test_full_flow.py
def test_full_user_flow():
    """
    Simulate complete user journey:
    1. Input portfolio
    2. Get MC simulation
    3. Add paper trade
    4. Get risk metrics with explanation
    5. View news & scenarios
    """
    # Step 1: Portfolio input
    portfolio = {
        "initial_wealth": 100000,
        "annual_expenses": 50000,
        "assets": [
            {"name": "Stocks", "weight": 0.6, "mu": 0.10, "sigma": 0.16},
            {"name": "Bonds", "weight": 0.4, "mu": 0.04, "sigma": 0.05}
        ],
        "years": 30
    }
    
    # Step 2: Simulate
    response = client.post("/api/simulate", json=portfolio)
    assert response.status_code == 200
    results = response.json()
    assert "percentiles" in results
    
    # Step 3: Paper trade
    trade = {
        "portfolio_id": "test",
        "symbol": "AAPL",
        "action": "buy",
        "qty": 10,
        "price": 150.0,
        "date": "2024-01-15"
    }
    response = client.post("/api/portfolio/test/trade", json=trade)
    assert response.status_code == 200
    
    # Step 4: Get explanation
    response = client.post("/api/explain", json={
        "metric": "volatility",
        "metric_value": 0.16,
        "user_profile": {"experience": "beginner"}
    })
    assert response.status_code == 200
    assert "explanation" in response.json()
    
    # Step 5: News & scenarios
    response = client.get("/api/news-and-scenarios?symbols=AAPL")
    assert response.status_code == 200
    assert "news" in response.json()
    
    # All steps successful
    assert all([...])
```

### Phase 6 Monitoring
```python
# monitoring.py
import logging
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger('fintwin')

def log_simulation(duration_ms, num_paths, percentiles):
    logger.info(f"Simulation: {num_paths} paths in {duration_ms}ms, p50={percentiles['p50']}")

def log_api_call(endpoint, status_code, duration_ms):
    logger.info(f"API: {endpoint} → {status_code} in {duration_ms}ms")

def log_error(endpoint, error):
    logger.error(f"API: {endpoint} ERROR: {error}")

# Alert thresholds
ALERT_IF_SIMULATION_TIME > 3000  # > 3 seconds
ALERT_IF_API_ERROR_RATE > 0.05   # > 5% errors
ALERT_IF_MEMORY_USAGE > 512MB
```

### Phase 6 Self-Iteration Instructions for Claude Code
```
AUTOMATED DEVELOPMENT WORKFLOW:

[Day 1] Initial Development
claude_code --mode development \
  --repo https://github.com/fintwin/repo \
  --task "Build Phases 1-6"

Result: 6 phases implemented, all tests passing

[Day 2+] Auto-Iteration
claude_code --mode production \
  --watch-git true \
  --auto-fix-tests true \
  --auto-deploy-staging true

This enables:
✅ Every commit → Tests run
✅ Test failure → Claude fixes
✅ Tests pass → Deploy to staging
✅ Staging pass → Deploy to prod
✅ Prod error → Auto-rollback
✅ Coverage < 80% → Block deploy

USER INTERACTION:
1. "Claude, improve Monte Carlo accuracy"
   → Claude modifies simulator.py
   → Tests run, catch issues
   → Claude fixes
   → Auto-deploys
   
2. "Claude, add portfolio rebalancing"
   → Claude adds feature to paper_trading
   → Tests cover new feature
   → If fails, Claude iterates
   → If passes, auto-deploys

3. "Claude, fix the news sentiment lag"
   → Claude identifies bottleneck
   → Optimizes news_sentiment.py
   → Performance tests validate
   → Auto-deploys
```

### Phase 6 Success Criteria
- ✅ Docker image builds without errors
- ✅ All unit tests pass (≥80% coverage)
- ✅ Integration tests pass
- ✅ Health endpoint responds
- ✅ CI/CD pipeline functional
- ✅ Deployment automation working
- ✅ Monitoring + alerting setup
- ✅ Rollback strategy tested

---

## SUMMARY: 6-PHASE ROADMAP

| Phase | Component | Duration | Key Deliverable | Owner |
|-------|-----------|----------|-----------------|-------|
| 1 | Monte Carlo Engine | Days 1-3 | 1000-path simulation, <2s execution | Claude (Sim Agent) |
| 2 | Paper Trading | Days 4-6 | Portfolio trades + risk metrics | Claude (Trade Agent) |
| 3 | AI Explainability | Days 7-9 | Metric explanations, templated prompts | Claude (Explain Agent) |
| 4 | News Sentiment | Days 10-12 | News classification + scenario adjustment | Claude (Sentiment Agent) |
| 5 | Dashboard UI | Days 13-15 | React app, all components connected | Claude (Frontend Agent) |
| 6 | Deployment & CI/CD | Days 16-18 | Docker, auto-testing, auto-deployment | Claude (DevOps Agent) |

---

## CRITICAL CONSTRAINTS (Non-Negotiable)

### For All Phases:
1. ✅ **No external data APIs** (use cached/static data)
2. ✅ **No complex state management** (useState + simple reducers only)
3. ✅ **All tests must pass** before deployment
4. ✅ **100% backward compatibility** (each phase extends, doesn't break previous)
5. ✅ **Self-documenting code** (clear names, docstrings, no comments on obvious code)
6. ✅ **Strict input validation** (defensive programming)
7. ✅ **Error handling everywhere** (try-except, error boundaries, fallbacks)
8. ✅ **Performance targets must be met** (MC <2s, API <1s, UI <100ms)

### For Claude Code Self-Iteration:
1. ✅ Tests run automatically on every commit
2. ✅ Code fails → Claude identifies → Claude fixes → Tests re-run
3. ✅ Deployment only after all tests pass
4. ✅ Rollback available if production fails
5. ✅ No manual intervention except user requests

---

## GETTING STARTED

```bash
# Day 1
cd /path/to/fintwin-repo
git init

# Create Phase 1 structure
mkdir -p monte_carlo tests/unit tests/integration
touch monte_carlo/simulator.py monte_carlo/constants.py tests/unit/test_monte_carlo.py

# Claude Code starts development
claude_code --mode development \
  --start-phase 1 \
  --target-completion "Day 3"
```

From here, Claude Code takes over and self-iterates until all 6 phases are complete.

---

**END OF BLUEPRINT**