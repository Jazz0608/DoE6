# Git 損壞修復與重新上傳指南

## 🔴 問題確認

```
錯誤: 物件檔案 .git/objects/61/5e6dde035691ff4d18e768945edcd8eb7da7dd 為空
致命錯誤: bad object HEAD
```

**原因**: Git 物件檔案損壞，無法執行任何 Git 操作

**嚴重程度**: 🔴 高 (需要修復)

---

## 🔧 修復方案

### 方案 A: 簡單修復 (推薦)

如果你有最近的備份或可以接受丟失最近的修改：

#### STEP 1: 移除損壞的 Git 目錄
```bash
cd /home/pi/Documents/github/DoE6
rm -rf .git
```

#### STEP 2: 重新初始化 Git 倉庫
```bash
git init
git add .
git commit -m "Initial commit - restored after corruption"
```

#### STEP 3: 連接遠程倉庫
```bash
# 查看原始遠程倉庫 URL (如果有)
git remote add origin <REPO_URL>
# 例如: git remote add origin https://github.com/username/DoE6.git
```

#### STEP 4: 強制推送到遠程倉庫
```bash
git branch -M main  # 確保分支名稱為 main
git push -u origin main --force
```

**風險**: 會覆蓋遠程倉庫的歷史記錄

**適用場景**: 本地開發，遠程倉庫不重要

---

### 方案 B: 完整恢復 (如果有遠程備份)

如果遠程倉庫 (GitHub/GitLab) 仍然正常：

#### STEP 1: 備份當前工作目錄
```bash
cd /home/pi/Documents/github
cp -r DoE6 DoE6_backup_$(date +%s)
```

#### STEP 2: 刪除本地損壞倉庫
```bash
rm -rf /home/pi/Documents/github/DoE6/.git
```

#### STEP 3: 重新克隆遠程倉庫
```bash
cd /home/pi/Documents/github
rm -rf DoE6
git clone https://github.com/username/DoE6.git
```

#### STEP 4: 恢復本地修改
```bash
# 比較備份和新克隆，手動覆蓋修改過的檔案
cp DoE6_backup_*/IMPROVEMENTS_APPLIED.md DoE6/
cp DoE6_backup_*/EXECUTION_SUMMARY.md DoE6/
cp DoE6_backup_*/TEST_EXECUTION_GUIDE.md DoE6/
cp DoE6_backup_*/RUN_ALL_GUIDE.md DoE6/
cp DoE6_backup_*/GIT_RECOVERY_GUIDE.md DoE6/
```

#### STEP 5: 提交本地修改
```bash
cd DoE6
git add .
git commit -m "Restore local modifications after Git corruption"
git push origin main
```

**優點**: 保留遠程倉庫的完整歷史

**適用場景**: 有遠程備份

---

### 方案 C: Git 自修復 (如果有備份物件)

如果 Git 有某些可恢復的物件：

```bash
cd /home/pi/Documents/github/DoE6

# 嘗試修復 Git 資料庫
git fsck --full 2>&1 | head -20

# 嘗試恢復最近的提交
git reflog

# 嘗試檢查物件完整性
git gc --aggressive
```

**成功率**: 低 (通常不能完全恢復)

**適用場景**: 嘗試最後一招

---

## 📋 推薦步驟 (快速修復)

### 情況 1: 你想保留所有本地修改 (改進代碼)

```bash
# 1. 進入 DoE6 目錄
cd /home/pi/Documents/github/DoE6

# 2. 移除損壞的 .git
rm -rf .git

# 3. 重新初始化
git init
git add .
git commit -m "DoE6 Improvements - Diagnosis and fixes for KT002 Lua timeout

- Increased base timeout from 5s to 8s
- Implemented tiered timeout for device 4+ (10s)
- Added periodic Lua state reset every 20 commands
- Automated diagnostic system to identify root cause
- Expected improvement: 50% → 85-90% success rate

Files:
- IMPROVEMENTS_APPLIED.md: Detailed technical improvements
- EXECUTION_SUMMARY.md: Execution summary
- TEST_EXECUTION_GUIDE.md: Testing guide
- RUN_ALL_GUIDE.md: Run All usage guide
- diagnostic_results/: Diagnostic reports"

# 4. 設置遠程倉庫
git remote add origin https://github.com/username/DoE6.git

# 5. 推送到 GitHub
git branch -M main
git push -u origin main --force
```

