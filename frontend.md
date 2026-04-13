# Financial Decision Engine – Frontend Architecture

## 1. Application Structure

### 1.1 Primary Navigation (Top-Level)

```
/app
 ├── Dashboard (Home)
 ├── Simulator (Core Engine)
 ├── Portfolio (Digital Twin State)
 ├── Scenarios (What-if Analysis)
 ├── Insights (AI Interpretation Layer)
 ├── Risk Lab (Advanced Metrics)
 ├── Market Context (Sentiment + Macro)
 ├── Activity / Logs (Auditability)
 └── Settings
```

### Global Enhancement: Action Layer

An overlay system across all modules providing:

* Suggested portfolio adjustments
* Risk-based rebalancing prompts
* Decision nudges post-simulation

---

## 1.2 Key Screens Breakdown

### 1. Dashboard (Command Center)

**Purpose:** High-level probabilistic overview

**Core Components:**

* Probability of Success (Primary KPI)
* Probability Cone Chart (Monte Carlo)
* VaR / CVaR
* Max Drawdown Distribution
* Portfolio Snapshot
* AI Insight Summary

**Enhancements:**

* Decision Summary Panel
* Risk Ranking (Top 3)
* User Persona Badge
* Confidence Indicator
* Time-based Milestones

**States:**

* Empty
* Loading
* Degraded
* Advisory Mode

---

### 2. Simulator (Core Engine)

**User Actions:**

* Adjust retirement age
* Modify contributions
* Change asset allocation
* Inject macro assumptions

**Outputs:**

* Probability cone
* Distribution histogram
* Tail-risk visualization

**Enhancements:**

* Guided Decision Mode
* Action Suggestions Panel
* Behavioral Friction Layer

**Modes:**

* Quick Mode
* Deep Simulation
* Guided Mode

---

### 3. Portfolio (Digital Twin)

**Displays:**

* Assets
* Allocations
* Historical performance
* Correlation matrix

**Enhancements:**

* Risk Identity Mapping
* Scenario Vulnerability Indicator
* Suggested Rebalancing

---

### 4. Scenarios (Decision Engine)

**Capabilities:**

* Scenario comparison (A/B/C)
* Probability distribution comparison
* Delta analysis

**Enhancements:**

* Best Scenario Recommendation
* Narrative Comparison
* Decision Confidence Score

---

### 5. Insights (AI Layer)

**Principles:**

* Derived strictly from structured data
* Always include source metrics and confidence

**Enhancements:**

* Top 3 prioritized insights
* Comparative insights
* Actionable guidance
* Timeline-based narratives

---

### 6. Risk Lab (Advanced)

**Displays:**

* VaR (95%, 99%)
* CVaR
* Tail distributions
* Sensitivity sliders

**Enhancements:**

* Real-world interpretation
* Stress scenario presets

---

### 7. Market Context

**Displays:**

* Sentiment analysis
* Market regime
* News overlays

**Enhancements:**

* Bull vs Bear narratives
* Context-aware risk warnings
* Integration with Simulator & Dashboard

---

### 8. Activity / Audit Log

**Purpose:** Trust and transparency

**Tracks:**

* Inputs
* Parameters
* Outputs
* Timestamps

**Enhancements:**

* Decision tracking
* Planned vs Actual comparison

---

## 1.3 User Flow

### Core Flow

1. User lands on Dashboard
2. Adjusts parameters in Simulator
3. Triggers simulation
4. Receives real-time updates (WebSocket)
5. Charts update
6. AI insights refresh

### Extended Flow

1. AI suggests actions
2. User validates via paper trading
3. Feedback loop (planned vs actual)
4. Refined decisions

---

## 2. Component Architecture

### 2.1 Atomic Design

**Atoms:**

* Button
* Input
* Tag
* Tooltip
* Badge
* PersonaTag

**Molecules:**

* MetricCard
* SliderControl
* DistributionLegend
* InsightBlock
* ActionCard

**Organisms:**

* ProbabilityConeChart
* SimulationPanel
* RiskDistributionChart
* ScenarioComparisonTable
* DecisionSummaryPanel
* ActionRecommendationPanel

**Templates:**

* DashboardLayout
* SimulationLayout
* SplitViewLayout

---

## 3. Technology Stack

* React / Next.js
* Zustand (State Management)
* D3.js (Visualization)
* WebSockets (Real-time updates)

**Enhancement:**

* Event-driven hooks for action recommendations

---

## 4. State Management

**Layers:**

* Simulation State
* Portfolio State
* Market Context State
* Decision State

**Decision State Includes:**

* Selected scenario
* Accepted recommendations
* Paper trading state

---

## 5. API Integration Strategy

**Services:**

* simulation.service.ts
* portfolio.service.ts
* market.service.ts
* decision.service.ts
* paperTrading.service.ts

**Enhancements:**

* Feedback ingestion
* Context-aware responses

---

## 6. Responsive Design

* Beginner / Intermediate / Advanced modes
* Mobile-first decision summaries

---

## 7. Accessibility

* Plain-language summaries
* Guided narration (beginner mode)

---

## 8. Design System

* Confidence-based color overlays
* Visual hierarchy tiers

---

## 9. UX Strategy

**Principles:**

1. Show distributions, not points
2. Progressive disclosure
3. Explainability
4. Risk awareness
5. Actionability
6. Behavioral guardrails
7. Narrative-driven insights

---

## 10. Performance & Scalability

* Incremental UI updates
* Low-latency feedback loops

---

## 11. Micro-Interactions

* Action highlights
* Decision confirmations
* Paper trading result animations

---

## Final Architectural Insight

This system behaves as:

> A Financial Cockpit + Decision Engine

Where:

* Users explore uncertainty
* Actions update probabilistic outcomes
* AI explains (does not compute)
* Insights lead to actions
* Actions are validated via simulation
* Trust is built through transparency and feedback loops
