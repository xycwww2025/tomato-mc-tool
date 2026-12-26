# Tomato MC Tool

一个使用 Rust 编写的 Minecraft 服务端辅助工具。

> 当前仓库处于初始化阶段：本地仅保留了编译后的 Windows 可执行文件，尚未导入原始 Cargo 工程。因此，本 README 中的功能描述、命令行参数和使用方式会在源码恢复或导入后进一步校准。

## 功能概览

根据现有文件和静态字符串信息，该程序可能涉及 Minecraft 服务端相关数据处理，以及 OP 名单等文本配置的读取或整理。

待原始源码导入后，这里将补充：

- 实际支持的功能列表；
- 命令行参数与配置文件格式；
- 输入、输出文件示例；
- 与 Minecraft 服务端版本的兼容说明。

## 构建

取得原始 Cargo 工程后，可使用 Rust 稳定版工具链构建：

```bash
cargo build --release
```

构建产物通常位于：

```text
target/release/tomato-mc-tool.exe
```

具体二进制名称以 `Cargo.toml` 中的 `package.name` 和 `[[bin]]` 配置为准。

## 使用

源码导入并确认命令行接口后，可在此补充实际用法，例如：

```bash
tomato-mc-tool --help
```

## 安全与隐私

请勿将包含真实玩家名、服务器地址、令牌、密码或其他敏感信息的配置文件直接提交到公开仓库。建议通过 `.gitignore` 忽略本地运行数据，例如：

```gitignore
*.txt
*.json
*.log
output/
```

上述规则需要根据项目实际使用的文件格式调整。

## 开发计划

- [ ] 导入或恢复原始 Rust/Cargo 工程；
- [ ] 补充准确的功能说明和使用示例；
- [ ] 添加 `.gitignore`、CI 构建检查和测试；
- [ ] 确认依赖许可证与第三方数据的使用范围；
- [ ] 发布首个可下载版本。

## 许可证

本项目采用 [MIT License](LICENSE)。
