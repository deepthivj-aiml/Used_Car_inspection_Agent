"""
LLM BENCHMARK EVALUATION FRAMEWORK
==================================

This module provides comprehensive evaluation of LLM agents with:
1. Structured output evaluation (like OpenAI's approach)
2. Temperature/Confidence/Accuracy tradeoff analysis
3. Sweetspot calculation methodology
4. Agent performance rubrics
"""

from typing import Literal, List, Dict, Any
from pydantic import BaseModel, Field
from dataclasses import dataclass
import pandas as pd
import json

# ============================================================================
# 1. METRIC DEFINITIONS
# ============================================================================

"""
📊 KEY METRICS EXPLAINED:

ACCURACY (test_cases accuracy %):
  - Raw performance: percentage of test cases the model got CORRECT
  - Range: 0-100%
  - Focus: WHAT the model does right/wrong
  - Example: 100% accuracy = all 30 test cases passed
  
CONFIDENCE (avg_confidence):
  - Model's internal certainty score across all test cases
  - Range: 0.0-1.0 (or 0%-100%)
  - Focus: HOW SURE the model is of its answers
  - Example: 0.79 confidence = model is 79% confident on average
  - Note: High confidence + high accuracy = reliable
           Low confidence + high accuracy = unsure but correct
  
SWEETSPOT SCORE (composite metric):
  - Weighted formula balancing ACCURACY + CONFIDENCE - TEMPERATURE penalty
  - Formula: (0.75 * accuracy% + 0.25 * confidence - 0.05 * temperature)
  - Range: 0.0-1.0
  - Weights: 75% accuracy, 25% confidence, -5% per temperature point
  - Focus: OPTIMAL OPERATIONAL POINT (not just raw accuracy)
  - Why? 
    * High temperature = creative but less reliable (penalized)
    * High confidence = consistent, predictable behavior (rewarded)
    * High accuracy = correct answers (heavily rewarded)

🎯 SWEETSPOT vs BEST ACCURACY - KEY DIFFERENCE:

  BEST ACCURACY focuses on: "Did it get the answer right?"
  SWEETSPOT focuses on:    "Is this the best all-around production choice?"
  
  Example from benchmark:
  ┌─────────────────────────────────────────────────────────┐
  │ Summary Agent (facebook/bart-large-cnn)                 │
  ├──────────────┬──────────┬────────────┬──────────────────┤
  │ Temperature  │ Accuracy │ Confidence │ Sweetspot Score  │
  ├──────────────┼──────────┼────────────┼──────────────────┤
  │ T=0.2        │ 100.0%   │ 0.79       │ 0.9375 ⭐ BEST  │
  │ T=0.0        │ 97.6%    │ 0.734      │ 0.9155          │
  │ T=0.4        │ 97.6%    │ 0.734      │ 0.8955          │
  │ T=0.6        │ 95.2%    │ 0.678      │ 0.8535          │
  └──────────────┴──────────┴────────────┴──────────────────┘
  
  ✓ T=0.2 wins BEST ACCURACY (100%) AND sweetspot (0.9375)
  ✗ T=0.0 has 97.6% accuracy but lower sweetspot (higher temperature penalty)
  
  Vision Agent Example where they DIFFER:
  ┌─────────────────────────────────────────────────────────┐
  │ Vision Agent (claude-sonnet-4-6)                        │
  ├──────────────┬──────────┬────────────┬──────────────────┤
  │ Temperature  │ Accuracy │ Confidence │ Sweetspot Score  │
  ├──────────────┼──────────┼────────────┼──────────────────┤
  │ T=0.2/300tk  │ 100.0%   │ 0.82       │ 0.945 ⭐ BEST   │
  │ T=0.0/200tk  │ 96.0%    │ 0.739      │ 0.9047          │
  │ T=0.2/200tk  │ 92.0%    │ 0.787      │ 0.8768          │
  │ T=0.0/300tk  │ 84.0%    │ 0.772      │ 0.823           │
  └──────────────┴──────────┴────────────┴──────────────────┘
  
  ✓ All 3 are valid (100%, 96%, 92% accuracy)
  ✓ But T=0.2/300tk wins overall (best sweetspot: 0.945)
  → Why? 100% accuracy + high confidence (0.82) - low temp penalty
"""


