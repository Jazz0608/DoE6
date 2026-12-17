#!/usr/bin/env python3
"""
DoE6 Chroma_1 CH1 電壓讀值診斷腳本

功能:
1. 在各個 PDO 電壓下測試 Chroma_1 CH1 讀值準確度
2. 檢查讀值的穩定性 (標準差)
3. 檢查高/低負載時的讀值是否異常

用途: 診斷 Chroma_1 CH1 是否為造成異常讀值的根本原因

執行: python3 tests/diagnose_chroma_ch1.py
"""

import os
import sys
import time
import logging
import statistics
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.repository.power_profile_repository import PowerProfileRepository
from drivers.chroma6312_driver import Chroma6312
from drivers.kt002_driver import KT002USB

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s  %(levelname)-8s  %(message)s'
)
logger = logging.getLogger(__name__)

class ChromaCH1Diagnoser:
    def __init__(self):
        self.chroma1 = None
        self.results = {}
    
    def setup(self):
        """初始化 Chroma_1"""
        try:
            # 連接 Chroma_1 (ttyUSB1)
            self.chroma1 = Chroma6312(port="/dev/ttyUSB1")
            self.chroma1.connect()
            logger.info("✅ Chroma_1 連接成功")
        except Exception as e:
            logger.error(f"❌ Chroma_1 連接失敗: {e}")
            raise
    
    def test_voltage_accuracy(self, voltage, num_readings=20):
        """
        測試在特定電壓下的讀值準確度
        
        Args:
            voltage: 目標電壓 (5, 9, 12, 15, 20)
            num_readings: 讀值次數
        
        Returns:
            (readings_list, avg, std_dev, error)
        """
        logger.info(f"\n--- Testing {voltage}V ---")
        
        # 設置 KT002_A 到目標 PDO 電壓
        # (實際測試時需要通過 KT002_A 設置)
        # 這裡假設已通過 PDO 協商達到該電壓
        
        readings = []
        errors = []
        
        for attempt in range(num_readings):
            try:
                # 讀取 CH1 電壓
                v = self.chroma1.read_voltage(channel=1)
                readings.append(v)
                
                error = abs(v - voltage)
                errors.append(error)
                
                # 診斷輸出
                if error > 2.0:
                    logger.warning(
                        f"  Read {attempt:2d}: {v:.3f}V "
                        f"(error {error:.3f}V) ❌ ANOMALY"
                    )
                elif error > 1.0:
                    logger.info(
                        f"  Read {attempt:2d}: {v:.3f}V "
                        f"(error {error:.3f}V) 🟡"
                    )
                else:
                    logger.debug(
                        f"  Read {attempt:2d}: {v:.3f}V "
                        f"(error {error:.3f}V) ✅"
                    )
                
                time.sleep(0.3)
                
            except Exception as e:
                logger.error(f"  Read {attempt:2d}: ERROR - {e}")
                readings.append(None)
                errors.append(None)
        
        # 統計分析
        valid_readings = [r for r in readings if r is not None]
        valid_errors = [e for e in errors if e is not None]
        
        if valid_readings:
            avg = statistics.mean(valid_readings)
            if len(valid_readings) > 1:
                std_dev = statistics.stdev(valid_readings)
            else:
                std_dev = 0
            avg_error = statistics.mean(valid_errors)
            
            logger.info(f"  Average: {avg:.3f}V (expected {voltage}V)")
            logger.info(f"  Std Dev: {std_dev:.3f}V")
            logger.info(f"  Avg Error: {avg_error:.3f}V")
            
            # 評估
            if avg_error > 2.0:
                logger.error(f"  ❌ FAIL: 誤差 > 2.0V (不精確)")
            elif std_dev > 0.5:
                logger.warning(f"  🟡 WARNING: 標準差 > 0.5V (不穩定)")
            else:
                logger.info(f"  ✅ PASS: 精確且穩定")
            
            return valid_readings, avg, std_dev, avg_error
        else:
            logger.error(f"  ❌ All reads failed for {voltage}V")
            return [], None, None, None
    
    def test_load_variation(self, voltage, load_percentages=[25, 50, 75, 100]):
        """
        測試在同一電壓不同負載下的讀值穩定性
        """
        logger.info(f"\n=== Testing Load Variation at {voltage}V ===")
        
        results = {}
        
        for load_pct in load_percentages:
            logger.info(f"\n  Load {load_pct}%:")
            
            # 設置負載 (通過 Chroma CH2/CH3)
            # 這裡假設已通過應用層邏輯設置
            
            # 讀取 CH1 (C1 PD 埠)
            readings, avg, std_dev, avg_error = self.test_voltage_accuracy(
                voltage=voltage,
                num_readings=10
            )
            
            results[load_pct] = {
                'readings': readings,
                'avg': avg,
                'std_dev': std_dev,
                'error': avg_error
            }
        
        return results
    
    def run_full_test(self):
        """執行完整的 Chroma_1 CH1 診斷"""
        logger.info("\n")
        logger.info("╔════════════════════════════════════════════════════════════╗")
        logger.info("║     DoE6 Chroma_1 CH1 診斷 - 電壓讀值準確度檢查           ║")
        logger.info("╚════════════════════════════════════════════════════════════╝")
        
        try:
            self.setup()
            
            # 測試各個 PDO 電壓的準確度
            test_voltages = [5.0, 9.0, 12.0, 15.0, 20.0]
            
            logger.info("\n" + "=" * 70)
            logger.info("TEST 1: Voltage Accuracy Across PDO Levels")
            logger.info("=" * 70)
            
            for voltage in test_voltages:
                readings, avg, std_dev, avg_error = self.test_voltage_accuracy(
                    voltage=voltage,
                    num_readings=20
                )
                
                self.results[voltage] = {
                    'readings': readings,
                    'avg': avg,
                    'std_dev': std_dev,
                    'error': avg_error
                }
            
            # 打印總結
            self.print_conclusions()
            
        except Exception as e:
            logger.error(f"診斷失敗: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            if self.chroma1:
                self.chroma1.disconnect()
                logger.info("Chroma_1 已斷開連接")
    
    def print_conclusions(self):
        """打印診斷結論"""
        logger.info("\n" + "=" * 70)
        logger.info("DIAGNOSTIC CONCLUSIONS")
        logger.info("=" * 70)
        
        # 統計故障
        total_failures = 0
        anomalies = 0
        unstable = 0
        
        for voltage, result in self.results.items():
            if result['avg'] is None:
                total_failures += 1
            elif result['error'] > 2.0:
                anomalies += 1
            elif result['std_dev'] > 0.5:
                unstable += 1
        
        logger.info(f"\n結果統計:")
        logger.info(f"  測試電壓: {len(self.results)}")
        logger.info(f"  完全失敗: {total_failures}")
        logger.info(f"  異常讀值 (error > 2.0V): {anomalies}")
        logger.info(f"  不穩定 (std > 0.5V): {unstable}")
        
        # 評估
        if total_failures == len(self.results):
            logger.error(
                "🔴 CRITICAL: Chroma_1 CH1 完全故障"
                "建議: 更換 Chroma_1 或 CH1 連接線"
            )
        elif anomalies > 0:
            logger.error(
                f"🔴 ERROR: {anomalies} 個電壓有異常讀值"
                "建議: 檢查 I2C 連接、硬體或軟體邏輯"
            )
        elif unstable > 0:
            logger.warning(
                f"🟡 WARNING: {unstable} 個電壓不穩定"
                "建議: 添加讀值穩定化延遲"
            )
        else:
            logger.info(
                "✅ PASSED: Chroma_1 CH1 讀值準確且穩定"
                "問題可能在其他設備或應用層"
            )
        
        # 詳細建議
        logger.info("\n--- RECOMMENDATIONS ---")
        
        # 高電壓問題
        high_voltage_issues = [
            (v, r) for v, r in self.results.items() 
            if v >= 12.0 and r['error'] is not None and r['error'] > 2.0
        ]
        
        if high_voltage_issues:
            logger.warning(
                f"高電壓 (≥12V) 有 {len(high_voltage_issues)} 個異常:"
            )
            for voltage, result in high_voltage_issues:
                logger.warning(
                    f"  {voltage}V: error {result['error']:.3f}V, "
                    f"std {result['std_dev']:.3f}V"
                )
            logger.warning("可能原因: I2C 通訊在高電流下不穩定或 ADC 軟體補償不足")
        
        logger.info("\n" + "=" * 70)

if __name__ == "__main__":
    diagnoser = ChromaCH1Diagnoser()
    diagnoser.run_full_test()
