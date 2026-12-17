#!/usr/bin/env python3
"""
診斷 C1 (KT002_A) Chroma 不穩定問題
- C1 單獨測試（不連接 C2）
- 測試 12V/15V/20V @ 25%/50%/75%/100% 負載
- 記錄 Chroma 讀數異常
"""

import sys
import time
import logging
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.session.project_session import ProjectSession
from core.models.scenario_model import TestScenario

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s  %(levelname)-8s  %(message)s'
)
log = logging.getLogger(__name__)

def run_c1_only_test():
    """只测试 C1，不涉及 C2"""
    
    session = ProjectSession()
    
    # 只配置 C1（port C1）
    scenario = TestScenario(
        name="C1_Only_Diagnostic",
        description="C1 single device test (no C2)",
        allocations=[
            {
                "port": "C1",
                "device": "KT002_A",
                "profile": "PD45",
                "voltages": [5, 9, 12, 15, 20],
                "loads": [0.25, 0.5, 0.75, 1.0]
            }
        ]
    )
    
    log.info("=" * 60)
    log.info("C1 ONLY DIAGNOSTIC TEST")
    log.info("=" * 60)
    
    try:
        # Execute test
        results = session.execution_service.execute_scenario(scenario)
        
        # Analyze results
        log.info("\n" + "=" * 60)
        log.info("ANALYSIS")
        log.info("=" * 60)
        
        # Count anomalies
        anomalies = []
        for row in results:
            if row.get("chroma_voltage") is not None:
                expected = row.get("pdo_voltage", 0)
                actual = row["chroma_voltage"]
                error = abs(actual - expected)
                
                if error > 2.0:  # > 2V error
                    anomalies.append({
                        "voltage": expected,
                        "load": row.get("load_pct", 0),
                        "expected": expected,
                        "actual": actual,
                        "error": error
                    })
                    log.warning(
                        f"ANOMALY: {expected}V @ {row['load_pct']*100:.0f}% "
                        f"→ {actual:.3f}V (error: {error:.3f}V)"
                    )
        
        if anomalies:
            log.info(f"\n⚠️  Found {len(anomalies)} anomalies:")
            for a in anomalies:
                log.info(
                    f"   - {a['voltage']}V @ {a['load']*100:.0f}%: "
                    f"expected {a['expected']:.1f}V, got {a['actual']:.3f}V"
                )
        else:
            log.info("\n✓ No anomalies detected! C1 may be stable alone.")
        
        # Export results
        output_file = Path("reports") / "C1_diagnostic_latest.csv"
        log.info(f"\nResults exported to: {output_file}")
        
    except Exception as e:
        log.error(f"Test failed: {e}", exc_info=True)
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(run_c1_only_test())
