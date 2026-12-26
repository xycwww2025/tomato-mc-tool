# Tomato MC Tool

一个使用 Rust 编写的 Minecraft 服务端/协议实验项目，内部 crate 名称为 `tomato-native`。

> 当前仓库由编译后的 Windows 可执行文件进行静态分析后初始化。原始 Cargo 源码尚未导入，因此命令参数、协议实现和命令行为仍需通过源码、反汇编或运行测试进一步确认。

## 下载

可在 [v0.1.0 Release](https://github.com/xycwww2025/tomato-mc-tool/releases/tag/v0.1.0) 下载 Windows x86_64 二进制附件：

- 文件：`f462633abec346549497e603deb47f1e.exe`
- 大小：5,401,088 bytes（约 5.15 MiB）
- SHA-256：`482404220961cee4de5fa7d2f5feebaa775da20c4a812cedfd53ce9ffd45bf0e`

该 Release 仅用于分发编译产物；它不代表完整源码已恢复，也不代表程序经过运行时安全测试。

## 当前已知信息

静态分析显示，程序包含以下线索：

- Minecraft 版本名称：`26.3`
- 默认监听地址：`0.0.0.0`
- 观察到的默认端口：`25565`
- 命令行参数：`--port`、`--motd`、`--max`、`--selftest`
- 本地 OP 名单文件：`ops.txt`
- 命令文本涉及 `/op`、`/deop`、`/list`、`/say`、`/tp`、`/setblock`、`/fill`、`/gamemode`、`/time`、`/seed`、`/pos`、`/spawn`、`/fly`、`/heal`、`/stop` 等
- Rust 符号中可见聊天、命令、广播、会话、区块、高度查询、出生点查找、OP 判断和 OP 名单保存等函数

这些内容来自字符串、PE 元数据和 Rust 符号，不代表所有功能均已完整实现或经过运行验证。详细证据和限制见 [静态分析报告](analysis/STATIC_ANALYSIS.md)。

## 预期用法

以下参数来自二进制字符串，尚未通过实际运行验证：

```bash
tomato-native.exe --port 25565 --motd "Tomato MC Server" --max 20
tomato-native.exe --selftest
```

实际参数名称、默认值、MOTD 格式、协议版本和退出码应以源码或测试结果为准。

## 构建

原始 Cargo 工程导入后，可使用：

```bash
cargo build --release
```

当前仓库不包含 `Cargo.toml` 和 `src/`，因此暂不能直接构建。

## 仓库结构

```text
analysis/
  STATIC_ANALYSIS.md     # 静态分析报告
  function-names.txt     # 符号推导的业务函数索引
  extract_pe_info.py     # 可复现的 PE 字符串/元数据提取脚本
```

## 隐私与安全

不要把以下文件提交到 Git 历史或公开仓库：

- 真实玩家名、OP 名单或服务器管理配置；
- 服务器地址、端口、令牌、密码或私钥；
- 世界存档、NBT 数据、日志和运行时数据库；
- 原始可执行文件、压缩包或包含第三方资源的二进制产物。

二进制产物建议通过 GitHub Releases 附件分发；`.gitignore` 已忽略常见运行数据和 exe/zip 产物。

## 后续工作

- [ ] 找回或重建 `Cargo.toml`、`Cargo.lock` 和 `src/`
- [ ] 恢复并验证命令解析、登录、聊天和 OP 权限逻辑
- [ ] 补充协议封包、NBT、区块和世界生成测试
- [ ] 增加 CI、Release 构建和可复现的版本信息
- [ ] 确认第三方依赖与 Minecraft 资源的许可证兼容性

## 许可证

本项目采用 [MIT License](LICENSE)。
