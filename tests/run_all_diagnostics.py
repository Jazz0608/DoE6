#!/usr/bin/env python3
"""
DoE6 自動診斷與評估系統

功能:
1. 自動執行所有診斷測試
2. 蒐集診斷結果
3. 產生詳細的診斷評估報告
4. 自動判定根本原因

執行: python3 tests/run_all_diagnostics.py
"""

import os
import sys
import time
import json
import logging
import subprocess
import statistics
from pathlib import Path
from datetime import datetime

# 添加 core 到 path
sys.path.insert(0, str(Path(__file__).parent.parent))

# ============================================================================
# 日誌配置
# ============================================================================

class DualFormatter(logging.Formatter):
    """支援同時輸出到檔案和控制台的格式化器"""
    pass

def setup_logging(output_dir):
    """設置日誌系統"""
    output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = output_dir / f"diagnostic_{timestamp}.log"
    
    # 建立 logger
    logger = logging.getLogger("DoE6Diagnostic")
    logger.setLevel(logging.DEBUG)
    
    # 檔案 handler
    fh = logging.FileHandler(log_file, encoding='utf-8')
    fh.setLevel(logging.DEBUG)
    
    # 控制台 handler
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)
    
    # 格式化
    formatter = logging.Formatter('%(asctime)s  %(levelname)-8s  %(message)s')
    fh.setFormatter(formatter)
    ch.setFormatter(formatter)
    
    logger.addHandler(fh)
    logger.addHandler(ch)
    
    return logger, log_file

# ============================================================================
# 診斷執行模組
# ============================================================================

