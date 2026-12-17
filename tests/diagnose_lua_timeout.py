#!/usr/bin/env python3
"""
DoE6 KT002 Lua 超時診斷腳本

功能:
1. 測試單個 KT002 Lua 命令執行時間分佈
2. 測試連續 Lua 命令是否會導致狀態污染
3. 測試 4 個 KT002 並行命令的穩定性

用途: 診斷 KT002 Lua 狀態機是否為造成 Run All 失敗的根本原因

執行: python3 tests/diagnose_lua_timeout.py
"""

import os
import sys
import time
import logging
import statistics
from pathlib import Path

# 添加 core 到 path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.services.execution_service import ExecutionService
from core.services.device_discovery_service import DeviceDiscoveryService

# 設置日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s  %(levelname)-8s  %(message)s'
)
logger = logging.getLogger(__name__)

class LuaTimeoutDiagnoser:
    def __init__(self):
        self.execution_service = ExecutionService()
        self.results = {
            'test1_single_cmd': [],
            'test2_continuous': [],
            'test3_parallel': [],
        }
    
    def test_1_single_lua_command(self, num_attempts=100):
        """測試 1: 單個 KT002 Lua 命令執行時間"""
        logger.info("=" * 70)
        logger.info("TEST 1: Single KT002 Lua Command Timing")
        logger.info("=" * 70)
        
        # 連接設備
        controllers = self.execution_service._setup_controllers()
        kt002_b = controllers['KT002_B']
        
        execution_times = []
        failures = 0
        
        for attempt in range(num_attempts):
            try:
                start = time.time()
                # 執行簡單的 Lua 命令 (設置 5V)
                result = kt002_b.set_voltage_result(5.0, timeout=8.0)
                elapsed = time.time() - start
                
                execution_times.append(elapsed)
                
                # 診斷輸出
                if elapsed > 5.0:
                    logger.warning(
                        f"  Attempt {attempt:3d}: {elapsed:.3f}s ⚠️ SLOW "
                        f"(超過 5s 預設超時)"
                    )
                elif elapsed > 3.0:
                    logger.info(
                        f"  Attempt {attempt:3d}: {elapsed:.3f}s 🟡 MODERATE"
                    )
                else:
                    logger.debug(f"  Attempt {attempt:3d}: {elapsed:.3f}s ✅")
                
                time.sleep(0.5)
                
            except Exception as e:
                failures += 1
                logger.error(f"  Attempt {attempt:3d}: FAILED - {e}")
                execution_times.append(None)
        
        # 統計分析
        valid_times = [t for t in execution_times if t is not None]
        
        logger.info("\n--- TEST 1 RESULTS ---")
        logger.info(f"Total attempts: {num_attempts}")
        logger.info(f"Successes: {len(valid_times)}")
        logger.info(f"Failures: {failures}")
        
        if valid_times:
            logger.info(f"Min time: {min(valid_times):.3f}s")
            logger.info(f"Max time: {max(valid_times):.3f}s")
            logger.info(f"Avg time: {statistics.mean(valid_times):.3f}s")
            logger.info(f"Median time: {statistics.median(valid_times):.3f}s")
            if len(valid_times) > 1:
                logger.info(f"Std Dev: {statistics.stdev(valid_times):.3f}s")
            
            # 超時檢查
            slow_count = sum(1 for t in valid_times if t > 5.0)
            if slow_count > 0:
                logger.warning(f"⚠️ {slow_count} 命令超過 5s 預設超時")
            else:
                logger.info("✅ 所有命令都在 5s 以內")
        
        self.results['test1_single_cmd'] = execution_times
        
        # 清理
        kt002_b.close()
        
        return execution_times
    
    def test_2_continuous_commands(self, num_rounds=50):
        """測試 2: 連續 Lua 命令是否導致狀態污染"""
        logger.info("\n" + "=" * 70)
        logger.info("TEST 2: Continuous Lua Commands (State Pollution Check)")
        logger.info("=" * 70)
        
        controllers = self.execution_service._setup_controllers()
        
        failures_by_round = []
        failures_by_device = {name: 0 for name in controllers.keys()}
        
        for round_num in range(num_rounds):
            round_failures = 0
            
            for kt_name, controller in controllers.items():
                try:
                    # 循環設置不同電壓
                    voltage = 5.0 + (round_num % 3) * 1.0  # 5.0V → 6.0V → 7.0V → 5.0V ...
                    result = controller.set_voltage_result(voltage, timeout=8.0)
                    
                except Exception as e:
                    round_failures += 1
                    failures_by_device[kt_name] += 1
                    logger.warning(f"  Round {round_num:2d} {kt_name}: {e}")
            
            if round_failures == 0:
                logger.debug(f"  Round {round_num:2d}: ✅ OK")
            else:
                logger.error(f"  Round {round_num:2d}: ❌ {round_failures} failures")
            
            failures_by_round.append(round_failures)
            time.sleep(1.0)
        
        # 統計分析
        total_failures = sum(failures_by_round)
        
        logger.info("\n--- TEST 2 RESULTS ---")
        logger.info(f"Total rounds: {num_rounds}")
        logger.info(f"Total failures: {total_failures}")
        
        if total_failures == 0:
            logger.info("✅ 連續命令穩定 (無狀態污染跡象)")
        else:
            logger.warning(f"⚠️ 連續命令出現 {total_failures} 次失敗")
            logger.warning("故障分佈 (依設備):")
            for kt_name, failure_count in failures_by_device.items():
                logger.warning(f"  {kt_name}: {failure_count} 次")
            
            # 檢查是否有累積性故障 (後期失敗增加)
            first_half = failures_by_round[:num_rounds//2]
            second_half = failures_by_round[num_rounds//2:]
            
            first_avg = sum(first_half) / len(first_half) if first_half else 0
            second_avg = sum(second_half) / len(second_half) if second_half else 0
            
            if second_avg > first_avg * 1.5:
                logger.error(
                    f"🔴 CRITICAL: 累積性故障檢測到！"
                    f"前半 avg {first_avg:.2f} vs 後半 avg {second_avg:.2f}"
                )
        
        self.results['test2_continuous'] = failures_by_round
        
        # 清理
        for controller in controllers.values():
            controller.close()
        
        return failures_by_round
    
    def test_3_parallel_commands(self, num_rounds=30):
        """測試 3: 4 個 KT002 並行命令的穩定性"""
        logger.info("\n" + "=" * 70)
        logger.info("TEST 3: Parallel Commands (4 KT002 Simultaneously)")
        logger.info("=" * 70)
        
        controllers = self.execution_service._setup_controllers()
        
        failures_by_round = []
        
        for round_num in range(num_rounds):
            round_failures = []
            
            # 並行命令 (記錄每個設備的執行時間)
            execution_times = {}
            
            for kt_name, controller in controllers.items():
                try:
                    start = time.time()
                    voltage = 5.0 + (round_num % 3) * 1.0
                    result = controller.set_voltage_result(voltage, timeout=8.0)
                    elapsed = time.time() - start
                    
                    execution_times[kt_name] = elapsed
                    
                except Exception as e:
                    round_failures.append(kt_name)
                    logger.warning(f"  Round {round_num:2d} {kt_name}: {e}")
            
            if not round_failures:
                # 顯示執行時間分佈
                times_list = list(execution_times.values())
                logger.debug(
                    f"  Round {round_num:2d}: ✅ OK "
                    f"(times: {[f'{t:.2f}s' for t in times_list]})"
                )
            else:
                logger.error(f"  Round {round_num:2d}: ❌ Failed for {round_failures}")
            
            failures_by_round.append(len(round_failures))
            time.sleep(1.0)
        
        # 統計分析
        total_failures = sum(failures_by_round)
        
        logger.info("\n--- TEST 3 RESULTS ---")
        logger.info(f"Total rounds: {num_rounds}")
        logger.info(f"Total failures: {total_failures}")
        
        if total_failures == 0:
            logger.info("✅ 並行命令穩定 (4 個 KT002 無競爭)")
        else:
            logger.warning(f"⚠️ 並行命令出現 {total_failures} 次故障")
            logger.warning("可能原因: USB Hub 電源或時序問題")
        
        self.results['test3_parallel'] = failures_by_round
        
        # 清理
        for controller in controllers.values():
            controller.close()
        
        return failures_by_round
    
    def run_all_tests(self):
        """執行所有診斷測試"""
        logger.info("\n")
        logger.info("╔════════════════════════════════════════════════════════════╗")
        logger.info("║     DoE6 KT002 Lua 超時診斷 - 完整測試套件                 ║")
        logger.info("╚════════════════════════════════════════════════════════════╝")
        
        try:
            # 測試 1: 單個命令
            self.test_1_single_lua_command(num_attempts=100)
            
            # 測試 2: 連續命令
            self.test_2_continuous_commands(num_rounds=50)
            
            # 測試 3: 並行命令
            self.test_3_parallel_commands(num_rounds=30)
            
        except Exception as e:
            logger.error(f"診斷測試失敗: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            # 最終結論
            self.print_conclusions()
    
    def print_conclusions(self):
        """打印診斷結論"""
        logger.info("\n" + "=" * 70)
        logger.info("DIAGNOSTIC CONCLUSIONS")
        logger.info("=" * 70)
        
        # 分析 Test 1
        test1_times = [t for t in self.results['test1_single_cmd'] if t is not None]
        if test1_times:
            slow_count = sum(1 for t in test1_times if t > 5.0)
            if slow_count > 0:
                logger.error(
                    f"🔴 TEST 1 FAILED: {slow_count}/{len(test1_times)} 命令超過 5s 超時"
                )
            else:
                logger.info(f"✅ TEST 1 PASSED: 所有命令在 5s 以內")
        
        # 分析 Test 2
        test2_failures = sum(self.results['test2_continuous'])
        if test2_failures > 0:
            logger.warning(
                f"🟡 TEST 2 WARNING: 連續命令有 {test2_failures} 次失敗"
                f" (狀態污染風險)"
            )
        else:
            logger.info(f"✅ TEST 2 PASSED: 連續命令穩定")
        
        # 分析 Test 3
        test3_failures = sum(self.results['test3_parallel'])
        if test3_failures > 0:
            logger.warning(
                f"🟡 TEST 3 WARNING: 並行命令有 {test3_failures} 次失敗"
                f" (USB 競爭風險)"
            )
        else:
            logger.info(f"✅ TEST 3 PASSED: 並行命令穩定")
        
        # 最終建議
        logger.info("\n--- RECOMMENDATIONS ---")
        
        if test1_times and sum(1 for t in test1_times if t > 5.0) > 0:
            logger.error(
                "建議 1: 增加 KT002 超時時間 (5s → 8s)"
            )
        
        if test2_failures > 0:
            logger.warning(
                "建議 2: 實施 Lua 狀態定期重置"
            )
        
        if test3_failures > 0:
            logger.warning(
                "建議 3: 檢查 USB Hub 電源供應或實施序列化初始化"
            )
        
        if test1_times and sum(1 for t in test1_times if t > 5.0) == 0 and \
           test2_failures == 0 and test3_failures == 0:
            logger.info("✅ 所有測試通過 - KT002 Lua 狀態機正常")
            logger.info("   問題可能在應用層或硬體 (Chroma_1 CH1)")
        
        logger.info("\n" + "=" * 70)

if __name__ == "__main__":
    diagnoser = LuaTimeoutDiagnoser()
    diagnoser.run_all_tests()
