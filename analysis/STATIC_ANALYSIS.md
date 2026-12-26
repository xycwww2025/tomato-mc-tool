# Tomato Native 静态分析报告

> 分析日期：2026-12-26  
> 分析对象：`f462633abec346549497e603deb47f1e.exe`  
> 分析方式：仅读取 PE 文件、解析节区/导入表/调试信息，并提取 ASCII、UTF-16 字符串与 Rust 符号。**未执行该程序。**

## 1. 结论摘要

该文件是一个 Windows x86_64 Rust 可执行程序，内部 crate 名称为 `tomato-native`，源文件路径中出现 `tomato-native.rs` 和 `src/lib.rs`。

从命令行参数、Minecraft 协议字符串、登录流程字符串、聊天/命令函数名、NBT/区块/方块相关字符串判断，它更接近一个**轻量 Minecraft 服务端或协议实验实现**，包含登录、聊天、命令处理、OP 名单、区块/世界数据处理等逻辑；`ops.txt` 只是其中一个本地数据文件，而不是程序的全部功能。

由于当前只有编译产物，没有原始 `Cargo.toml`、`src/` 和构建脚本，无法完整还原 Rust 源码、类型定义、注释、错误处理分支和协议封包细节。以下内容均应视为静态线索，而非已经通过运行验证的行为。

## 2. 文件信息

| 项目 | 值 |
| --- | --- |
| 文件大小 | 5,401,088 bytes |
| SHA-256 | `482404220961cee4de5fa7d2f5feebaa775da20c4a812cedfd53ce9ffd45bf0e` |
| MD5 | `3c9668ff5d0582bd08fe6c5d377a25e2` |
| 架构 | `0x8664`（x86_64） |
| PE 节区数 | 14 |
| 子系统 | 3（控制台程序） |
| 镜像基址 | `0x140000000` |
| 入口点 RVA | `0x1350` |

PE 中存在调试目录记录，但 CodeView/PDB 路径字段为空；字符串中保留了 Rust 标准库、`gimli`、`addr2line` 等源码路径，说明构建时保留了较多调试/回溯信息。

## 3. 观察到的命令行接口

字符串中明确出现以下参数：

```text
--port <value>
--motd <value>
--max <value>
--selftest
```

相关默认值或模板字符串包括：

- 监听地址：`0.0.0.0`
- 端口示例/默认值：`25565`
- 服务端版本名称：`26.3`
- MOTD JSON 模板包含 `version.name`、`players.max`、`players.online`、`players.sample` 和 `description.text`

静态提取无法确认参数解析器的具体错误提示、参数顺序、默认 MOTD 文案以及协议版本号数字。`--selftest` 附近还出现 `hello from selftest`，可判断程序内置了自测入口，但自测具体覆盖哪些模块仍需反汇编或运行验证。

## 4. 观察到的 Minecraft 命令面

字符串中出现的命令和别名包括：

```text
/op
/deop
/help
/list
/say
/seed
/pos
/tp
/spawn
/time set
/setblock
/fill
/gamemode
/fly
/heal
/stop
```

还出现了以下用法模板：

```text
/op <player>
/deop <player>
/fill <x1> <y1> <z1> <x2> <y2> <z2> <block>
/setblock <x> <y> <z> <block>
/time set day|night|<time>
/tp <x> <y> <z>
/gamemode creative|survival|adventure|spectator
```

这些字符串只能证明程序包含相应命令文本或帮助信息，不能证明每条命令都已完整实现、权限校验正确或与官方 Minecraft 行为一致。

## 5. OP 名单与本地文件

程序中出现：

- `ops.txt`
- `# tomato`
- `is_op`
- `save_ops`

结合本地目录中的 `ops.txt`，可以推断程序会读取或保存一行一个玩家名的 OP 名单，并可能使用 `# tomato` 作为注释或文件头。

**安全建议：** 公开仓库不应提交真实玩家名、服务器地址、令牌、密码、世界存档、NBT 数据或运行日志。当前仓库已忽略 `ops.txt`、exe/zip 产物和常见运行数据目录。