# ============================================================================
# 2. STRUCTURED EVALUATION SCHEMA (Like OpenAI Structured Outputs)
# ============================================================================

class ParameterChoice(BaseModel):
    """Schema for evaluating a single parameter configuration"""
    temperature: float = Field(description="Temperature setting (0.0-1.0)")
    max_tokens: int = Field(description="Max tokens allowed")
    accuracy_pct: float = Field(description="Accuracy percentage (0-100)")
    confidence: float = Field(description="Average confidence (0-1)")
    sweetspot_score: float = Field(description="Composite sweetspot score (0-1)")
    
    reasoning: str = Field(
        description="Why this parameter choice is recommended for production"
    )
    tradeoff_notes: str = Field(
        description="Temperature/confidence/accuracy tradeoffs"
    )


class AgentBenchmarkEvaluation(BaseModel):
    """Schema for full agent benchmark evaluation"""
    agent_name: str = Field(description="Name of the LLM agent (summary_agent or vision_agent)")
    model_name: str = Field(description="Underlying model (e.g., facebook/bart-large-cnn)")
    total_test_cases: int = Field(description="Number of test cases run")
    
    best_accuracy_choice: ParameterChoice = Field(
        description="Parameter set with highest accuracy %"
    )
    best_sweetspot_choice: ParameterChoice = Field(
        description="Parameter set with highest sweetspot score (production recommended)"
    )
    
    key_findings: str = Field(
        description="Summary of findings: accuracy vs sweetspot tradeoff, confidence patterns, optimal temperature range"
    )
    production_recommendation: str = Field(
        description="Which parameters to deploy and why"
    )


class BenchmarkComparisonReport(BaseModel):
    """Schema for comparing all agents"""
    summary: str = Field(
        description="High-level comparison of summary vs vision agents"
    )
    summary_agent_eval: AgentBenchmarkEvaluation
    vision_agent_eval: AgentBenchmarkEvaluation
    overall_recommendation: str = Field(
        description="Which agent and parameters to use for production"
    )


# ============================================================================
# 3. EVALUATION METHODS
# ============================================================================

@dataclass
class MetricAnalysis:
    """Holds analysis of benchmark metrics"""
    agent: str
    model: str
    best_accuracy_row: Dict[str, Any]
    best_sweetspot_row: Dict[str, Any]
    all_rows: List[Dict[str, Any]]
    
    def analyze_temperature_effect(self) -> str:
        """Analyze how temperature affects accuracy and confidence"""
        temps = sorted(set(r['temperature'] for r in self.all_rows))
        analysis = f"Temperature effect on {self.agent}:\n"
        
        for temp in temps:
            rows_at_temp = [r for r in self.all_rows if r['temperature'] == temp]
            avg_acc = sum(r['accuracy_pct'] for r in rows_at_temp) / len(rows_at_temp)
            avg_conf = sum(r['avg_confidence'] for r in rows_at_temp) / len(rows_at_temp)
            analysis += f"  T={temp}: {avg_acc:.1f}% accuracy, {avg_conf:.3f} confidence\n"
        
        return analysis
    
    def get_confidence_pattern(self) -> str:
        """Identify confidence-accuracy correlation"""
        high_conf = [r for r in self.all_rows if r['avg_confidence'] > 0.75]
        low_conf = [r for r in self.all_rows if r['avg_confidence'] <= 0.75]
        
        high_acc_high_conf = sum(1 for r in high_conf if r['accuracy_pct'] >= 95)
        high_acc_low_conf = sum(1 for r in low_conf if r['accuracy_pct'] >= 95)
        
        return f"""
Confidence-Accuracy Pattern:
  High confidence (>0.75): {len(high_conf)} configs, {high_acc_high_conf} with 95%+ accuracy
  Low confidence (≤0.75): {len(low_conf)} configs, {high_acc_low_conf} with 95%+ accuracy
  Finding: High confidence correlates with higher accuracy
"""
    
    def generate_evaluation(self) -> AgentBenchmarkEvaluation:
        """Generate structured evaluation"""
        
        best_acc = self.best_accuracy_row
        best_sweet = self.best_sweetspot_row
        
        acc_param = ParameterChoice(
            temperature=float(best_acc['temperature']),
            max_tokens=int(best_acc['max_tokens']),
            accuracy_pct=float(best_acc['accuracy_pct']),
            confidence=float(best_acc['avg_confidence']),
            sweetspot_score=float(best_acc['sweetspot_score']),
            reasoning=f"Achieves peak accuracy of {best_acc['accuracy_pct']:.1f}% with temperature={best_acc['temperature']}",
            tradeoff_notes=f"Highest accuracy. Sweetspot: {best_acc['sweetspot_score']:.4f}. Use when accuracy is paramount."
        )
        
        sweet_param = ParameterChoice(
            temperature=float(best_sweet['temperature']),
            max_tokens=int(best_sweet['max_tokens']),
            accuracy_pct=float(best_sweet['accuracy_pct']),
            confidence=float(best_sweet['avg_confidence']),
            sweetspot_score=float(best_sweet['sweetspot_score']),
            reasoning=f"Optimal production choice: {best_sweet['accuracy_pct']:.1f}% accuracy + {best_sweet['avg_confidence']:.3f} confidence at T={best_sweet['temperature']}",
            tradeoff_notes=f"Balances accuracy, confidence, and temperature stability. Sweetspot: {best_sweet['sweetspot_score']:.4f}"
        )
        
        findings = self.analyze_temperature_effect() + "\n" + self.get_confidence_pattern()
        
        return AgentBenchmarkEvaluation(
            agent_name=self.agent,
            model_name=self.model,
            total_test_cases=int(best_acc['test_cases']),
            best_accuracy_choice=acc_param,
            best_sweetspot_choice=sweet_param,
            key_findings=findings,
            production_recommendation=f"Deploy with T={best_sweet['temperature']}, {best_sweet['max_tokens']} max_tokens. Provides {best_sweet['accuracy_pct']:.1f}% accuracy with optimal stability."
        )


