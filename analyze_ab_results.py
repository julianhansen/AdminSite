#!/usr/bin/env python3
"""
A/B Test Results Analyzer for ClaudeQueue
Analyzes and compares performance metrics between test variants
"""

import json
import argparse
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import statistics
from tabulate import tabulate

# Add project to path
sys.path.append(str(Path(__file__).parent))

from core.ab_testing import ABTestManager
from core.ab_metrics import metrics_aggregator

class ABResultsAnalyzer:
    """Analyzes A/B test results and determines winner"""

    def __init__(self, test_id: str):
        self.test_id = test_id
        self.ab_manager = ABTestManager()
        self.results = self.ab_manager.get_results(test_id)

    def analyze(self) -> Dict:
        """Perform comprehensive analysis of test results"""

        analysis = {
            'test_id': self.test_id,
            'test_name': self.results['test_name'],
            'variants': self.results['variants'],
            'variant_performance': {},
            'winner': None,
            'confidence': None,
            'recommendations': []
        }

        variant_stats = self.results.get('variant_stats', {})

        if not variant_stats:
            analysis['recommendations'].append("No results available yet. Tasks may still be running.")
            return analysis

        # Analyze each variant
        for variant, stats in variant_stats.items():
            perf = self._analyze_variant_performance(variant, stats)
            analysis['variant_performance'][variant] = perf

        # Determine winner
        winner, confidence = self._determine_winner(analysis['variant_performance'])
        analysis['winner'] = winner
        analysis['confidence'] = confidence

        # Generate recommendations
        analysis['recommendations'] = self._generate_recommendations(
            analysis['variant_performance'],
            winner,
            confidence
        )

        return analysis

    def _analyze_variant_performance(self, variant: str, stats: Dict) -> Dict:
        """Analyze performance of a single variant"""

        performance = {
            'variant': variant,
            'total_runs': stats.get('total_runs', 0),
            'success_rate': stats.get('success_rate', 0),
            'avg_duration': stats.get('avg_duration', 0),
            'metrics': {}
        }

        # Process aggregated metrics
        metrics = stats.get('metrics', {})
        for metric_name, metric_data in metrics.items():
            if isinstance(metric_data, dict):
                performance['metrics'][metric_name] = {
                    'average': metric_data.get('avg', 0),
                    'min': metric_data.get('min', 0),
                    'max': metric_data.get('max', 0)
                }

        # Calculate performance score (weighted combination of factors)
        score = self._calculate_performance_score(performance)
        performance['score'] = score

        return performance

    def _calculate_performance_score(self, performance: Dict) -> float:
        """Calculate overall performance score for a variant"""

        # Weights for different metrics (higher is better)
        weights = {
            'success_rate': 30,
            'speed': 20,  # Inverse of duration
            'death_spiral_prevention': 15,
            'auto_recovery': 10,
            'discovery_effectiveness': 15,
            'minimal_intervention': 10
        }

        score = 0

        # Success rate component
        score += performance['success_rate'] * weights['success_rate']

        # Speed component (inverse of duration, normalized)
        if performance['avg_duration'] > 0:
            # Normalize to 0-1 range (assuming max reasonable duration is 300 seconds)
            speed_score = max(0, 1 - (performance['avg_duration'] / 300))
            score += speed_score * weights['speed']

        # Death spiral prevention
        metrics = performance.get('metrics', {})
        if 'death_spirals_detected' in metrics:
            # Lower is better, so inverse
            spirals = metrics['death_spirals_detected'].get('average', 0)
            spiral_score = max(0, 1 - (spirals / 5))  # Assuming 5 is very bad
            score += spiral_score * weights['death_spiral_prevention']

        # Auto-recovery effectiveness
        if 'auto_fixes_successful' in metrics:
            fixes = metrics['auto_fixes_successful'].get('average', 0)
            fix_score = min(1, fixes / 3)  # Normalize to max of 3 fixes
            score += fix_score * weights['auto_recovery']

        # Discovery effectiveness
        if 'discovery_hits' in metrics:
            discoveries = metrics['discovery_hits'].get('average', 0)
            discovery_score = min(1, discoveries / 2)  # Normalize to max of 2 discoveries
            score += discovery_score * weights['discovery_effectiveness']

        # Minimal intervention (lower is better)
        if 'manual_interventions' in metrics:
            interventions = metrics['manual_interventions'].get('average', 0)
            intervention_score = max(0, 1 - (interventions / 3))  # Assuming 3 is very bad
            score += intervention_score * weights['minimal_intervention']

        return score

    def _determine_winner(self, variant_performance: Dict) -> Tuple[Optional[str], float]:
        """Determine the winning variant and confidence level"""

        if not variant_performance:
            return None, 0.0

        # Sort variants by score
        sorted_variants = sorted(
            variant_performance.items(),
            key=lambda x: x[1]['score'],
            reverse=True
        )

        if len(sorted_variants) < 2:
            return sorted_variants[0][0] if sorted_variants else None, 0.0

        winner = sorted_variants[0][0]
        winner_score = sorted_variants[0][1]['score']
        runner_up_score = sorted_variants[1][1]['score']

        # Calculate confidence based on score difference
        if winner_score == 0:
            confidence = 0.0
        else:
            score_diff = winner_score - runner_up_score
            confidence = min(1.0, score_diff / winner_score)

        # Adjust confidence based on sample size
        winner_runs = sorted_variants[0][1].get('total_runs', 0)
        if winner_runs < 3:
            confidence *= 0.5  # Low confidence with few runs
        elif winner_runs < 10:
            confidence *= 0.8  # Moderate confidence

        return winner, confidence

    def _generate_recommendations(self, variant_performance: Dict, winner: Optional[str], confidence: float) -> List[str]:
        """Generate actionable recommendations based on analysis"""

        recommendations = []

        if not winner:
            recommendations.append("Insufficient data to determine a winner. Run more test iterations.")
            return recommendations

        # Confidence-based recommendations
        if confidence < 0.3:
            recommendations.append(f"Low confidence ({confidence:.1%}). Results are inconclusive. Consider running more iterations.")
        elif confidence < 0.7:
            recommendations.append(f"Moderate confidence ({confidence:.1%}). Variant {winner} shows promise but more testing recommended.")
        else:
            recommendations.append(f"High confidence ({confidence:.1%}). Variant {winner} is the clear winner.")

        # Performance-specific recommendations
        winner_perf = variant_performance[winner]

        if winner_perf['success_rate'] < 0.7:
            recommendations.append(f"Success rate is low ({winner_perf['success_rate']:.1%}). Both variants may need improvement.")

        if winner_perf.get('metrics', {}).get('death_spirals_detected', {}).get('average', 0) > 1:
            recommendations.append("Death spirals still occurring. Consider enhancing death spiral prevention.")

        if winner_perf.get('metrics', {}).get('manual_interventions', {}).get('average', 0) > 1:
            recommendations.append("Manual interventions still needed. Focus on increasing automation.")

        if winner_perf.get('metrics', {}).get('discovery_hits', {}).get('average', 0) < 0.5:
            recommendations.append("Low discovery rate. Consider improving discovery protocol.")

        # Variant-specific insights
        if winner in self.results['variants']:
            variant_config = self.results['variants'][winner]
            if 'focus' in variant_config:
                focus_areas = variant_config['focus']
                recommendations.append(f"Winning approach focuses on: {', '.join(focus_areas)}")

        return recommendations

    def print_report(self):
        """Print a formatted analysis report"""

        analysis = self.analyze()

        print("\n" + "=" * 80)
        print(f"A/B TEST RESULTS ANALYSIS")
        print(f"Test: {analysis['test_name']}")
        print(f"ID: {analysis['test_id']}")
        print("=" * 80)

        # Variant comparison table
        if analysis['variant_performance']:
            table_data = []
            headers = ['Variant', 'Runs', 'Success Rate', 'Avg Duration', 'Score', 'Status']

            for variant, perf in analysis['variant_performance'].items():
                status = "🏆 WINNER" if variant == analysis['winner'] else ""
                table_data.append([
                    variant,
                    perf['total_runs'],
                    f"{perf['success_rate']:.1%}",
                    f"{perf['avg_duration']:.1f}s" if perf['avg_duration'] else "N/A",
                    f"{perf['score']:.1f}",
                    status
                ])

            print("\n📊 VARIANT COMPARISON:")
            print(tabulate(table_data, headers=headers, tablefmt='grid'))

        # Detailed metrics
        print("\n📈 DETAILED METRICS:")
        for variant, perf in analysis['variant_performance'].items():
            print(f"\n  Variant {variant}:")
            metrics = perf.get('metrics', {})
            if metrics:
                metric_table = []
                for metric_name, values in metrics.items():
                    if isinstance(values, dict):
                        metric_table.append([
                            metric_name.replace('_', ' ').title(),
                            f"{values.get('average', 0):.2f}",
                            f"{values.get('min', 0):.0f}",
                            f"{values.get('max', 0):.0f}"
                        ])

                if metric_table:
                    print(tabulate(
                        metric_table,
                        headers=['Metric', 'Average', 'Min', 'Max'],
                        tablefmt='simple',
                        numalign='right'
                    ))
            else:
                print("    No detailed metrics available")

        # Winner and recommendations
        print("\n🎯 RESULTS:")
        if analysis['winner']:
            print(f"  Winner: Variant {analysis['winner']}")
            print(f"  Confidence: {analysis['confidence']:.1%}")
        else:
            print("  Winner: Undetermined")

        print("\n💡 RECOMMENDATIONS:")
        for rec in analysis['recommendations']:
            print(f"  • {rec}")

        # Variant descriptions
        print("\n📝 VARIANT DESCRIPTIONS:")
        for variant_name, variant_config in analysis['variants'].items():
            print(f"\n  Variant {variant_name}: {variant_config.get('name', 'Unnamed')}")
            if 'expansion' in variant_config:
                # Print first 100 chars of expansion
                expansion = variant_config['expansion'][:100] + "..." if len(variant_config['expansion']) > 100 else variant_config['expansion']
                print(f"    Expansion: {expansion}")
            if 'focus' in variant_config:
                print(f"    Focus: {', '.join(variant_config['focus'])}")

        print("\n" + "=" * 80)

    def export_json(self, output_file: Optional[Path] = None) -> Path:
        """Export analysis results to JSON"""

        analysis = self.analyze()

        if output_file is None:
            output_file = Path(f"ab-analysis-{self.test_id}.json")

        with open(output_file, 'w') as f:
            json.dump(analysis, f, indent=2)

        print(f"\n💾 Analysis exported to: {output_file}")
        return output_file


def main():
    parser = argparse.ArgumentParser(description='Analyze A/B test results')

    parser.add_argument(
        'test_id',
        help='Test ID to analyze'
    )

    parser.add_argument(
        '--export',
        help='Export results to JSON file',
        action='store_true'
    )

    parser.add_argument(
        '--output',
        help='Output file for JSON export',
        default=None
    )

    args = parser.parse_args()

    try:
        # Create analyzer
        analyzer = ABResultsAnalyzer(args.test_id)

        # Print report
        analyzer.print_report()

        # Export if requested
        if args.export:
            output_file = Path(args.output) if args.output else None
            analyzer.export_json(output_file)

    except Exception as e:
        print(f"❌ Error analyzing test {args.test_id}: {str(e)}")
        return 1

    return 0


if __name__ == "__main__":
    # Handle missing tabulate module
    try:
        from tabulate import tabulate
    except ImportError:
        print("Installing required module: tabulate")
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "tabulate"])
        from tabulate import tabulate

    sys.exit(main())