## 6. 网络、协议与世界数据线索

### 网络与登录

可见字符串包括：

```text
login_finished
login=
127.0.0.1
TcpListener
TcpStream
read_packet
send
```

Rust 符号中还能看到 `session`、`session_id`、`Conn::read_packet`、`Conn::send` 等名称。这表明程序包含 TCP 连接、会话和数据包读写逻辑，但具体协议版本、握手流程、加密、压缩和封包格式仍需进一步分析。

### 聊天、玩家与广播

符号中出现：

```text
send_chat
send_commands
send_abilities
send_around
broadcast
broadcast_block
check_text_component
```

这些名称与聊天消息、命令反馈、玩家能力、周围区块/方块更新广播等功能相符。

### 区块、方块与世界生成

字符串和符号中出现：

```text
check_chunk
find_spawn
height_at
block_id
item_to_block
put_bitset
put_str
tomato-noisemap
NBT
Failed to decode
```

同时嵌入了大量 Minecraft 方块、物品、生物群系、标签和世界生成标识符。这说明程序可能包含方块 ID 映射、区块数据解析、高度查询、出生点查找、噪声图或 NBT 解码等实现。

## 7. 可识别的 Rust 依赖路径

调试路径中出现的第三方 crate 包括：

| Crate | 版本 | 常见用途 |
| --- | --- | --- |
| `addr2line` | `0.27.1` | 地址到源码位置解析 |
| `gimli` | `0.34.0` | DWARF 调试信息解析 |
| `memchr` | `2.8.3` | 内存搜索 |
| `rustc-demangle` | `0.1.28` | Rust 符号反修饰 |
| `hashbrown` | `0.17.1` | HashMap 实现 |

这些依赖中部分来自 Rust 标准库的回溯/符号化支持，不能直接等同于业务依赖。完整 `Cargo.toml` 仍需从原始工程恢复。

## 8. 自动化符号提取结果

`analysis/extract_pe_info.py` 会解析 PE 节区、导入表、调试目录、ASCII/UTF-16 字符串，并输出：

- `extraction-summary.json`：结构化提取结果；
- `all-strings.txt`：全部可打印字符串；
- `candidates.md`：源码路径、Crate、URL、CLI 参数和 Minecraft 标识符候选。

业务函数名的人工整理版本见 `analysis/function-names.txt`。

运行方式：

```bash
python analysis/extract_pe_info.py <path-to-exe> analysis
```

脚本只读取文件，不执行目标程序，也不会上传二进制。

## 9. 未能从当前产物确认的内容

以下信息无法仅靠字符串和符号可靠恢复：

1. 完整函数体、控制流、循环边界和错误处理；
2. 原始类型、结构体字段、枚举、生命周期和泛型约束；
3. 注释、提交历史、版本演进和设计文档；
4. Minecraft 协议数据包的精确字节布局；
5. 命令权限、边界条件、并发模型和网络安全行为；
6. 配置文件格式、世界存档格式和插件/模组兼容性；
7. 与官方服务端在可玩性、性能和反作弊方面的差异。

如果需要形成可构建、可维护的开源项目，优先顺序是：

1. 找回原始 Cargo 工程、`Cargo.lock` 和提交历史；
2. 用 `cargo build --release` 验证原始工程；
3. 若源码确实丢失，再使用 Ghidra/IDA、Rust 符号反修饰和 DWARF 解析进行函数级恢复；
4. 为恢复出的协议、命令和世界数据逻辑补充测试，避免仅凭反汇编猜测发布。

## 10. 安全扫描说明

提取脚本对常见 GitHub Token、AWS Key、JWT、私钥和密码赋值模式进行了简单正则扫描，未发现匹配项。

该结果只代表字符串模式扫描，不代表程序不存在其他安全问题；也不能证明二进制没有恶意行为。若要进行运行时安全评估，应在隔离环境、断网或受控沙箱中分析，并结合网络流量、文件写入、进程创建和系统调用监控。