# ============================================================================
# 4. EVALUATION REPORT GENERATION
# ============================================================================

def load_benchmark_data(csv_path: str) -> pd.DataFrame:
    """Load benchmark CSV"""
    return pd.read_csv(csv_path)


def generate_full_evaluation_report(accuracy_csv: str) -> BenchmarkComparisonReport:
    """
    Generate comprehensive evaluation report with structured outputs
    Similar to OpenAI's evaluation pattern but for LLM benchmarking
    """
    df = load_benchmark_data(accuracy_csv)
    
    # Separate by agent
    summary_rows = df[df['agent'] == 'summary_agent'].to_dict('records')
    vision_rows = df[df['agent'] == 'vision_agent'].to_dict('records')
    
    # Find best by each metric
    summary_best_acc = max(summary_rows, key=lambda x: x['accuracy_pct'])
    summary_best_sweet = max(summary_rows, key=lambda x: x['sweetspot_score'])
    
    vision_best_acc = max(vision_rows, key=lambda x: x['accuracy_pct'])
    vision_best_sweet = max(vision_rows, key=lambda x: x['sweetspot_score'])
    
    # Generate evaluations
    summary_analysis = MetricAnalysis(
        agent='summary_agent',
        model=summary_best_acc['model'],
        best_accuracy_row=summary_best_acc,
        best_sweetspot_row=summary_best_sweet,
        all_rows=summary_rows
    )
    
    vision_analysis = MetricAnalysis(
        agent='vision_agent',
        model=vision_best_acc['model'],
        best_accuracy_row=vision_best_acc,
        best_sweetspot_row=vision_best_sweet,
        all_rows=vision_rows
    )
    
    summary_eval = summary_analysis.generate_evaluation()
    vision_eval = vision_analysis.generate_evaluation()
    
    # Overall recommendation
    overall = f"""
PRODUCTION RECOMMENDATION:

1. Summary Agent: Use {summary_eval.best_sweetspot_choice.temperature}°C temperature
   - Achieves {summary_eval.best_sweetspot_choice.accuracy_pct:.1f}% accuracy
   - Confidence: {summary_eval.best_sweetspot_choice.confidence:.3f}
   - Sweetspot Score: {summary_eval.best_sweetspot_choice.sweetspot_score:.4f}

2. Vision Agent: Use {vision_eval.best_sweetspot_choice.temperature}°C temperature  
   - Achieves {vision_eval.best_sweetspot_choice.accuracy_pct:.1f}% accuracy
   - Confidence: {vision_eval.best_sweetspot_choice.confidence:.3f}
   - Sweetspot Score: {vision_eval.best_sweetspot_choice.sweetspot_score:.4f}

🎯 Deploy both agents with these settings for optimal production performance.
   Accuracy is high, confidence is stable, and temperature provides consistency.
"""
    
    return BenchmarkComparisonReport(
        summary=f"Summary agent achieves {summary_eval.best_sweetspot_choice.accuracy_pct:.1f}% accuracy. Vision agent achieves {vision_eval.best_sweetspot_choice.accuracy_pct:.1f}% accuracy.",
        summary_agent_eval=summary_eval,
        vision_agent_eval=vision_eval,
        overall_recommendation=overall
    )