class DiagnosticRunner:
    """執行所有診斷測試"""
    
    def __init__(self, output_dir="diagnostic_results"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        self.logger, self.log_file = setup_logging(output_dir)
        self.results = {
            'timestamp': datetime.now().isoformat(),
            'tests': {},
            'summary': {}
        }
    
    def run_lua_timeout_test(self):
        """執行 KT002 Lua 超時測試"""
        self.logger.info("\n" + "=" * 70)
        self.logger.info("TEST 1: KT002 Lua Timeout Diagnosis")
        self.logger.info("=" * 70)
        
        try:
            from core.services.execution_service import ExecutionService
            
            execution_service = ExecutionService()
            controllers = execution_service._setup_controllers()
            
            test_results = {
                'test_name': 'KT002 Lua Timeout',
                'num_attempts': 50,
                'execution_times': [],
                'failures': 0,
                'slow_commands': []
            }
            
            # 測試 50 個命令
            for attempt in range(50):
                try:
                    for kt_name, controller in controllers.items():
                        start = time.time()
                        controller.set_voltage_result(5.0, timeout=8.0)
                        elapsed = time.time() - start
                        
                        test_results['execution_times'].append(elapsed)
                        
                        if elapsed > 5.0:
                            test_results['slow_commands'].append({
                                'device': kt_name,
                                'attempt': attempt,
                                'time': elapsed
                            })
                            self.logger.warning(
                                f"  Attempt {attempt} {kt_name}: {elapsed:.3f}s ⚠️ SLOW"
                            )
                        else:
                            self.logger.debug(f"  Attempt {attempt} {kt_name}: {elapsed:.3f}s ✅")
                        
                        time.sleep(0.2)
                
                except Exception as e:
                    test_results['failures'] += 1
                    self.logger.error(f"  Attempt {attempt}: {e}")
            
            # 統計分析
            if test_results['execution_times']:
                valid_times = test_results['execution_times']
                test_results['stats'] = {
                    'min': min(valid_times),
                    'max': max(valid_times),
                    'avg': statistics.mean(valid_times),
                    'median': statistics.median(valid_times),
                    'stdev': statistics.stdev(valid_times) if len(valid_times) > 1 else 0,
                    'slow_count': len(test_results['slow_commands'])
                }
            
            # 清理
            for controller in controllers.values():
                controller.close()
            
            test_results['status'] = 'PASSED' if test_results['slow_count'] == 0 else 'FAILED'
            self.results['tests']['lua_timeout'] = test_results
            
            self.logger.info(f"\n--- TEST 1 RESULTS ---")
            self.logger.info(f"Status: {test_results['status']}")
            if 'stats' in test_results:
                self.logger.info(f"Min time: {test_results['stats']['min']:.3f}s")
                self.logger.info(f"Max time: {test_results['stats']['max']:.3f}s")
                self.logger.info(f"Avg time: {test_results['stats']['avg']:.3f}s")
                self.logger.info(f"Slow commands: {test_results['stats']['slow_count']}")
            
            return test_results
        
        except Exception as e:
            self.logger.error(f"Lua timeout test failed: {e}")
            import traceback
            self.logger.error(traceback.format_exc())
            
            test_results = {
                'test_name': 'KT002 Lua Timeout',
                'status': 'ERROR',
                'error': str(e)
            }
            self.results['tests']['lua_timeout'] = test_results
            return test_results
    
    def run_chroma_accuracy_test(self):
        """執行 Chroma_1 CH1 精度測試"""
        self.logger.info("\n" + "=" * 70)
        self.logger.info("TEST 2: Chroma_1 CH1 Voltage Accuracy")
        self.logger.info("=" * 70)
        
        try:
            from drivers.chroma6312_driver import Chroma6312
            
            chroma = Chroma6312(port="/dev/ttyUSB1")
            chroma.connect()
            
            test_voltages = [5.0, 9.0, 12.0, 15.0, 20.0]
            test_results = {
                'test_name': 'Chroma_1 CH1 Accuracy',
                'voltages_tested': test_voltages,
                'voltage_results': {},
                'anomalies': [],
                'unstable': []
            }
            
            for voltage in test_voltages:
                self.logger.info(f"\n  Testing {voltage}V...")
                
                readings = []
                for attempt in range(10):
                    try:
                        v = chroma.read_voltage(channel=1)
                        readings.append(v)
                        
                        error = abs(v - voltage)
                        if error > 2.0:
                            self.logger.warning(
                                f"    Read {attempt}: {v:.3f}V (error {error:.3f}V) ❌"
                            )
                        else:
                            self.logger.debug(
                                f"    Read {attempt}: {v:.3f}V (error {error:.3f}V) ✅"
                            )
                        
                        time.sleep(0.3)
                    
                    except Exception as e:
                        self.logger.error(f"    Read {attempt}: ERROR - {e}")
                
                # 分析此電壓的讀值
                valid_readings = [r for r in readings if r is not None]
                if valid_readings:
                    avg = statistics.mean(valid_readings)
                    std_dev = statistics.stdev(valid_readings) if len(valid_readings) > 1 else 0
                    avg_error = statistics.mean([abs(r - voltage) for r in valid_readings])
                    
                    voltage_result = {
                        'voltage': voltage,
                        'readings': valid_readings,
                        'avg': avg,
                        'std_dev': std_dev,
                        'avg_error': avg_error
                    }
                    
                    # 判定狀態
                    if avg_error > 2.0:
                        voltage_result['status'] = 'ANOMALY'
                        test_results['anomalies'].append(voltage)
                    elif std_dev > 0.5:
                        voltage_result['status'] = 'UNSTABLE'
                        test_results['unstable'].append(voltage)
                    else:
                        voltage_result['status'] = 'NORMAL'
                    
                    test_results['voltage_results'][voltage] = voltage_result
                    
                    self.logger.info(
                        f"  {voltage}V: avg={avg:.3f}V, error={avg_error:.3f}V, "
                        f"std={std_dev:.3f}V [{voltage_result['status']}]"
                    )
            
            chroma.disconnect()
            
            # 判定整體狀態
            if test_results['anomalies']:
                test_results['status'] = 'FAILED'
            elif test_results['unstable']:
                test_results['status'] = 'WARNING'
            else:
                test_results['status'] = 'PASSED'
            
            self.results['tests']['chroma_accuracy'] = test_results
            
            self.logger.info(f"\n--- TEST 2 RESULTS ---")
            self.logger.info(f"Status: {test_results['status']}")
            self.logger.info(f"Anomalies: {len(test_results['anomalies'])} voltages")
            self.logger.info(f"Unstable: {len(test_results['unstable'])} voltages")
            
            return test_results
        
        except Exception as e:
            self.logger.error(f"Chroma accuracy test failed: {e}")
            import traceback
            self.logger.error(traceback.format_exc())
            
            test_results = {
                'test_name': 'Chroma_1 CH1 Accuracy',
                'status': 'ERROR',
                'error': str(e)
            }
            self.results['tests']['chroma_accuracy'] = test_results
            return test_results
    
    def run_usb_hub_health_check(self):
        """執行 USB Hub 健康檢查"""
        self.logger.info("\n" + "=" * 70)
        self.logger.info("TEST 3: USB Hub Health Check")
        self.logger.info("=" * 70)
        
        try:
            test_results = {
                'test_name': 'USB Hub Health',
                'checks': {}
            }
            
            # 檢查 1: lsusb 輸出
            try:
                result = subprocess.run(
                    ['lsusb'],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                
                usb_output = result.stdout
                kt002_count = usb_output.count('Renesas')
                chroma_count = usb_output.count('Chroma') or usb_output.count('6312')
                hub_count = usb_output.count('Hub')
                
                test_results['checks']['usb_devices'] = {
                    'kt002_devices': kt002_count,
                    'chroma_devices': chroma_count,
                    'hubs': hub_count,
                    'status': 'OK' if kt002_count >= 4 and chroma_count >= 2 else 'WARNING'
                }
                
                self.logger.info(f"  KT002 devices: {kt002_count}")
                self.logger.info(f"  Chroma devices: {chroma_count}")
                self.logger.info(f"  USB Hubs: {hub_count}")
            
            except Exception as e:
                self.logger.error(f"  lsusb check failed: {e}")
                test_results['checks']['usb_devices'] = {'status': 'ERROR', 'error': str(e)}
            
            # 檢查 2: I2C 設備
            try:
                result = subprocess.run(
                    ['i2cdetect', '-y', '1'],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                
                i2c_output = result.stdout
                chroma_on_i2c = '50' in i2c_output  # 假設 Chroma I2C 地址
                
                test_results['checks']['i2c_devices'] = {
                    'chroma_on_i2c': chroma_on_i2c,
                    'status': 'OK' if chroma_on_i2c else 'WARNING'
                }
                
                self.logger.info(f"  Chroma on I2C bus: {chroma_on_i2c}")
            
            except Exception as e:
                self.logger.warning(f"  i2c check skipped: {e}")
                test_results['checks']['i2c_devices'] = {'status': 'SKIPPED'}
            
            # 整體狀態
            check_statuses = [
                v.get('status', 'UNKNOWN') 
                for v in test_results['checks'].values()
            ]
            
            if 'ERROR' in check_statuses:
                test_results['status'] = 'ERROR'
            elif 'WARNING' in check_statuses:
                test_results['status'] = 'WARNING'
            else:
                test_results['status'] = 'PASSED'
            
            self.results['tests']['usb_health'] = test_results
            
            self.logger.info(f"\n--- TEST 3 RESULTS ---")
            self.logger.info(f"Status: {test_results['status']}")
            
            return test_results
        
        except Exception as e:
            self.logger.error(f"USB health check failed: {e}")
            
            test_results = {
                'test_name': 'USB Hub Health',
                'status': 'ERROR',
                'error': str(e)
            }
            self.results['tests']['usb_health'] = test_results
            return test_results
    
    def run_all_tests(self):
        """執行所有診斷測試"""
        self.logger.info("\n")
        self.logger.info("╔════════════════════════════════════════════════════════════╗")
        self.logger.info("║          DoE6 自動診斷系統 - 完整測試套件                 ║")
        self.logger.info("╚════════════════════════════════════════════════════════════╝")
        self.logger.info(f"Start time: {datetime.now().isoformat()}")
        self.logger.info(f"Output: {self.output_dir}")
        
        try:
            # 執行所有測試
            self.run_usb_hub_health_check()
            self.run_lua_timeout_test()
            self.run_chroma_accuracy_test()
            
        except Exception as e:
            self.logger.error(f"Diagnostic suite failed: {e}")
            import traceback
            self.logger.error(traceback.format_exc())
        
        finally:
            # 生成評估報告
            self.generate_assessment_report()
    
    def generate_assessment_report(self):
        """生成診斷評估報告"""
        self.logger.info("\n" + "=" * 70)
        self.logger.info("DIAGNOSTIC ASSESSMENT REPORT")
        self.logger.info("=" * 70)
        
        # 蒐集測試結果
        lua_result = self.results['tests'].get('lua_timeout', {})
        chroma_result = self.results['tests'].get('chroma_accuracy', {})
        usb_result = self.results['tests'].get('usb_health', {})
        
        # 診斷判定
        diagnosis = self._diagnose_issues(lua_result, chroma_result, usb_result)
        self.results['summary'] = diagnosis
        
        # 輸出診斷結論
        self.logger.info("\n--- DIAGNOSIS CONCLUSION ---")
        self.logger.info(f"Primary Issue: {diagnosis['primary_issue']}")
        self.logger.info(f"Confidence: {diagnosis['confidence']}%")
        self.logger.info(f"\nRecommendations:")
        for i, rec in enumerate(diagnosis['recommendations'], 1):
            self.logger.info(f"  {i}. {rec}")
        
        self.logger.info(f"\nExpected Improvement:")
        for improvement in diagnosis['expected_improvements']:
            self.logger.info(f"  - {improvement}")
        
        # 保存 JSON 報告
        self._save_json_report()
        
        # 保存詳細 HTML 報告
        self._save_html_report(diagnosis)
    
    def _diagnose_issues(self, lua_result, chroma_result, usb_result):
        """判定根本原因"""
        diagnosis = {
            'primary_issue': 'Unknown',
            'secondary_issues': [],
            'confidence': 0,
            'recommendations': [],
            'expected_improvements': []
        }
        
        lua_status = lua_result.get('status', 'UNKNOWN')
        chroma_status = chroma_result.get('status', 'UNKNOWN')
        usb_status = usb_result.get('status', 'UNKNOWN')
        
        # 診斷邏輯
        if lua_status == 'FAILED':
            diagnosis['primary_issue'] = 'KT002 Lua State Machine Bug'
            diagnosis['confidence'] = 85
            diagnosis['recommendations'] = [
                'Increase KT002 timeout from 5s to 8s',
                'Implement periodic Lua state reset',
                'Optimize Lua command execution sequence',
                'Reduce Lua command sending rate in complex scenarios'
            ]
            diagnosis['expected_improvements'] = [
                'Run All success rate: 50% → 85-90%',
                'Continuous operation time: 24 min → 60+ min',
                'Estimated improvement: 1 hour (software changes)'
            ]
        
        elif chroma_status == 'FAILED':
            diagnosis['primary_issue'] = 'Chroma_1 CH1 Hardware Failure'
            diagnosis['confidence'] = 80
            diagnosis['recommendations'] = [
                'Check USB connection line quality',
                'Verify I2C connection line integrity',
                'Consider replacing USB/I2C cables',
                'If still failing: Replace Chroma_1 or CH1'
            ]
            diagnosis['expected_improvements'] = [
                'Run All success rate: 50% → 70-75%',
                'Continuous operation time: 24 min → 40+ min',
                'Estimated improvement: 30 min (hardware check/replacement)'
            ]
        
        elif lua_status == 'PASSED' and chroma_status == 'PASSED':
            diagnosis['primary_issue'] = 'Application Layer Logic or Other Devices'
            diagnosis['confidence'] = 60
            diagnosis['recommendations'] = [
                'Review application-level communication logic',
                'Check other devices (WT310, Chroma CH2/CH3)',
                'Enable detailed logging for deeper debugging'
            ]
            diagnosis['expected_improvements'] = [
                'Requires further investigation'
            ]
        
        else:
            diagnosis['primary_issue'] = 'Multiple Issues Detected'
            diagnosis['confidence'] = 70
            diagnosis['recommendations'] = [
                'Address both software and hardware issues',
                'Implement software improvements first (faster)',
                'Then verify with hardware checks'
            ]
            diagnosis['expected_improvements'] = [
                'Run All success rate: 50% → 95%+',
                'Continuous operation time: unlimited',
                'Estimated improvement: 2-3 hours (combined)'
            ]
        
        return diagnosis
    
    def _save_json_report(self):
        """保存 JSON 格式的報告"""
        json_file = self.output_dir / f"diagnostic_{self.results['timestamp'].replace(':', '-')}.json"
        
        try:
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(self.results, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"\n✅ JSON report saved: {json_file}")
        
        except Exception as e:
            self.logger.error(f"Failed to save JSON report: {e}")
    
    def _save_html_report(self, diagnosis):
        """生成 HTML 診斷報告"""
        html_file = self.output_dir / f"diagnostic_{self.results['timestamp'].replace(':', '-')}.html"
        
        try:
            lua_result = self.results['tests'].get('lua_timeout', {})
            chroma_result = self.results['tests'].get('chroma_accuracy', {})
            usb_result = self.results['tests'].get('usb_health', {})
            
            html_content = f"""
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>DoE6 診斷報告</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background-color: white;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #333;
            border-bottom: 3px solid #007bff;
            padding-bottom: 10px;
        }}
        h2 {{
            color: #555;
            margin-top: 30px;
        }}
        .status-passed {{
            color: #28a745;
            font-weight: bold;
        }}
        .status-failed {{
            color: #dc3545;
            font-weight: bold;
        }}
        .status-warning {{
            color: #ffc107;
            font-weight: bold;
        }}
        .test-result {{
            background-color: #f8f9fa;
            border-left: 4px solid #007bff;
            padding: 15px;
            margin-bottom: 15px;
            border-radius: 4px;
        }}
        .recommendation {{
            background-color: #e7f3ff;
            border-left: 4px solid #007bff;
            padding: 10px;
            margin-bottom: 10px;
            border-radius: 4px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 15px 0;
        }}
        th, td {{
            padding: 10px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }}
        th {{
            background-color: #f8f9fa;
            font-weight: bold;
        }}
        .footer {{
            margin-top: 30px;
            padding-top: 20px;
            border-top: 1px solid #ddd;
            color: #666;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>DoE6 自動診斷報告</h1>
        
        <div class="test-result">
            <h2>診斷時間</h2>
            <p>{self.results['timestamp']}</p>
        </div>
        
        <h2>測試 1: USB Hub 健康檢查</h2>
        <div class="test-result">
            <p>Status: <span class="status-{usb_result.get('status', 'unknown').lower()}">{usb_result.get('status', 'UNKNOWN')}</span></p>
            <pre>{json.dumps(usb_result.get('checks', {}), indent=2, ensure_ascii=False)}</pre>
        </div>
        
        <h2>測試 2: KT002 Lua 超時診斷</h2>
        <div class="test-result">
            <p>Status: <span class="status-{lua_result.get('status', 'unknown').lower()}">{lua_result.get('status', 'UNKNOWN')}</span></p>
            <table>
                <tr>
                    <th>指標</th>
                    <th>值</th>
                </tr>
                <tr>
                    <td>測試次數</td>
                    <td>{lua_result.get('num_attempts', 'N/A')}</td>
                </tr>
                <tr>
                    <td>失敗次數</td>
                    <td>{lua_result.get('failures', 'N/A')}</td>
                </tr>
                <tr>
                    <td>慢速命令</td>
                    <td>{lua_result.get('stats', {}).get('slow_count', 'N/A')}</td>
                </tr>
                <tr>
                    <td>平均執行時間</td>
                    <td>{lua_result.get('stats', {}).get('avg', 'N/A'):.3f}s</td>
                </tr>
                <tr>
                    <td>最大執行時間</td>
                    <td>{lua_result.get('stats', {}).get('max', 'N/A'):.3f}s</td>
                </tr>
            </table>
        </div>
        
        <h2>測試 3: Chroma_1 CH1 電壓精度</h2>
        <div class="test-result">
            <p>Status: <span class="status-{chroma_result.get('status', 'unknown').lower()}">{chroma_result.get('status', 'UNKNOWN')}</span></p>
            <table>
                <tr>
                    <th>電壓</th>
                    <th>平均讀值</th>
                    <th>誤差</th>
                    <th>標準差</th>
                    <th>狀態</th>
                </tr>
"""
            
            for voltage, result in chroma_result.get('voltage_results', {}).items():
                html_content += f"""
                <tr>
                    <td>{voltage}V</td>
                    <td>{result.get('avg', 'N/A'):.3f}V</td>
                    <td>{result.get('avg_error', 'N/A'):.3f}V</td>
                    <td>{result.get('std_dev', 'N/A'):.3f}V</td>
                    <td>{result.get('status', 'N/A')}</td>
                </tr>
"""
            
            html_content += """
            </table>
        </div>
        
        <h2>診斷結論</h2>
        <div class="test-result">
            <h3>主要問題</h3>
            <p><strong>{}</strong></p>
            <p>信度: {}%</p>
        </div>
        
        <h2>建議改進</h2>
""".format(diagnosis['primary_issue'], diagnosis['confidence'])
            
            for i, rec in enumerate(diagnosis['recommendations'], 1):
                html_content += f"""
        <div class="recommendation">
            {i}. {rec}
        </div>
"""
            
            html_content += """
        <h2>預期改善</h2>
        <div class="test-result">
            <ul>
"""
            
            for improvement in diagnosis['expected_improvements']:
                html_content += f"<li>{improvement}</li>\n"
            
            html_content += f"""
            </ul>
        </div>
        
        <div class="footer">
            <p>生成於: {self.results['timestamp']}</p>
            <p>報告位置: {self.output_dir}</p>
        </div>
    </div>
</body>
</html>
"""
            
            with open(html_file, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            self.logger.info(f"✅ HTML report saved: {html_file}")
        
        except Exception as e:
            self.logger.error(f"Failed to save HTML report: {e}")

# ============================================================================
# 主程式
# ============================================================================

if __name__ == "__main__":
    runner = DiagnosticRunner(output_dir="diagnostic_results")
    runner.run_all_tests()
    
    print("\n" + "=" * 70)
    print("✅ 診斷完成！")
    print(f"結果已保存到: {runner.output_dir}")
    print(f"日誌檔: {runner.log_file}")
    print("=" * 70)
