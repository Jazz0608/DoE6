#!/usr/bin/env python3
"""
诊断 A1 (BC12) 单独测试
- 只测试 A1 BC 5V
- 不涉及其他设备
"""

import sys
import time
import logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.services.execution_service import ExecutionService
from core.services.report_exporter import export_csv, export_excel

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s  %(levelname)-8s  %(message)s'
)
log = logging.getLogger(__name__)

def test_a1_bc():
    """只测试 A1 BC 5V"""
    
    # 创建 ExecutionService
    execution_service = ExecutionService()
    
    # 设置端口信息：只有 A1
    ports = [
        ("A1", "BC1.2", 12, "BC12", "KT002_D"),
    ]
    
    # 分配表：A1 使用 BC12 profile
    allocations = {
        "A1": "BC12"
    }
    
    log.info("=" * 60)
    log.info("A1 BC 5V DIAGNOSTIC TEST")
    log.info("=" * 60)
    
    try:
        results = execution_service.execute(
            ports=ports,
            allocation=allocations,
            progress_callback=None
        )
        
        log.info("\n" + "=" * 60)
        log.info("RESULTS")
        log.info("=" * 60)
        
        for row in results:
            status = "✓" if not row.get("error") else "✗"
            log.info(
                f"{status} {row.get('port')} {row.get('pdo_voltage')}V: "
                f"KT002={row.get('kt002_voltage')}, "
                f"Chroma={row.get('chroma_voltage')}, "
                f"Error={row.get('error')}"
            )
        
        pass_count = sum(1 for r in results if not r.get("error"))
        total = len(results)
        log.info(f"\n通过率: {pass_count}/{total}")
        
        # 【新增】產出 CSV 和 Excel 報告
        log.info("\n" + "=" * 60)
        log.info("GENERATING REPORTS")
        log.info("=" * 60)
        
        try:
            csv_path = export_csv(
                results=results,
                scenario_name="A1",
                allocation_name="BC12",
                output_dir="reports"
            )
            log.info(f"✓ CSV 報告: {csv_path.name}")
        except Exception as e:
            log.warning(f"✗ CSV 產出失敗: {e}")
        
        try:
            xlsx_path = export_excel(
                results=results,
                scenario_name="A1",
                allocation_name="BC12",
                output_dir="reports"
            )
            log.info(f"✓ Excel 報告: {xlsx_path.name}")
        except Exception as e:
            log.warning(f"✗ Excel 產出失敗: {e}")
        
    except Exception as e:
        log.error(f"测试失败: {e}", exc_info=True)
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(test_a1_bc())