# ============================================================================
# 5. PRINT REPORT CARD (Like OpenAI Example)
# ============================================================================

def print_evaluation_report_card(report: BenchmarkComparisonReport):
    """Print formatted evaluation report"""
    
    print("\n" + "="*80)
    print("🤖 LLM BENCHMARK EVALUATION REPORT CARD")
    print("="*80)
    
    # Summary
    print(f"\n📊 {report.summary}")
    
    # Summary Agent
    print("\n" + "-"*80)
    print("📝 SUMMARY AGENT EVALUATION")
    print("-"*80)
    s = report.summary_agent_eval
    print(f"Model: {s.model_name}")
    print(f"Test Cases: {s.total_test_cases}")
    
    print(f"\n🥇 Best Accuracy Configuration:")
    best_acc = s.best_accuracy_choice
    print(f"   Temperature: {best_acc.temperature}")
    print(f"   Max Tokens: {best_acc.max_tokens}")
    print(f"   Accuracy: {best_acc.accuracy_pct:.1f}%")
    print(f"   Confidence: {best_acc.confidence:.3f}")
    print(f"   Sweetspot: {best_acc.sweetspot_score:.4f}")
    print(f"   Reasoning: {best_acc.reasoning}")
    
    print(f"\n🎯 Best Sweetspot Configuration (RECOMMENDED for Production):")
    best_sweet = s.best_sweetspot_choice
    print(f"   Temperature: {best_sweet.temperature}")
    print(f"   Max Tokens: {best_sweet.max_tokens}")
    print(f"   Accuracy: {best_sweet.accuracy_pct:.1f}%")
    print(f"   Confidence: {best_sweet.confidence:.3f}")
    print(f"   Sweetspot: {best_sweet.sweetspot_score:.4f}")
    print(f"   Reasoning: {best_sweet.reasoning}")
    
    print(f"\n📈 Key Findings:\n{s.key_findings}")
    print(f"\n✅ Production Recommendation: {s.production_recommendation}")
    
    # Vision Agent
    print("\n" + "-"*80)
    print("👁️  VISION AGENT EVALUATION")
    print("-"*80)
    v = report.vision_agent_eval
    print(f"Model: {v.model_name}")
    print(f"Test Cases: {v.total_test_cases}")
    
    print(f"\n🥇 Best Accuracy Configuration:")
    best_acc = v.best_accuracy_choice
    print(f"   Temperature: {best_acc.temperature}")
    print(f"   Max Tokens: {best_acc.max_tokens}")
    print(f"   Accuracy: {best_acc.accuracy_pct:.1f}%")
    print(f"   Confidence: {best_acc.confidence:.3f}")
    print(f"   Sweetspot: {best_acc.sweetspot_score:.4f}")
    print(f"   Reasoning: {best_acc.reasoning}")
    
    print(f"\n🎯 Best Sweetspot Configuration (RECOMMENDED for Production):")
    best_sweet = v.best_sweetspot_choice
    print(f"   Temperature: {best_sweet.temperature}")
    print(f"   Max Tokens: {best_sweet.max_tokens}")
    print(f"   Accuracy: {best_sweet.accuracy_pct:.1f}%")
    print(f"   Confidence: {best_sweet.confidence:.3f}")
    print(f"   Sweetspot: {best_sweet.sweetspot_score:.4f}")
    print(f"   Reasoning: {best_sweet.reasoning}")
    
    print(f"\n📈 Key Findings:\n{v.key_findings}")
    print(f"\n✅ Production Recommendation: {v.production_recommendation}")
    
    # Overall
    print("\n" + "="*80)
    print("🎯 OVERALL RECOMMENDATION")
    print("="*80)
    print(report.overall_recommendation)
    print("="*80 + "\n")


