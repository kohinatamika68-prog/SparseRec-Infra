# 运行证据目录

本目录只保存由代码实际生成的证据，不手写实验数字。当前已包含：

- `test_results.txt`：11 项自动化测试全部通过；
- `demo_negative_transfer/`：主故事运行证据；
- `demo_safe/`：安全对照运行证据。

在项目根目录运行：

```powershell
python -m sparserec_infra demo `
  --scenario negative-transfer `
  --seed 20260730 `
  --out evidence/demo_negative_transfer
```

生成后再执行：

```powershell
python -m sparserec_infra verify `
  --run evidence/demo_negative_transfer
```

所有产物都保留 `data_mode=synthetic` 或同等醒目标识。重新运行会更新 Trace 时间和 SQLite 文件，因此重新打包时必须同时更新 ZIP 哈希。