### 情況 2: 你想恢復遠程倉庫的歷史

```bash
# 1. 備份本地修改
cd /home/pi/Documents/github
mkdir -p DoE6_modifications
cp DoE6/IMPROVEMENTS_APPLIED.md DoE6_modifications/
cp DoE6/EXECUTION_SUMMARY.md DoE6_modifications/
cp DoE6/TEST_EXECUTION_GUIDE.md DoE6_modifications/
cp DoE6/RUN_ALL_GUIDE.md DoE6_modifications/
cp DoE6/diagnostic_results/ DoE6_modifications/ -r

# 2. 重新克隆遠程倉庫
rm -rf DoE6
git clone https://github.com/username/DoE6.git
cd DoE6

# 3. 恢復本地修改
cp ../DoE6_modifications/IMPROVEMENTS_APPLIED.md .
cp ../DoE6_modifications/EXECUTION_SUMMARY.md .
cp ../DoE6_modifications/TEST_EXECUTION_GUIDE.md .
cp ../DoE6_modifications/RUN_ALL_GUIDE.md .
cp ../DoE6_modifications/diagnostic_results/ . -r

# 4. 提交並推送
git add .
git commit -m "Restore improvements after Git recovery"
git push origin main
```

---

## 🔑 關鍵信息需要

修復前需要確認：

1. **遠程倉庫 URL**
   ```bash
   # 嘗試查看原始 config (如果還存在)
   cat /home/pi/Documents/github/DoE6/.git/config 2>/dev/null | grep url
   
   # 或從 GitHub 網頁取得
   https://github.com/username/DoE6
   ```

2. **當前分支名稱**
   ```bash
   # 通常是 main 或 master
   # 在 GitHub 設置中可以查看
   ```

3. **是否需要保留歷史**
   - 是 → 使用方案 B (完整恢復)
   - 否 → 使用方案 A (簡單修復)

---

## 📝 完整修復命令集

### 快速一鍵修復 (保留所有本地修改)

```bash
#!/bin/bash

cd /home/pi/Documents/github/DoE6

# 1. 移除損壞的 .git
echo "⏳ Removing corrupted .git directory..."
rm -rf .git

# 2. 初始化新的 Git 倉庫
echo "⏳ Initializing new Git repository..."
git init

# 3. 設置 user 信息
git config user.email "your-email@example.com"
git config user.name "Your Name"

# 4. 添加所有檔案
echo "⏳ Staging all files..."
git add .

# 5. 建立初始提交
echo "⏳ Creating initial commit..."
git commit -m "DoE6 Improvements and Diagnostic System

Improvements:
- Increased KT002 base timeout: 5s → 8s
- Implemented tiered timeout: device 4+ uses 10s
- Added periodic Lua state reset every 20 commands
- Created automated diagnostic system
- Expected improvement: 50% → 85-90% success rate

Generated Files:
- IMPROVEMENTS_APPLIED.md
- EXECUTION_SUMMARY.md
- TEST_EXECUTION_GUIDE.md
- RUN_ALL_GUIDE.md
- diagnostic_results/

Status: Ready for testing"

# 6. 新增遠程倉庫
echo "⏳ Adding remote repository..."
git remote add origin https://github.com/YOUR_USERNAME/DoE6.git

# 7. 設置主分支
echo "⏳ Setting up main branch..."
git branch -M main

# 8. 推送到 GitHub
echo "⏳ Pushing to GitHub (this may take a while)..."
git push -u origin main --force

echo "✅ Done! Your repository has been restored."
echo "📂 Remote: $(git remote get-url origin)"
echo "🔗 View at: https://github.com/YOUR_USERNAME/DoE6"
```

**使用方法**:
```bash
# 1. 編輯上面的腳本，替換 YOUR_USERNAME 和 your-email@example.com
# 2. 保存為 fix_git.sh
# 3. 執行
bash fix_git.sh
```

---

## 🚨 注意事項

### 警告 1: --force 推送
```bash
git push -u origin main --force
```
- 會覆蓋遠程倉庫的歷史
- 如果有人 pull 了舊的代碼，可能會衝突
- 只在必要時使用