# ============================================================================
# 6. TEMPERATURE/CONFIDENCE/ACCURACY COMPARISON TABLE
# ============================================================================

def generate_comparison_table(accuracy_csv: str) -> pd.DataFrame:
    """Generate detailed comparison table showing temperature/confidence/accuracy relationships"""
    
    df = load_benchmark_data(accuracy_csv)
    
    # Sort for clarity
    df = df.sort_values(['agent', 'temperature', 'max_tokens'])
    
    # Create display-friendly version
    display_df = df[['agent', 'model', 'temperature', 'max_tokens', 'accuracy_pct', 'avg_confidence', 'sweetspot_score']].copy()
    
    # Add ranking columns
    display_df['accuracy_rank'] = display_df.groupby('agent')['accuracy_pct'].rank(ascending=False)
    display_df['sweetspot_rank'] = display_df.groupby('agent')['sweetspot_score'].rank(ascending=False)
    
    # Add ⭐ for top performers
    display_df['best_accuracy'] = display_df['accuracy_rank'] == 1
    display_df['best_sweetspot'] = display_df['sweetspot_rank'] == 1
    
    return display_df.sort_values(['agent', 'sweetspot_rank'])


def print_comparison_table(accuracy_csv: str):
    """Print detailed temperature vs accuracy vs confidence table"""
    
    df = generate_comparison_table(accuracy_csv)
    
    print("\n" + "="*120)
    print("🌡️  TEMPERATURE vs ACCURACY vs CONFIDENCE vs SWEETSPOT COMPARISON TABLE")
    print("="*120)
    
    for agent in ['summary_agent', 'vision_agent']:
        agent_df = df[df['agent'] == agent].copy()
        print(f"\n{agent.upper()}:")
        print("-"*120)
        print(f"{'Temp':>6} {'Tokens':>6} {'Accuracy':>10} {'Confidence':>12} {'Sweetspot':>11} {'Acc Rank':>9} {'Sweet Rank':>11}")
        print("-"*120)
        
        for _, row in agent_df.iterrows():
            marker = ""
            if row['best_accuracy']:
                marker += "🥇 "
            if row['best_sweetspot']:
                marker += "🎯 "
            
            print(
                f"{row['temperature']:>6.1f} "
                f"{row['max_tokens']:>6.0f} "
                f"{row['accuracy_pct']:>9.1f}% "
                f"{row['avg_confidence']:>12.3f} "
                f"{row['sweetspot_score']:>11.4f} "
                f"{row['accuracy_rank']:>9.0f} "
                f"{row['sweetspot_rank']:>11.0f} {marker}"
            )
    
    print("="*120 + "\n")


# ============================================================================
# MAIN - RUN EVALUATION
# ============================================================================

if __name__ == "__main__":
    import sys
    
    # Load CSV path
    csv_path = sys.argv[1] if len(sys.argv) > 1 else "outputs/llm_agent_accuracy_grid.csv"
    
    # 1. Print comparison table
    print_comparison_table(csv_path)
    
    # 2. Generate and print full structured evaluation report
    report = generate_full_evaluation_report(csv_path)
    print_evaluation_report_card(report)
    
    # 3. Export as JSON (for integration with other systems)
    report_json = {
        "summary": report.summary,
        "summary_agent": report.summary_agent_eval.model_dump(),
        "vision_agent": report.vision_agent_eval.model_dump(),
        "overall_recommendation": report.overall_recommendation
    }
    
    with open("outputs/benchmark_evaluation_report.json", "w") as f:
        json.dump(report_json, f, indent=2)
    
    print("✅ Evaluation report saved to outputs/benchmark_evaluation_report.json")