### 警告 2: 本地修改丟失
如果使用方案 B (重新克隆)：
- 本地修改會丟失
- 需要手動恢復重要檔案
- 建議先備份

### 警告 3: 分支名稱
- 確認遠程倉庫使用的分支名稱
- 通常是 `main` (新) 或 `master` (舊)
- 錯誤的分支名稱會導致推送失敗

---

## ✅ 驗證修復成功

修復完成後驗證：

```bash
cd /home/pi/Documents/github/DoE6

# 1. 檢查 .git 目錄
ls -la .git/ | head -10
# 應該顯示正常的 Git 目錄結構

# 2. 檢查 Git 狀態
git status
# 應該顯示: On branch main, nothing to commit

# 3. 檢查遠程倉庫
git remote -v
# 應該顯示: origin    https://github.com/username/DoE6.git (fetch/push)

# 4. 檢查提交日誌
git log --oneline | head -5
# 應該顯示最新的提交

# 5. 驗證遠程推送
git branch -a
# 應該顯示: * main, remotes/origin/main
```

---

## 🎯 問題排查

### 問題 1: "fatal: not a git repository"
```
原因: .git 目錄被正確刪除
解決: 執行 git init
```

### 問題 2: "fatal: could not read object"
```
原因: 殘留的損壞物件
解決: rm -rf .git && git init
```

### 問題 3: "authentication failed"
```
原因: GitHub 認證失敗
解決: 
  1. 檢查 HTTPS vs SSH 設置
  2. 設置個人訪問令牌 (Personal Access Token)
  3. 或設置 SSH 密鑰
```

### 問題 4: "rejected ... (fetch first)"
```
原因: 遠程和本地分支不同步
解決: git push -u origin main --force (小心使用!)
```

---

## 📂 最終檔案清單

修復後應該上傳的檔案：

```
DoE6/
├── IMPROVEMENTS_APPLIED.md          ← 改進技術細節
├── EXECUTION_SUMMARY.md             ← 執行總結
├── TEST_EXECUTION_GUIDE.md          ← 測試指南
├── RUN_ALL_GUIDE.md                 ← Run All 使用指南
├── GIT_RECOVERY_GUIDE.md            ← 本檔案
├── core/
│   └── services/
│       └── execution_service.py     ← 修改的改進代碼
├── tests/
│   ├── run_diagnostics_simple.py    ← 診斷系統
│   ├── verify_improvements.py       ← 驗證腳本
│   └── ...
└── diagnostic_results/              ← 診斷報告
    ├── diagnostic_20261217_140446.log
    ├── diagnostic_20261217_140446.json
    └── diagnostic_20261217_140446.html
```

---

## 🚀 推薦方案

### 如果你不確定選擇哪個方案

**推薦**: 使用**方案 A (簡單修復)**
- 快速恢復
- 保留所有本地改進
- 適合開發過程中的恢復

**步驟**:
```bash
cd /home/pi/Documents/github/DoE6

# 1. 移除損壞的 .git
rm -rf .git

# 2. 重新初始化
git init
git config user.email "your-email@example.com"
git config user.name "Your Name"
git add .

# 3. 建立提交
git commit -m "DoE6: Diagnostic improvements and fixes"

# 4. 連接遠程倉庫
git remote add origin https://github.com/USERNAME/DoE6.git
git branch -M main
git push -u origin main --force
```

---

## 📞 需要幫助?

如果修復過程中遇到問題：

1. **檢查錯誤訊息**
   ```bash
   git status 2>&1
   # 複製完整的錯誤訊息
   ```

2. **查看 .git/config**
   ```bash
   cat .git/config
   # 檢查遠程倉庫設置
   ```

3. **驗證 GitHub 訪問**
   ```bash
   ssh -T git@github.com
   # 測試 SSH 連接
   ```

---

**修復時間**: 5-10 分鐘  
**難度**: 低 (按照步驟操作)  
**成功率**: 95%+

準備好修復了嗎? 告訴我：
1. 你的 GitHub 倉庫 URL
2. 當前分支名稱 (main 或 master)
3. 是否需要保留遠程倉庫的歷史

我會為你提供具體的命令！
